"""go 5 (Ian, 17 Dec 2026): sends the 6 purchases and version 1.0 (build 31) to App Review."""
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

version = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]=1.0&include=build")
v = version["data"][0]
print("Version 1.0 state:", v["attributes"].get("appStoreState"), v["attributes"].get("appVersionState"))
build = call("GET", f"/v1/appStoreVersions/{v['id']}/build")["data"]
print("Selected build:", build and build["attributes"]["version"])
if not build or build["attributes"]["version"] != BUILD:
    sys.exit("Build 31 is not selected; stopping")

# First purchases must go in with the version: put the version in a draft submission first.
subs = call("GET", f"/v1/reviewSubmissions?filter[app]={APP_ID}&filter[platform]=IOS&filter[state]=READY_FOR_REVIEW")["data"]
if subs:
    sub = subs[0]; print("Reusing review submission", sub["id"])
else:
    sub = call("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
               "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]
    print("Created review submission", sub["id"])
items = call("GET", f"/v1/reviewSubmissions/{sub['id']}/items?include=appStoreVersion")["data"]
if not any(((i.get("relationships") or {}).get("appStoreVersion") or {}).get("data") for i in items):
    call("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
         "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                           "appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
    print("Added version 1.0 to the submission")
failed = []
for iid in IAPS:
    iap = call("GET", f"/v2/inAppPurchases/{iid}")["data"]["attributes"]
    print("IAP", iid, iap.get("productId"), iap.get("state"))
    if iap.get("state") in ("WAITING_FOR_REVIEW", "IN_REVIEW", "APPROVED"):
        continue
    try:
        call("POST", "/v1/inAppPurchaseSubmissions", {"data": {"type": "inAppPurchaseSubmissions",
             "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": iid}}}}})
        print("  submitted")
    except urllib.error.HTTPError:
        failed.append(iid)
if failed:
    sys.exit(f"Purchases not accepted: {failed}; NOT submitted (draft submission left open)")

r = call("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"submitted": True}}})
print("Submission state:", r["data"]["attributes"].get("state"))
for iid in IAPS:
    print("IAP", iid, call("GET", f"/v2/inAppPurchases/{iid}")["data"]["attributes"].get("state"))
