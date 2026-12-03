# Store listing release: one command per platform

Everything the App Store and Google Play listings need lives in this folder:

| What | Where |
|---|---|
| iOS listing text, categories, age-rating answers (EAS Metadata) | `store.config.json` (en-US + it) |
| Google Play listing text (fastlane supply) | `fastlane/metadata/android/<locale>/` |
| Play icon 512x512 + feature graphic 1024x500 | `fastlane/metadata/android/en-US/images/` (made by `scripts/make-play-graphics.py`) |
| Screenshot capture scripts | `screenshots/capture-ios.sh`, `screenshots/capture-android.sh`, `screenshots/routes.txt` |
| Screenshot workflow | `.github/workflows/store-screenshots.yml` |
| Character-limit check | `scripts/check-listing.cjs` |
| App Review notes | `review-notes.txt` |

Neither command below uploads a build, creates a release or submits anything
for review. Those stay manual in App Store Connect / Play Console.

## 0. Screenshots (no secrets needed)

Actions tab, **Store Screenshots**, **Run workflow** on `main`. It builds the
real app with generic fixture data and captures:

- iPhone 6.9" (1320x2868), iPhone 6.5" (1284x2778), iPad 13" (2064x2752)
- Play phone (1080x1920)

Screens (order and routes in `screenshots/routes.txt`): restaurant
dashboard, bookings, menu margins, reviews, staff, tonight's forecast. Each
run's log lists the text on every screen (Vision OCR on iOS, UI dump on
Android), so a set can be checked without downloading it. iOS screens are
opened with a `-screenshotRoute` launch argument, Android with
`savorymind:///<route>` deep links.

The fixture data is switched on by `EXPO_PUBLIC_SCREENSHOT_FIXTURES=1`, which is
set only in that workflow. Store builds cannot carry it: `babel.config.js`
refuses to bundle inside an EAS build when it is set, and
`__tests__/screenshotFixturesGuard.test.js` fails if `eas.json` or `app.json`
ever sets it. Never add it to an EAS environment.

## 1. iOS (App Store Connect app 6769830917)

```bash
ASC_API_KEY_ID=XXXXXXXXXX ASC_API_ISSUER_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx \
ASC_API_KEY_P8_PATH=~/keys/AuthKey_XXXXXXXXXX.p8 \
bash mobile/store/scripts/push-ios.sh
```

Pushes the listing text with `eas metadata:push` (reads `metadataPath` from
`eas.json`), then the newest screenshots from the workflow with
`fastlane deliver`. Needs `gh` signed in, Node 22 and `fastlane`
(`brew install fastlane`). The first `eas metadata:push` may ask you to sign
in to Expo and Apple once. App Review contact, demo account and notes are
entered by hand in App Store Connect (see `review-notes.txt`): they are kept
out of git on purpose.

## 2. Google Play (package net.savorymind.app)

```bash
PLAY_SERVICE_ACCOUNT_JSON_PATH=~/keys/play-service-account.json \
bash mobile/store/scripts/push-android.sh
```

Pushes title, short and full description (en-US, it-IT), the 512 icon, the
feature graphic and the phone screenshots with `fastlane supply`. The app must
already exist in Play Console. Data safety, content rating (IARC), target
audience and App access (demo login) are filled in by hand in Play Console.

## Keys

Keep the `.p8` and the service-account JSON outside the repo. If you want CI
to run these later, add them as repository secrets (`ASC_API_KEY_ID`,
`ASC_API_ISSUER_ID`, `ASC_API_KEY_P8`, `PLAY_SERVICE_ACCOUNT_JSON`); the
screenshot workflow itself needs none.
