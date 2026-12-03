#!/usr/bin/env bash
# Capture App Store screenshots from a simulator build of the real app.
# Usage: capture-ios.sh <path to SavoryMind.app> <output dir>
# The .app must be a Release simulator build bundled with
# EXPO_PUBLIC_SCREENSHOT_FIXTURES=1 (see store-screenshots.yml).
set -euo pipefail

APP="$1"
OUT="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
BUNDLE_ID="net.savorymind.app"
mkdir -p "$OUT"

# Newest installed iOS runtime.
RUNTIME="$(xcrun simctl list runtimes -j | python3 -c '
import json, sys
rs = [r for r in json.load(sys.stdin)["runtimes"] if r.get("isAvailable") and r["identifier"].startswith("com.apple.CoreSimulator.SimRuntime.iOS")]
rs.sort(key=lambda r: [int(x) for x in r["version"].split(".")])
print(rs[-1]["identifier"])')"
echo "Using runtime $RUNTIME"

# folder|expected size|device type names to try, in order
DEVICES=(
  "ios-6.9|1320x2868|iPhone 16 Pro Max;iPhone 17 Pro Max"
  "ios-6.5|1284x2778|iPhone 14 Plus;iPhone 13 Pro Max;iPhone 12 Pro Max"
  "ipad-13|2064x2752|iPad Pro 13-inch (M4);iPad Pro 13-inch (M5);iPad Air 13-inch (M3);iPad Air 13-inch (M2)"
)

devtype_id() {
  xcrun simctl list devicetypes -j | python3 -c '
import json, sys
want = sys.argv[1]
for d in json.load(sys.stdin)["devicetypes"]:
    if d["name"] == want:
        print(d["identifier"]); break' "$1"
}

shot() {
  local udid="$1" file="$2"
  xcrun simctl io "$udid" screenshot --type=png "$file" >/dev/null
  echo "  saved $(basename "$file") $(sips -g pixelWidth -g pixelHeight "$file" | awk '/pixel/{printf "%s ", $2}')"
}

for entry in "${DEVICES[@]}"; do
  IFS='|' read -r folder size names <<<"$entry"
  udid=""
  IFS=';' read -ra candidates <<<"$names"
  for name in "${candidates[@]}"; do
    dt="$(devtype_id "$name")"
    [ -n "$dt" ] || continue
    if udid="$(xcrun simctl create "shots-$folder" "$dt" "$RUNTIME" 2>/dev/null)"; then
      echo "== $folder on $name ($udid)"; break
    fi
  done
  if [ -z "$udid" ]; then echo "!! no simulator available for $folder"; continue; fi

  xcrun simctl boot "$udid"
  xcrun simctl bootstatus "$udid" -b >/dev/null
  xcrun simctl status_bar "$udid" override --time "9:41" --dataNetwork wifi --wifiMode active \
    --wifiBars 3 --cellularMode active --cellularBars 4 --batteryState charged --batteryLevel 100 || true
  xcrun simctl install "$udid" "$APP"
  mkdir -p "$OUT/$folder"

  xcrun simctl launch "$udid" "$BUNDLE_ID" >/dev/null
  sleep 25   # cold start of a Release build + fixture session restore

  # Read routes on fd 3 so no command in the loop can swallow the file from stdin.
  while IFS='|' read -r order name route <&3; do
    case "$order" in ''|'#'*) continue ;; esac
    if [ -n "$route" ]; then
      # Relaunch with the screen as a launch argument (read by the fixture
      # mode); the simulator would ask before opening a custom-scheme link.
      xcrun simctl terminate "$udid" "$BUNDLE_ID" >/dev/null 2>&1 || true
      xcrun simctl launch "$udid" "$BUNDLE_ID" -screenshotRoute "$route" >/dev/null
      sleep 20
    fi
    shot "$udid" "$OUT/$folder/${order}-${name}.png"
  done 3< "$HERE/routes.txt"
  n="$(ls "$OUT/$folder"/*.png | wc -l | tr -d ' ')"
  [ "$n" -eq 6 ] || { echo "!! $folder: expected 6 screenshots, got $n"; exit 1; }

  # Fail loudly if the device produced an unexpected size.
  for f in "$OUT/$folder"/*.png; do
    got="$(sips -g pixelWidth -g pixelHeight "$f" | awk '/pixelWidth/{w=$2} /pixelHeight/{h=$2} END{print w "x" h}')"
    [ "$got" = "$size" ] || { echo "!! $f is $got, expected $size"; exit 1; }
  done

  # What each screen shows, read back with Vision OCR (log only).
  swift "$HERE/ocr.swift" "$OUT/$folder"/*.png || echo "(ocr unavailable)"

  xcrun simctl shutdown "$udid" || true
  xcrun simctl delete "$udid" || true
done
