#!/usr/bin/env bash
# One command for Google Play: push listing text, icon, feature graphic and
# phone screenshots (fastlane supply). Does NOT upload a build or roll out.
#
# Needs: gh (signed in), fastlane, and the Play service-account JSON:
#   PLAY_SERVICE_ACCOUNT_JSON_PATH (path to the .json key, outside git)
# The app must already exist in Play Console (package net.savorymind.app).
set -euo pipefail
cd "$(dirname "$0")/../.."   # mobile/
: "${PLAY_SERVICE_ACCOUNT_JSON_PATH:?set PLAY_SERVICE_ACCOUNT_JSON_PATH}"

node store/scripts/check-listing.cjs
bash store/scripts/fetch-screenshots.sh "${1:-main}"

fastlane supply --json_key "$PLAY_SERVICE_ACCOUNT_JSON_PATH" --package_name net.savorymind.app \
  --metadata_path store/fastlane/metadata/android \
  --skip_upload_apk true --skip_upload_aab true --skip_upload_changelogs true
echo "Done. Open Play Console to check the store listing; no release was created."
