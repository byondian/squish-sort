"""Prints the review states and the listing text of every version and app info. Changes nothing."""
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

for info in call("GET", f"/v1/apps/{APP_ID}/appInfos")["data"]:
    print("APPINFO", info["id"], info["attributes"].get("state"), info["attributes"].get("appStoreState"))
    for l in call("GET", f"/v1/appInfos/{info['id']}/appInfoLocalizations?limit=50")["data"]:
        print("LISTING " + json.dumps({"kind": "info", "id": l["id"], **l["attributes"]}, ensure_ascii=False))
for v in call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?limit=10")["data"]:
    a = v["attributes"]
    print("VERSION", v["id"], a.get("versionString"), a.get("appStoreState"), a.get("releaseType"))
    if a.get("versionString") != "1.0.2": continue
    for l in call("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]:
        print("LISTING " + json.dumps({"kind": "version", "id": l["id"], **l["attributes"]}, ensure_ascii=False))
