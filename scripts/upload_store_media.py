"""Upload the Squishy Jars store pictures and the preview video to version 1.0.2 in App Store Connect.

Makes version 1.0.2 if it is not there yet (nothing is submitted). Then, for en-US, en-GB, ja, ko and
zh-Hant: replaces the 6.9 inch iPhone and 13 inch iPad screenshots with stills/<lang>/*.png and
stills/ipad/<lang>/*.png, and replaces the 6.9 inch iPhone app preview with the one video.
'en' goes to both en-US and en-GB. Needs ASC_KEY_ID, ASC_ISSUER_ID and the key at $KEY_PATH.

Usage: python3 scripts/upload_store_media.py <stills dir> <preview.mp4>
"""
import glob, hashlib, json, os, sys, time, urllib.error, urllib.request
import jwt

APP_ID = "6835495515"
VERSION = "1.0.2"
LOCALES = {"en-US": "en", "en-GB": "en", "ja": "ja", "ko": "ko", "zh-Hant": "zh-Hant"}
SETS = {"APP_IPHONE_67": "", "APP_IPAD_PRO_3GEN_129": "ipad/"}
PREVIEW_TYPE = "IPHONE_67"
POSTER = "00:00:04:00"      # the snake at full stretch
API = "https://api.appstoreconnect.apple.com"
STILLS, VIDEO = sys.argv[1], sys.argv[2]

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
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, method, path, e.read().decode()[:800]); raise

def send(asset, blob, kind):
    """Sends the bytes of a reserved screenshot or preview and marks it uploaded."""
    for op in asset["attributes"]["uploadOperations"]:
        part = blob[op["offset"]:op["offset"] + op["length"]]
        hdrs = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
        urllib.request.urlopen(urllib.request.Request(op["url"], data=part, method=op["method"], headers=hdrs), timeout=300).read()
    call("PATCH", f"/v1/{kind}/{asset['id']}", {"data": {"type": kind, "id": asset["id"],
         "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()}}})

# Check the files before touching anything.
for folder in set(LOCALES.values()):
    for display, prefix in SETS.items():
        n = len(glob.glob(f"{STILLS}/{prefix}{folder}/*.png"))
        if n != 6: sys.exit(f"{prefix}{folder}: {n} pictures, expected 6")
video = open(VIDEO, "rb").read()
print("video", len(video), "bytes")

found = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]={VERSION}")["data"]
if found:
    version = found[0]; print(VERSION, "exists:", version["attributes"].get("appStoreState"))
else:
    version = call("POST", "/v1/appStoreVersions", {"data": {"type": "appStoreVersions",
        "attributes": {"platform": "IOS", "versionString": VERSION, "releaseType": "MANUAL"},
        "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]
    print("Created", VERSION, version["id"], "(manual release)")
    time.sleep(10)
vid = version["id"]
locs = {l["attributes"]["locale"]: l["id"] for l in call("GET", f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50")["data"]}
print("Localizations:", sorted(locs))

for locale, folder in LOCALES.items():
    if locale not in locs:
        print("Skipping missing localization", locale); continue
    lid = locs[locale]
    existing = {s["attributes"]["screenshotDisplayType"]: s["id"]
                for s in call("GET", f"/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets?limit=50")["data"]}
    for display, prefix in SETS.items():
        files = sorted(glob.glob(f"{STILLS}/{prefix}{folder}/*.png"))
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
            send(shot, blob, "appScreenshots")
            ids.append(shot["id"])
        call("PATCH", f"/v1/appScreenshotSets/{sid}/relationships/appScreenshots",
             {"data": [{"type": "appScreenshots", "id": i} for i in ids]})
        print(f"{locale} {display}: uploaded {len(ids)}")
    # The preview video.
    sets = {s["attributes"]["previewType"]: s["id"]
            for s in call("GET", f"/v1/appStoreVersionLocalizations/{lid}/appPreviewSets?limit=50")["data"]}
    pid = sets.get(PREVIEW_TYPE)
    if pid:
        for old in call("GET", f"/v1/appPreviewSets/{pid}/appPreviews?limit=50")["data"]:
            call("DELETE", f"/v1/appPreviews/{old['id']}")
    else:
        pid = call("POST", "/v1/appPreviewSets", {"data": {"type": "appPreviewSets",
            "attributes": {"previewType": PREVIEW_TYPE},
            "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": lid}}}}})["data"]["id"]
    preview = call("POST", "/v1/appPreviews", {"data": {"type": "appPreviews",
        "attributes": {"fileName": "squishy-jars-preview.mp4", "fileSize": len(video), "mimeType": "video/mp4",
                       "previewFrameTimeCode": POSTER},
        "relationships": {"appPreviewSet": {"data": {"type": "appPreviewSets", "id": pid}}}}})["data"]
    send(preview, video, "appPreviews")
    print(f"{locale} {PREVIEW_TYPE}: preview uploaded")

# Apple processes videos for a few minutes; report what it says.
for attempt in range(12):
    time.sleep(30)
    waiting, failed = 0, 0
    for locale in LOCALES:
        if locale not in locs: continue
        for s in call("GET", f"/v1/appStoreVersionLocalizations/{locs[locale]}/appScreenshotSets?limit=50")["data"]:
            for shot in call("GET", f"/v1/appScreenshotSets/{s['id']}/appScreenshots?limit=50")["data"]:
                d = shot["attributes"].get("assetDeliveryState") or {}
                if d.get("state") == "FAILED": failed += 1; print("FAILED", locale, shot["attributes"]["fileName"], d.get("errors"))
                elif d.get("state") != "COMPLETE": waiting += 1
        for s in call("GET", f"/v1/appStoreVersionLocalizations/{locs[locale]}/appPreviewSets?limit=50")["data"]:
            for p in call("GET", f"/v1/appPreviewSets/{s['id']}/appPreviews?limit=50")["data"]:
                d = p["attributes"].get("assetDeliveryState") or {}
                if d.get("state") == "FAILED": failed += 1; print("FAILED preview", locale, d.get("errors"))
                elif d.get("state") != "COMPLETE": waiting += 1
    print(f"check {attempt + 1}: still processing {waiting}, failed {failed}")
    if waiting == 0 or failed: break
if failed: sys.exit("Apple refused some files")
print("Done.")
