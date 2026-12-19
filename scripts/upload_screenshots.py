"""Upload the 1.0 store screenshots to App Store Connect (iPhone 6.9" and iPad 13").

Reads store/screenshots-1.0/<lang>/*.png (iPhone) and store/screenshots-1.0/ipad/<lang>/*.png.
'en' goes to both en-US and en-GB. Existing screenshots in those sets are replaced.
Needs ASC_KEY_ID, ASC_ISSUER_ID and the key at $KEY_PATH. Touches nothing else.
"""
import glob, hashlib, json, os, sys, time, urllib.error, urllib.request
import jwt

APP_ID = "6835495515"
ROOT = "store/screenshots-1.0"
LOCALES = {"en-US": "en", "en-GB": "en", "ja": "ja", "ko": "ko", "zh-Hant": "zh-Hant"}
SETS = {"APP_IPHONE_67": "", "APP_IPAD_PRO_3GEN_129": "ipad/"}
API = "https://api.appstoreconnect.apple.com"

key = open(os.environ["KEY_PATH"]).read()
def token():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                      key, algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"]})

def call(method, path, body=None):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, method, path, e.read().decode()[:800]); raise

versions = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]=1.0")["data"]
if not versions: sys.exit("No 1.0 version")
vid = versions[0]["id"]
locs = {l["attributes"]["locale"]: l["id"] for l in call("GET", f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50")["data"]}
print("Localizations:", sorted(locs))

for locale, folder in LOCALES.items():
    if locale not in locs:
        print("Skipping missing localization", locale); continue
    lid = locs[locale]
    existing = {s["attributes"]["screenshotDisplayType"]: s["id"]
                for s in call("GET", f"/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets?limit=50")["data"]}
    for display, prefix in SETS.items():
        files = sorted(glob.glob(f"{ROOT}/{prefix}{folder}/*.png"))
        if not files:
            print("No files for", locale, display); continue
        sid = existing.get(display)
        if sid:
            for shot in call("GET", f"/v1/appScreenshotSets/{sid}/appScreenshots?limit=50")["data"]:
                call("DELETE", f"/v1/appScreenshots/{shot['id']}")
        else:
            sid = call("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets",
                "attributes": {"screenshotDisplayType": display},
                "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": lid}}}}})["data"]["id"]
        ids = []
        for f in files:
            blob = open(f, "rb").read()
            shot = call("POST", "/v1/appScreenshots", {"data": {"type": "appScreenshots",
                "attributes": {"fileName": os.path.basename(f), "fileSize": len(blob)},
                "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": sid}}}}})["data"]
            for op in shot["attributes"]["uploadOperations"]:
                part = blob[op["offset"]:op["offset"] + op["length"]]
                hdrs = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
                req = urllib.request.Request(op["url"], data=part, method=op["method"], headers=hdrs)
                urllib.request.urlopen(req, timeout=120).read()
            call("PATCH", f"/v1/appScreenshots/{shot['id']}", {"data": {"type": "appScreenshots", "id": shot["id"],
                "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()}}})
            ids.append(shot["id"])
        call("PATCH", f"/v1/appScreenshotSets/{sid}/relationships/appScreenshots",
             {"data": [{"type": "appScreenshots", "id": i} for i in ids]})
        print(f"{locale} {display}: uploaded {len(ids)}")

time.sleep(20)
bad = 0
for locale in LOCALES:
    if locale not in locs: continue
    for s in call("GET", f"/v1/appStoreVersionLocalizations/{locs[locale]}/appScreenshotSets?limit=50")["data"]:
        for shot in call("GET", f"/v1/appScreenshotSets/{s['id']}/appScreenshots?limit=50")["data"]:
            state = (shot["attributes"].get("assetDeliveryState") or {}).get("state")
            if state not in ("COMPLETE", "UPLOAD_COMPLETE"):
                bad += 1; print("Not complete yet:", locale, s["attributes"]["screenshotDisplayType"], shot["attributes"]["fileName"], state)
print("Done. Screenshots not yet processed:", bad)
