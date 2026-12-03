#!/usr/bin/env bash
# Download the newest successful "Store Screenshots" run's artifacts and lay
# them out the way fastlane deliver (iOS) and supply (Play) expect.
# Usage: fetch-screenshots.sh [branch]   (default: main)
# To take each platform from a specific run instead (for example when one job
# of the newest run failed), set IOS_RUN=<run id> and/or ANDROID_RUN=<run id>.
set -euo pipefail
BRANCH="${1:-main}"
STORE="$(cd "$(dirname "$0")/.." && pwd)"
REPO="BHDossantos/SavoryMind"

if [ -z "${IOS_RUN:-}" ] || [ -z "${ANDROID_RUN:-}" ]; then
  RUN_ID="$(gh run list -R "$REPO" --workflow store-screenshots.yml --branch "$BRANCH" --status success --limit 1 --json databaseId -q '.[0].databaseId')"
  [ -n "$RUN_ID" ] || { echo "No fully successful Store Screenshots run on $BRANCH. Run it, or set IOS_RUN / ANDROID_RUN."; exit 1; }
fi
IOS_RUN="${IOS_RUN:-$RUN_ID}"
ANDROID_RUN="${ANDROID_RUN:-$RUN_ID}"
echo "iOS screenshots from run $IOS_RUN, Play screenshots from run $ANDROID_RUN"

TMP="$(mktemp -d)"
gh run download "$IOS_RUN" -R "$REPO" -n store-screenshots-ios -D "$TMP/ios"
gh run download "$ANDROID_RUN" -R "$REPO" -n store-screenshots-android -D "$TMP/android" || echo "No Android artifact in that run; Play screenshots left as they are."

# iOS: deliver picks the device slot from the pixel size, so one locale folder holds all sizes.
rm -rf "$STORE/screenshots/out/ios" && mkdir -p "$STORE/screenshots/out/ios/en-US"
for size in ios-6.9 ios-6.5 ipad-13; do
  [ -d "$TMP/ios/$size" ] || continue
  for f in "$TMP/ios/$size"/*.png; do cp "$f" "$STORE/screenshots/out/ios/en-US/${size}_$(basename "$f")"; done
done

# Play: phone screenshots live inside the fastlane metadata tree.
if [ -d "$TMP/android/play-phone" ]; then
  PHONE="$STORE/fastlane/metadata/android/en-US/images/phoneScreenshots"
  rm -rf "$PHONE" && mkdir -p "$PHONE" && cp "$TMP/android/play-phone"/*.png "$PHONE/"
fi
echo "Screenshots ready under $STORE/screenshots/out/ios and $STORE/fastlane/metadata/android/en-US/images"
