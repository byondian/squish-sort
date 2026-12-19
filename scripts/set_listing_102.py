"""Renames the store listing to Squishy Jars on the app info and version 1.0.2 that are still being
prepared (not the live ones): the name in five languages, the name inside each description, and the
What's New text. Submits nothing; the live listing only changes when 1.0.2 is released."""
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

NAME, OLD = "Squishy Jars", "Squish Sort"
NEW = {
    "en-US": "Squish Sort has a new name: Squishy Jars! Same game, same squishies, and your progress is safe. Also new: a fresh look on the App Store.",
    "en-GB": "Squish Sort has a new name: Squishy Jars! Same game, same squishies, and your progress is safe. Also new: a fresh look on the App Store.",
    "ja": "Squish Sort は「Squishy Jars」に名前が変わりました！ゲームもスクイーズもそのまま、進み具合もそのままです。",
    "ko": "Squish Sort의 이름이 Squishy Jars로 바뀌었어요! 게임도 스퀴시도 그대로, 진행 상황도 그대로예요.",
    "zh-Hant": "Squish Sort 改名為 Squishy Jars！遊戲和捏捏都一樣，你的進度也都還在。",
}

infos = [i for i in call("GET", f"/v1/apps/{APP_ID}/appInfos")["data"] if i["attributes"].get("state") == "PREPARE_FOR_SUBMISSION"]
if len(infos) != 1: sys.exit(f"expected one app info being prepared, found {len(infos)}")
for l in call("GET", f"/v1/appInfos/{infos[0]['id']}/appInfoLocalizations?limit=50")["data"]:
    if l["attributes"].get("name") != NAME:
        call("PATCH", f"/v1/appInfoLocalizations/{l['id']}", {"data": {"type": "appInfoLocalizations", "id": l["id"], "attributes": {"name": NAME}}})
    print("name", l["attributes"]["locale"], "->", NAME)

versions = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[versionString]=1.0.2")["data"]
if not versions or versions[0]["attributes"].get("appStoreState") != "PREPARE_FOR_SUBMISSION": sys.exit("1.0.2 is not being prepared")
for l in call("GET", f"/v1/appStoreVersions/{versions[0]['id']}/appStoreVersionLocalizations?limit=50")["data"]:
    a, locale = l["attributes"], l["attributes"]["locale"]
    change = {"description": (a.get("description") or "").replace(OLD, NAME)}
    if locale in NEW: change["whatsNew"] = NEW[locale]
    call("PATCH", f"/v1/appStoreVersionLocalizations/{l['id']}", {"data": {"type": "appStoreVersionLocalizations", "id": l["id"], "attributes": change}})
    print("version text", locale, "old name left in description:", OLD in change["description"])

for i in call("GET", f"/v1/apps/{APP_ID}/appInfos")["data"]:
    for l in call("GET", f"/v1/appInfos/{i['id']}/appInfoLocalizations?limit=50")["data"]:
        print("CHECK", i["attributes"].get("state"), l["attributes"]["locale"], l["attributes"].get("name"))
