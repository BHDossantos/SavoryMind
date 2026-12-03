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

while IFS='|' read -r order name route; do
  case "$order" in ''|'#'*) continue ;; esac
  if [ -n "$route" ]; then
    adb shell am start -W -a android.intent.action.VIEW -d "savorymind:///$route" "$PKG" >/dev/null
    sleep 8
  fi
  adb exec-out screencap -p > "$OUT/${order}-${name}.png"
  echo "saved ${order}-${name}.png"
done < "$HERE/routes.txt"
