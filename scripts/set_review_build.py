"""Waits for build 1.0 (31) to finish processing, then selects it on the 1.0 version. Submits nothing."""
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

for attempt in range(60):
    builds = call("GET", f"/v1/builds?filter[app]={APP_ID}&filter[version]={BUILD}&filter[preReleaseVersion.version]={os.environ.get("MARKETING", "1.0.0")}")["data"]
    if builds:
        b = builds[0]; state = b["attributes"]["processingState"]
        print("Build", BUILD, "state", state)
        if state == "VALID": break
        if state in ("FAILED", "INVALID"): sys.exit("Build processing failed")
    else:
        print("Build", BUILD, "not visible yet")
    time.sleep(30)
else:
    sys.exit("Timed out waiting for the build")

# Export compliance: the app uses only exempt encryption (HTTPS).
if b["attributes"].get("usesNonExemptEncryption") is None:
    call("PATCH", f"/v1/builds/{b['id']}", {"data": {"type": "builds", "id": b["id"], "attributes": {"usesNonExemptEncryption": False}}})
version = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]={os.environ.get("APP_VERSION", "1.0")}")["data"][0]
call("PATCH", f"/v1/appStoreVersions/{version['id']}/relationships/build", {"data": {"type": "builds", "id": b["id"]}})
print("Selected build", BUILD, "on version", os.environ.get("APP_VERSION", "1.0"))
