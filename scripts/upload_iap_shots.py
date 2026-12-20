"""Upload App Review screenshots for the in-app purchases.

shots/shop.png goes on the coin packs, starter pack and piggy bank; shots/settings.png on Remove Ads.
Any existing review screenshot on those purchases is replaced. Submits nothing.
"""
import hashlib, json, os, time, urllib.error, urllib.request
import jwt

API = "https://api.appstoreconnect.apple.com"
IAPS = {"6848436536": "shop", "6848437830": "shop", "6848438612": "shop",
        "6848440784": "shop", "6848442066": "shop", "6835495967": "settings"}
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

for iap, name in IAPS.items():
    blob = open(f"shots/{name}.png", "rb").read()
    try:
        old = call("GET", f"/v2/inAppPurchases/{iap}/appStoreReviewScreenshot").get("data")
        if old: call("DELETE", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{old['id']}")
    except urllib.error.HTTPError:
        pass
    shot = call("POST", "/v1/inAppPurchaseAppStoreReviewScreenshots", {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
        "attributes": {"fileName": f"{name}.png", "fileSize": len(blob)},
        "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": iap}}}}})["data"]
    for op in shot["attributes"]["uploadOperations"]:
        hdrs = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
        req = urllib.request.Request(op["url"], data=blob[op["offset"]:op["offset"] + op["length"]], method=op["method"], headers=hdrs)
        urllib.request.urlopen(req, timeout=120).read()
    call("PATCH", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{shot['id']}", {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
        "id": shot["id"], "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()}}})
    print("Uploaded", name, "for", iap)
