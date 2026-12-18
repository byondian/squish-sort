"""Prints the App Review state of version 1.0 and its purchases. Changes nothing."""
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


IAPS = ["6848436536", "6848437830", "6848438612", "6848440784", "6848442066", "6835495967"]
v = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]=1.0")["data"][0]
print("Version 1.0:", v["attributes"].get("appStoreState"), v["attributes"].get("appVersionState"))
for s in call("GET", f"/v1/reviewSubmissions?filter[app]={APP_ID}&filter[platform]=IOS")["data"]:
    print("Review submission", s["id"], s["attributes"].get("state"), s["attributes"].get("submittedDate"))
for iid in IAPS:
    a = call("GET", f"/v2/inAppPurchases/{iid}")["data"]["attributes"]
    print("IAP", a.get("productId"), a.get("state"))
# checked after Ian's submit, 17 Dec 11:47 UTC
# checked after approval, 18 Dec
