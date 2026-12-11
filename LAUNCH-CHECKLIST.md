# SavoryMind — Italian Pilot Launch Checklist

Everything that has to be true in production before you tell the first
restaurant their link works. Walk through top to bottom. Each item is
either ✅ already shipped in code or 🛠 you have to do it.

---

## 1. Secrets in GitHub Actions

`Settings → Secrets and variables → Actions` on the repo. The deploy
workflows reference these by name; an empty secret = the feature
silently no-ops in production.

### Required for pilot

| Secret | Used by | Behavior if unset |
| --- | --- | --- |
| `RESEND_API_KEY` | Booking emails, reminders, daily briefing | Email sends silently skipped |
| `TWILIO_ACCOUNT_SID` | Booking SMS alerts to restaurant | SMS silently skipped |
| `TWILIO_AUTH_TOKEN` | Booking SMS alerts to restaurant | SMS silently skipped |
| `TWILIO_FROM_PHONE` | Booking SMS alerts (E.164, e.g. `+15555550100`) | SMS silently skipped |
| `SCHEDULER_SERVICE_ACCOUNT` | OIDC-gated internal cron endpoints | `/internal/jobs/*` returns 503 |
| `SCHEDULER_AUDIENCE` | OIDC-gated internal cron endpoints | `/internal/jobs/*` returns 503 |

### Already in place (don't touch)

`SECRET_KEY`, `SOCIAL_LOGIN_SECRET`, `ANTHROPIC_API_KEY`,
`CLOUD_SQL_PASSWORD`, `SENTRY_DSN`, `SPOTIFY_CLIENT_ID`,
`SPOTIFY_CLIENT_SECRET`, `TOKEN_ENCRYPTION_KEY`, `GOOGLE_CLIENT_ID`,
`APPLE_BUNDLE_ID`, `POSTHOG_API_KEY`, `STRIPE_SECRET_KEY`,
`STRIPE_PRICE_ID`, `STRIPE_WEBHOOK_SECRET`.

### For post-pilot (day 60+)

| Secret | Used by | Notes |
| --- | --- | --- |
| `STRIPE_RESTAURANT_PRICE_ID` | Restaurant €69/month subscription | **Shipped.** Set this (a recurring €69/month Price id from the Stripe dashboard) to turn on the `/restaurant/billing` checkout. Leave unset and the page shows "billing not available yet". |
| `STRIPE_RESTAURANT_ANNUAL_PRICE_ID` | Restaurant €690/year plan | Optional. A recurring €690/year Price id. Unset = the annual plan isn't offered. No trial on annual. |
| `STRIPE_RESTAURANT_FOUNDERS_PRICE_ID` | Founding offer, €149 for January–March 2027 | Optional. A **one-time** €149 Price id. Unset = the founding offer isn't offered. On sale until 31 Dec 2026 (Rome time), first 10 restaurants; ends by itself on 31 March 2027. Needs `STRIPE_RESTAURANT_PRICE_ID` too. |
| `STRIPE_RESTAURANT_TRIAL_DAYS` | Restaurant monthly-plan trial length | Optional. Defaults to `30` (the published "30-day free trial · no card required"): no card is asked at checkout and the subscription is cancelled at trial end if no card was added. Set `0` to switch the trial off. |

---

## 2. Cloud Scheduler jobs

GCP Console → Cloud Scheduler in the `savorymind` project, region
`europe-west1`. Each job posts an empty body to the listed URL with
OIDC auth (service account: `scheduler@savorymind.iam.gserviceaccount.com`
or whatever your existing inventory-digest job uses — same one).

| Cron | Target URL | Purpose |
| --- | --- | --- |
| `*/15 * * * *` | `https://api.savorymind.net/internal/jobs/booking-reminders` | 24h-before reminder to diners. Idempotent per booking. |
| `0 7 * * *` | `https://api.savorymind.net/internal/jobs/daily-briefing` | Morning email to each restaurant with today's bookings (08:00 Rome). |
| `0 6 * * 1` | `https://api.savorymind.net/internal/jobs/inventory-digest` | Weekly inventory digest (existing). |
| `0 * * * *` | `https://api.savorymind.net/internal/jobs/menu-of-the-day` | Hourly tick — broadcasts each restaurant's published menu by SMS to opted-in CRM customers at 11am restaurant-local. Idempotent per restaurant per local day. |
| `0 7 * * 1` | `https://api.savorymind.net/internal/jobs/weekly-digest` | Monday morning weekly Action Plan digest to restaurant operators (~8–9am Rome). Skips restaurants with zero actionable signals. |

For each: `Auth header` → `Add OIDC token`, audience matches
`SCHEDULER_AUDIENCE`.

---

## 3. Domain mappings

Already wired by `deploy-backend.yml` and `deploy-frontend.yml`:

- `api.savorymind.net` → backend Cloud Run service (`savorymind-api`)
- `savorymind.net` / `www.savorymind.net` → frontend Cloud Run service (`savorymind-web`)

After first deploy, confirm in Cloud Run → Manage Custom Domains
that both records are `Active` and the SSL certs say `Active`. DNS
records are CNAMEs to `ghs.googlehosted.com` (mapped automatically
by `gcloud run domain-mappings create`).

---

## 4. Database migrations

Runs automatically on Cloud Run startup via the FastAPI lifespan in
`backend/main.py` — `alembic upgrade head` against the Cloud SQL
instance. **No manual step needed.** After a deploy, tail the Cloud
Run logs and look for `Running upgrade ...` lines to confirm the
new migrations applied:

```
b3e9f1a72c84 → c8d2e4f6a193 (users.phone)
c8d2e4f6a193 → d9f4a2e1b56c (users.slug)
d9f4a2e1b56c → e7b3c9d12a4f (bookings.reminder_sent_at)
```

---

## 5. Pilot-specific: Italian restaurant invitation kit

Once the above is green, every Italian pilot restaurant you signed up
should:

1. **Sign up** at `savorymind.net/signup` as a restaurant account.
2. **Complete onboarding** (7 steps, all Italian).
3. **Set their alert phone** on the bookings page so SMS arrives.
4. **Grab their link** from the "Il tuo link prenotazioni" widget
   on the bookings page — copy → paste into their next WhatsApp
   broadcast to existing diners.

Sample WhatsApp text they can copy (for you to share with them):

> Ciao! 👋 Abbiamo un nuovo modo per prenotare: in 30 secondi e
> senza scaricare nulla. Ecco il link → https://savorymind.net/r/SLUG
> Ti aspettiamo!

---

## 6. Smoke test before going live

### 6a. One-URL readiness check (do this first)

After you've set the secrets above and the backend has redeployed, log
in once and hit `GET https://api.savorymind.net/health/deep` from your
browser's devtools (or `curl -H "Authorization: Bearer <token>"`).

You'll get a JSON snapshot of every pilot integration with one of three
states per item:

  - `enabled` — configured and ready
  - `misconfigured` — partially set (e.g. Twilio SID without auth token,
    Stripe secret without webhook). **Real bug; fix before launch.**
  - `dormant` — not configured (feature stays off, the rest of the app
    still works)

For a full pilot launch, every one of these should read `enabled`:

```
integrations:
  resend            (booking emails, reminders, briefings)
  twilio            (SMS alerts to restaurants)
  stripe_consumer   ($9.99/mo Premium)
  stripe_restaurant (€69/month restaurant plan)
  anthropic         (Flavor, Mood-to-Meal, Snap-a-Menu)
  google_signin     (mobile native sign-in)
  apple_signin      (mobile native sign-in — required for iOS)
  posthog           (funnel analytics)
  sentry            (error tracking)
  cloud_scheduler   (reminder + briefing crons)
  token_encryption  (Fernet key, must NOT be `dev_key` in prod)
```

A single `misconfigured` is the only reading worth blocking the
launch on. `dormant` is fine if you've explicitly decided to skip a
feature for the pilot. The response never includes secret VALUES — it
only reports presence — so it's safe to paste in slack while debugging.

### 6b. End-to-end smoke

In production, on the deployed app:

1. ☐ Sign up a test restaurant (e.g. `pilot-smoketest@savorymind.net`).
2. ☐ Complete onboarding in Italian.
3. ☐ Set the alert phone in the bookings page (your own phone for the test).
4. ☐ Open the share link in a private window — booking page loads in Italian.
5. ☐ Submit a guest booking. Expect:
   - Confirmation page reads "Prenotazione confermata!" (or "Richiesta inviata" if no slots).
   - Restaurant dashboard polls the new booking within ~10s and chimes.
   - Restaurant gets an email within ~30s.
   - Restaurant gets an SMS to the alert phone within ~30s.
6. ☐ Wait 24h, verify the reminder cron sends the diner a reminder
   (or fast-forward by inserting a booking with `date = tomorrow` in
   the DB and waiting one cron tick).
7. ☐ Next morning, verify daily briefing email arrived.

If any of those fail, check Cloud Run logs and the Resend/Twilio
dashboards for the actual API response.

---

## 7. After pilot — convert to paid

The restaurant billing flow is **shipped** (`/restaurant/billing`,
`/api/billing/restaurant/*`). Day 60 plan:

1. In the Stripe dashboard, create a recurring **€69/month** Price for the
   restaurant product. Copy its `price_…` id. Optionally also create a
   recurring **€690/year** Price and a **one-time €149** founding Price
   (`STRIPE_RESTAURANT_ANNUAL_PRICE_ID` / `STRIPE_RESTAURANT_FOUNDERS_PRICE_ID`).
2. Set the `STRIPE_RESTAURANT_PRICE_ID` GitHub secret to that id (and
   re-run the backend deploy). The existing `STRIPE_SECRET_KEY` +
   `STRIPE_WEBHOOK_SECRET` are reused — one webhook serves both products.
3. Add the restaurant product to the **same** Stripe webhook endpoint
   (`/api/billing/webhook`) — it already handles `checkout.session.completed`
   and `customer.subscription.*` for both plans. No new endpoint needed.
4. Email pilot restaurants: "Trial ends soon — subscribe here:
   savorymind.net/restaurant/billing". They check out, the webhook flips
   their `plan` to `pro`, and the billing page shows "You're subscribed".
5. The monthly plan starts with a 30-day free trial and no card
   (`STRIPE_RESTAURANT_TRIAL_DAYS`, default `30`). Turn on Stripe's trial
   reminder emails (Settings → Billing → Subscriptions and emails → free
   trial messaging) so owners get a link to add a card before day 30;
   without a card the subscription is cancelled when the trial ends.

Entitlement note: a restaurant's `plan` becomes `pro` while the
subscription is active/trialing, `free` when canceled. The dashboard is
**not** hard-gated on `pro` — a lapsed subscription shows a renew nudge
rather than bricking the restaurant mid-service. Tighten later if needed.

---

## 8. Mobile — iOS App Store + Google Play

See **`MOBILE-DEPLOY.md`** at the repo root for the full ordered
walkthrough. The short version:

1. Apple Developer ($99/yr) + Google Play ($25 one-time) — start here, Apple takes 1–2 days.
2. iOS: ASC API key → 3 GitHub secrets → `eas credentials` → `eas build` → `eas submit` → TestFlight.
3. Android: manual first AAB upload (Google's one-time gate) → service account JSON → 1 GitHub secret → `eas submit`.
4. Privacy URL + reviewer demo account → submit for review → Apple ~48h, Google ~few hours.

Codebase is fully ready — Expo SDK 55, EAS pipeline lives, iOS submit
config exists, Android submit config now exists too. Everything left is
accounts and credentials.

---

## Quick reference — endpoints

| Endpoint | Method | Auth | Purpose |
| --- | --- | --- | --- |
| `/api/public/restaurants/{slug}` | GET | none | Restaurant info + 14d availability |
| `/api/public/restaurants/{slug}/book` | POST | none, rate-limited | Guest booking |
| `/api/restaurant/bookings` | GET | restaurant | List today/future bookings |
| `/api/restaurant/bookings/{id}/confirm` | PATCH | restaurant | Mark pending → confirmed |
| `/api/auth/profile` | PATCH | any | Set restaurant.phone, restaurant.language, slug auto-generates from restaurant_name |
| `/internal/jobs/booking-reminders` | POST | OIDC | Day-before reminders |
| `/internal/jobs/daily-briefing` | POST | OIDC | Morning summary |
| `/internal/jobs/menu-of-the-day` | POST | OIDC | Hourly tick; broadcasts published menus by SMS at 11am restaurant-local |

---

## Reach me

If anything's red and you can't tell why, the Cloud Run logs for
`savorymind-api` plus the corresponding GitHub Actions run for the
last deploy will have the answer ~95% of the time. Sentry catches
the rest.
