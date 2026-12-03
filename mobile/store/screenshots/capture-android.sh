#!/usr/bin/env bash
# Capture Google Play phone screenshots (1080x1920) from a running emulator.
# Usage: capture-android.sh <path to app-release.apk> <output dir>
# The APK must be bundled with EXPO_PUBLIC_SCREENSHOT_FIXTURES=1.
set -euo pipefail

APK="$1"
OUT="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
PKG="net.savorymind.app"
mkdir -p "$OUT"

adb wait-for-device
adb shell wm size 1080x1920
adb shell wm density 420
# Clean, fixed status bar (System UI demo mode).
adb shell settings put global sysui_demo_allowed 1
adb shell am broadcast -a com.android.systemui.demo -e command enter >/dev/null
adb shell am broadcast -a com.android.systemui.demo -e command clock -e hhmm 0941 >/dev/null
adb shell am broadcast -a com.android.systemui.demo -e command battery -e level 100 -e plugged false >/dev/null
adb shell am broadcast -a com.android.systemui.demo -e command network -e wifi show -e level 4 >/dev/null
adb shell am broadcast -a com.android.systemui.demo -e command notifications -e visible false >/dev/null

adb install -r "$APK"
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null
sleep 30   # cold start + fixture session restore

# Read routes on fd 3: adb shell would otherwise swallow the rest of the file from stdin.
count=0
while IFS='|' read -r order name route <&3; do
  case "$order" in ''|'#'*) continue ;; esac
  if [ -n "$route" ]; then
    adb shell am start -W -a android.intent.action.VIEW -d "savorymind:///$route" "$PKG" </dev/null >/dev/null
    sleep 8
  fi
  adb exec-out screencap -p </dev/null > "$OUT/${order}-${name}.png"
  size="$(python3 -c 'import struct,sys; d=open(sys.argv[1],"rb").read(24); print("%dx%d" % struct.unpack(">II", d[16:24]))' "$OUT/${order}-${name}.png")"
  # Log the visible text so a reviewer can check the screen without opening the image.
  adb shell uiautomator dump /sdcard/ui.xml </dev/null >/dev/null 2>&1 || true
  texts="$(adb exec-out cat /sdcard/ui.xml </dev/null 2>/dev/null | grep -o 'text="[^"]\+"' | sed 's/text="//; s/"$//' | head -14 | tr '\n' '|' || true)"
  echo "saved ${order}-${name}.png ${size} :: ${texts}"
  [ "$size" = "1080x1920" ] || { echo "!! unexpected size $size"; exit 1; }
  count=$((count + 1))
done 3< "$HERE/routes.txt"
[ "$count" -eq 6 ] || { echo "!! expected 6 screenshots, got $count"; exit 1; }
