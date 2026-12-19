"""Ian chose "Everywhere allowed" (19 Dec 2026): makes the app available in every territory except the 27 EU states (DSA trader status pending), mainland China and Vietnam (game licences)."""
import json, os, sys, time, urllib.error, urllib.request
import jwt

API = "https://api.appstoreconnect.apple.com"
APP_ID, BUILD = "6835495515", os.environ.get("BUILD_NUMBER", "31")
key = open(os.environ["KEY_PATH"]).read()

def token():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                      key, algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"]})

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, method, path, e.read().decode()[:800]); raise


EXCLUDE = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE CHN VNM".split())
av = call("GET", f"/v1/apps/{APP_ID}/appAvailabilityV2")["data"]
print("availability", av["id"])
rows, url = [], f"/v2/appAvailabilities/{av['id']}/territoryAvailabilities?limit=200&include=territory"
while url:
    page = call("GET", url)
    rows += page["data"]
    nxt = page.get("links", {}).get("next")
    url = nxt.replace(API, "") if nxt else None
print("territories:", len(rows))
added, kept_off = [], []
for r in rows:
    code = r["relationships"]["territory"]["data"]["id"]
    if r["attributes"].get("available"):
        continue
    if code in EXCLUDE:
        kept_off.append(code); continue
    try:
        call("PATCH", f"/v1/territoryAvailabilities/{r['id']}", {"data": {"type": "territoryAvailabilities", "id": r["id"], "attributes": {"available": True}}})
        added.append(code)
    except urllib.error.HTTPError:
        print("could not add", code)
print("added", len(added), " ".join(sorted(added)))
print("kept off", len(kept_off), " ".join(sorted(kept_off)))
print("THA" in added and "Thailand added")
