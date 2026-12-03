#!/usr/bin/env bash
# One command for iOS: push listing text (EAS Metadata) and screenshots
# (fastlane deliver) to App Store Connect app 6769830917. Does NOT upload a
# build and does NOT submit for review.
#
# Needs: gh (signed in), Node 22, fastlane, and an App Store Connect API key:
#   ASC_API_KEY_ID, ASC_API_ISSUER_ID, ASC_API_KEY_P8_PATH (path to the .p8 file, outside git)
#   EXPO_TOKEN (or `eas login`) for eas metadata.
set -euo pipefail
cd "$(dirname "$0")/../.."   # mobile/
: "${ASC_API_KEY_ID:?set ASC_API_KEY_ID}" "${ASC_API_ISSUER_ID:?set ASC_API_ISSUER_ID}" "${ASC_API_KEY_P8_PATH:?set ASC_API_KEY_P8_PATH}"

node store/scripts/check-listing.cjs
bash store/scripts/fetch-screenshots.sh "${1:-main}"

# 1. Listing text, categories, age rating answers.
EXPO_ASC_API_KEY_PATH="$ASC_API_KEY_P8_PATH" EXPO_ASC_KEY_ID="$ASC_API_KEY_ID" EXPO_ASC_ISSUER_ID="$ASC_API_ISSUER_ID" \
  npx --yes eas-cli@latest metadata:push --profile production

# 2. Screenshots (replaces the ones currently on the version being prepared).
KEY_JSON="$(mktemp)"
python3 - "$KEY_JSON" <<'PY'
import json, os, sys
json.dump({"key_id": os.environ["ASC_API_KEY_ID"], "issuer_id": os.environ["ASC_API_ISSUER_ID"],
           "key": open(os.environ["ASC_API_KEY_P8_PATH"]).read(), "in_house": False}, open(sys.argv[1], "w"))
PY
fastlane deliver --api_key_path "$KEY_JSON" --app_identifier net.savorymind.app \
  --skip_binary_upload true --skip_metadata true --skip_app_version_update true \
  --overwrite_screenshots true --screenshots_path store/screenshots/out/ios \
  --submit_for_review false --run_precheck_before_submit false --force true
rm -f "$KEY_JSON"
echo "Done. Open App Store Connect to check the listing; nothing was submitted for review."
