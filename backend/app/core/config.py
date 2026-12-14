import os
from pydantic import field_validator
from pydantic_settings import BaseSettings


def _default_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if raw:
        try:
            import json
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass
        return [o.strip() for o in raw.split(",") if o.strip()]
    return [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://savorymind.net",
        "https://www.savorymind.net",
        "https://app.savorymind.net",
        "https://api.savorymind.net",
    ]


class Settings(BaseSettings):
    app_name: str = "SavoryMind API"
    app_env: str = "development"  # APP_ENV=production for unmanaged production hosts
    database_url: str = "sqlite:///./savorymind.db"
    cors_origins: list[str] = _default_cors_origins()
    # Optional extra origin pattern (CORS_ORIGIN_REGEX). Empty by default:
    # the live app runs on Render with the explicit cors_origins list above,
    # and a pattern like https://savorymind-*.a.run.app can be matched by
    # anyone who names a Cloud Run service "savorymind-...", which would get
    # credentialed access to the API. cloudbuild.yaml already passes the
    # frontend's exact URL in CORS_ORIGINS, so Cloud Run needs no pattern.
    cors_origin_regex: str = ""
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    social_login_secret: str = ""

    # Refresh-token cookie. Defaults are safe for production; overridden by
    # env vars for local dev (no HTTPS, no shared parent domain).
    cookie_name: str = "sm_refresh"
    cookie_secure: bool = True
    cookie_samesite: str = "lax"  # "strict" would block the OAuth round-trip from /api/auth/...
    cookie_domain: str = ""        # empty = host-only; prod sets ".savorymind.net"
    cookie_path: str = "/"

    # Native billing: map real App Store/Play product IDs to premium or pro.
    # Empty configuration fails closed; never ship server keys to mobile.
    revenuecat_secret_api_key: str = ""
    revenuecat_webhook_authorization: str = ""
    revenuecat_products: dict[str, str] = {}
    revenuecat_allow_sandbox: bool = False

    # Email (Resend). Empty string disables sends — useful in dev.
    resend_api_key: str = ""
    resend_from_email: str = "noreply@savorymind.net"

    # SMS (Twilio) — booking alerts to restaurants. Dormant unless all three
    # are set; without them send_sms is a no-op and the email channel still
    # works.
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_phone: str = ""

    # Error tracking (Sentry). Empty string disables Sentry entirely.
    sentry_dsn: str = ""
    sentry_environment: str = "development"

    # Spotify OAuth (real provider integration). Empty CLIENT_ID disables
    # the Spotify connect feature — endpoints respond with 503 so the UI can
    # gracefully fall back to the stub.
    # Register an app at developer.spotify.com → set the redirect URI to
    # SPOTIFY_REDIRECT_URI in the dashboard and provide both halves below.
    spotify_client_id: str = ""
    spotify_client_secret: str = ""
    spotify_redirect_uri: str = "http://localhost:8000/api/oauth/spotify/callback"
    # Where to send the user after Spotify redirects back to us. Path is
    # appended; defaults to the social-connect page.
    frontend_url: str = "http://localhost:3000"

    # Square POS integration (real provider). Empty SQUARE_APP_ID disables
    # POS connect — endpoints respond 503 so the UI falls back gracefully.
    # Register an app at developer.squareup.com; set the redirect to
    # SQUARE_REDIRECT_URI. square_environment is "sandbox" or "production".
    square_app_id: str = ""
    square_app_secret: str = ""
    square_redirect_uri: str = "http://localhost:8000/api/restaurant/pos/square/callback"
    square_environment: str = "sandbox"
    square_api_version: str = "2024-06-04"

    # Fernet key (32-byte url-safe base64) used to encrypt OAuth tokens at
    # rest in the social_connections table. Set explicitly in every environment;
    # keep existing keys stable to retain access to encrypted data. Generate a
    # new key for a new environment with: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
    token_encryption_key: str = ""

    # Google OAuth — Client ID of the Google OAuth app that mobile/web uses.
    # Required as the `aud` claim on Google-issued ID tokens; without it the
    # /api/auth/google endpoint refuses to verify (returns 503). Set on the
    # mobile/web side via EXPO_PUBLIC_GOOGLE_CLIENT_ID / GOOGLE_CLIENT_ID and
    # registered at console.cloud.google.com → APIs & Services → Credentials.
    google_client_id: str = ""

    # Apple Sign in — bundle identifier of the iOS app (e.g. "net.savorymind.app").
    # Used as the audience claim in Apple's ID token. Must match the
    # bundleIdentifier in mobile/app.json. App Store review rejects any app
    # offering Google sign-in unless Apple sign-in is also offered, so this
    # is required for iOS distribution. Web doesn't use Apple sign-in.
    apple_bundle_id: str = ""

    # Stripe billing — powers the consumer Premium subscription. Billing is
    # dormant until stripe_secret_key + stripe_price_id are set: checkout
    # endpoints return 503 and paywalled pages show the upgrade screen with
    # a "billing not available yet" message instead of a broken checkout.
    #   stripe_secret_key     — server-side API key (sk_live_… / sk_test_…)
    #   stripe_price_id       — recurring Price for the Premium plan, created
    #                           in the Stripe dashboard (price_…)
    #   stripe_webhook_secret — signing secret for POST /api/billing/webhook
    #                           (whsec_…); without it the webhook rejects all
    #                           events as unverified.
    stripe_secret_key: str = ""
    stripe_price_id: str = ""
    stripe_webhook_secret: str = ""
    # Free-trial length for new Premium subscriptions, in days. The card is
    # collected at checkout but the first charge is deferred this many days.
    # Set to 0 to disable the trial (charge immediately).
    stripe_trial_days: int = 7
    # Where Stripe Checkout returns the user. Appended to frontend_url.
    stripe_success_path: str = "/consumer/upgrade?status=success"
    stripe_cancel_path: str = "/consumer/upgrade?status=cancel"

    # Restaurant subscription (€69/month, published on /pricing). Separate
    # recurring Price from the consumer plan so the two products bill
    # independently. Dormant until stripe_restaurant_price_id is set —
    # restaurant billing endpoints respond 503 and the billing page shows
    # "not available yet".
    #   stripe_restaurant_price_id          — recurring €69/month Price (required)
    #   stripe_restaurant_annual_price_id   — recurring €690/year Price (optional)
    #   stripe_restaurant_founders_price_id — ONE-TIME €149 Price for the
    #       founding offer, January–March 2027 (optional)
    # An optional Price left unset means that plan is simply not offered: the
    # restaurant status endpoint lists only the plans that can be bought.
    # The shared stripe_secret_key + stripe_webhook_secret above also gate it.
    stripe_restaurant_price_id: str = ""
    stripe_restaurant_annual_price_id: str = ""
    stripe_restaurant_founders_price_id: str = ""
    # Free-trial length for the restaurant MONTHLY plan, in days. The site
    # promises "30-day free trial · no card required", so while this is > 0
    # Checkout does not ask for a card and the subscription is cancelled at
    # the end of the trial if the owner never added one. 0 disables the trial
    # (card collected, charged immediately). Override with
    # STRIPE_RESTAURANT_TRIAL_DAYS; a blank value keeps this default.
    stripe_restaurant_trial_days: int = 30
    # Where restaurant Checkout returns the owner. Appended to frontend_url.
    stripe_restaurant_success_path: str = "/restaurant/billing?status=success"
    stripe_restaurant_cancel_path: str = "/restaurant/billing?status=cancel"

    @field_validator("secret_key", "social_login_secret", "token_encryption_key")
    @classmethod
    def _require_explicit_keys(cls, value):
        if not value or not value.strip():
            raise ValueError("Set an explicit private key in the environment; shared defaults are disabled")
        return value

    @field_validator("stripe_trial_days", mode="before")
    @classmethod
    def _blank_int_to_zero(cls, v):
        """The deploy passes these as env vars; an unset GitHub secret renders
        as an empty string, which pydantic would reject when coercing to int and
        crash startup. Treat blank as 0 (charge immediately / no trial)."""
        if v is None or (isinstance(v, str) and v.strip() == ""):
            return 0
        return v

    @field_validator("stripe_restaurant_trial_days", mode="before")
    @classmethod
    def _blank_restaurant_trial_to_default(cls, v):
        """A blank STRIPE_RESTAURANT_TRIAL_DAYS keeps the published 30-day
        trial instead of crashing startup or silently dropping the trial.
        Set it to an explicit 0 to switch the trial off."""
        if v is None or (isinstance(v, str) and v.strip() == ""):
            return 30
        return v

    class Config:
        env_file = ".env"


settings = Settings()
