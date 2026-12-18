"""Ian chose "Release now, 1.0.1 follows" (18 Dec 2026): releases 1.0, then creates version 1.0.1 with What's New text. Submits nothing."""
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


v = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]=1.0")["data"][0]
state = v["attributes"].get("appStoreState")
print("Version 1.0:", state)
if state == "PENDING_DEVELOPER_RELEASE":
    call("POST", "/v1/appStoreVersionReleaseRequests", {"data": {"type": "appStoreVersionReleaseRequests",
         "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
    print("Release requested for 1.0")

existing = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]=1.0.1")["data"]
if existing:
    nv = existing[0]; print("1.0.1 exists:", nv["attributes"].get("appStoreState"))
else:
    nv = call("POST", "/v1/appStoreVersions", {"data": {"type": "appStoreVersions",
              "attributes": {"platform": "IOS", "versionString": "1.0.1", "releaseType": "AFTER_APPROVAL"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]
    print("Created 1.0.1", nv["id"])

WHATS_NEW = {
    "en-US": "The shop is open! Coin packs, the Starter Pack, the Piggy Bank and Remove Ads can now be bought.",
    "en-GB": "The shop is open! Coin packs, the Starter Pack, the Piggy Bank and Remove Ads can now be bought.",
    "ja": "ショップがオープン！コインパック、スターターパック、ブタの貯金箱、広告をなくすが購入できるようになりました。",
    "ko": "상점이 열렸어요! 코인 팩, 스타터 팩, 돼지 저금통, 광고 제거를 이제 구매할 수 있어요.",
    "zh-Hant": "商店開張了！現在可以購買金幣包、新手包、小豬撲滿和移除廣告。",
}
for loc in call("GET", f"/v1/appStoreVersions/{nv['id']}/appStoreVersionLocalizations")["data"]:
    code = loc["attributes"]["locale"]
    print("Locale", code, "description", "yes" if loc["attributes"].get("description") else "MISSING")
    if code in WHATS_NEW:
        call("PATCH", f"/v1/appStoreVersionLocalizations/{loc['id']}", {"data": {"type": "appStoreVersionLocalizations",
             "id": loc["id"], "attributes": {"whatsNew": WHATS_NEW[code]}}})
        print("  What's New set")
v = call("GET", f"/v1/appStoreVersions/{v['id']}")["data"]
print("Version 1.0 now:", v["attributes"].get("appStoreState"))
