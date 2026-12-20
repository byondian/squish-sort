"""Ian said "Submit" (20 Dec 2026): sends version 1.0.2 (build 130) to App Review. No purchases go with it
(all six are already approved). Does nothing if 1.0.2 is not waiting to be submitted."""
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


VERSION = "1.0.2"
v = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]={VERSION}")["data"][0]
state = v["attributes"].get("appStoreState")
print("Version", VERSION, "state:", state, "release:", v["attributes"].get("releaseType"))
if state != "PREPARE_FOR_SUBMISSION":
    print("Not waiting to be submitted; nothing done"); sys.exit(0)
build = call("GET", f"/v1/appStoreVersions/{v['id']}/build")["data"]
print("Selected build:", build and build["attributes"]["version"])
if not build or build["attributes"]["version"] != BUILD:
    sys.exit(f"Build {BUILD} is not selected; stopping")

subs = call("GET", f"/v1/reviewSubmissions?filter[app]={APP_ID}&filter[platform]=IOS&filter[state]=READY_FOR_REVIEW")["data"]
if subs:
    sub = subs[0]; print("Reusing review submission", sub["id"])
else:
    sub = call("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
               "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]
    print("Created review submission", sub["id"])
items = call("GET", f"/v1/reviewSubmissions/{sub['id']}/items?include=appStoreVersion")["data"]
print("Items already in it:", len(items))
if not any((((i.get("relationships") or {}).get("appStoreVersion") or {}).get("data") or {}).get("id") == v["id"] for i in items):
    call("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
         "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                           "appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
    print("Added version", VERSION, "to the submission")
r = call("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"submitted": True}}})
print("Submission state:", r["data"]["attributes"].get("state"))
v = call("GET", f"/v1/appStoreVersions/{v['id']}")["data"]
print("Version", VERSION, "state now:", v["attributes"].get("appStoreState"))
