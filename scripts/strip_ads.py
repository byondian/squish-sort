#!/usr/bin/env python3
"""Turns the checkout into the ads-free Squish Sort build (TestFlight workflow, no_ads on).

Run before `xcodegen generate`. It changes only the working copy on the CI Mac, never the repo:
  - the Google Mobile Ads and UMP packages are not linked into Squish Sort at all,
  - the Info.plist keys that only the ad SDK needs go (tracking prompt text, GAD ids, SKAdNetwork list),
  - the app's privacy manifest becomes the kids app's one, which declares no collected data.
The build also needs TESTER_FLAG=NOADS so AdsService compiles as its do-nothing stub.
"""
import pathlib
import shutil
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
spec = root / "project.yml"
lines = spec.read_text().splitlines(keepends=True)

drop_keys = ("AdMobInterstitialUnit:", "AdMobRewardedUnit:", "NSUserTrackingUsageDescription:",
             "GADApplicationIdentifier:", "GADDelayAppMeasurementInit:")
out, i, removed = [], 0, 0
while i < len(lines):
    line, stripped = lines[i], lines[i].strip()
    # Package definitions and the two target dependencies (each is the line plus the next one).
    # Package definitions (the name line and everything indented under it) and the two target
    # dependencies (the "- package" line and its "product" line).
    if stripped in ("GoogleMobileAds:", "GoogleUMP:", "- package: GoogleMobileAds", "- package: GoogleUMP"):
        indent = len(line) - len(line.lstrip())
        i += 1
        while i < len(lines) and lines[i].strip() and (len(lines[i]) - len(lines[i].lstrip())) > indent:
            i += 1
        removed += 1
        continue
    if stripped.startswith(drop_keys):
        i += 1
        removed += 1
        continue
    if stripped == "SKAdNetworkItems:":
        indent = len(line) - len(line.lstrip())
        i += 1
        while i < len(lines) and (len(lines[i]) - len(lines[i].lstrip())) > indent and lines[i].strip().startswith("- SKAdNetworkIdentifier"):
            i += 1
        removed += 1
        continue
    out.append(line)
    i += 1

text = "".join(out)
for must_go in ("GoogleMobileAds", "GoogleUMP", "NSUserTrackingUsageDescription", "SKAdNetwork", "GADApplicationIdentifier"):
    if must_go in text.replace("# (ADMOB_APP_ID", ""):
        # Comments may still mention them; only real keys and dependencies count.
        live = [l for l in text.splitlines() if must_go in l and not l.strip().startswith("#")]
        if live:
            sys.exit(f"strip_ads: {must_go} is still in project.yml: {live[0].strip()}")
spec.write_text(text)
shutil.copyfile(root / "Kids/Resources/PrivacyInfo.xcprivacy", root / "App/Resources/PrivacyInfo.xcprivacy")
print(f"strip_ads: {removed} ad entries removed from project.yml; privacy manifest now declares no collected data")
