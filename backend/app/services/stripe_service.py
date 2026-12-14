"""Stripe billing integration for the consumer Premium subscription.

All Stripe access funnels through this module. The `stripe` SDK is imported
defensively: if the package isn't installed (e.g. a deploy that predates this
feature) the ImportError is swallowed and `is_configured()` returns False, so
the app still boots and billing endpoints respond 503 instead of 500.

Billing is "configured" only when the SDK is importable AND a secret key and a
recurring Price id are set. Until then the paywall still works — gated pages
show the upgrade screen — but the upgrade button reports billing isn't live.
"""
import logging
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from ..core.config import settings

logger = logging.getLogger(__name__)

try:
    import stripe as _stripe
except ImportError:  # SDK not installed — billing stays dormant.
    _stripe = None


def is_configured() -> bool:
    """True when Stripe can actually run a consumer checkout: SDK present + keys set."""
    return bool(_stripe and settings.stripe_secret_key and settings.stripe_price_id)


def is_restaurant_configured() -> bool:
    """True when Stripe can run the restaurant €69/month checkout: SDK present,
    secret key set, and the monthly restaurant Price id configured. Independent
    of the consumer Price so one product can ship before the other. The annual
    and founders Prices are optional extras on top of this (see
    available_restaurant_plans)."""
    return bool(_stripe and settings.stripe_secret_key and settings.stripe_restaurant_price_id)


def _client():
    if not is_configured():
        raise RuntimeError("Stripe is not configured.")
    _stripe.api_key = settings.stripe_secret_key
    return _stripe


def _restaurant_client():
    """Like _client() but gated on the restaurant Price being configured.
    Lets the restaurant flow ship even if the consumer Price is unset."""
    if not is_restaurant_configured():
        raise RuntimeError("Restaurant billing is not configured.")
    _stripe.api_key = settings.stripe_secret_key
    return _stripe


def get_or_create_customer(user) -> str:
    """Return this user's Stripe customer id, creating one if needed.

    The caller is responsible for persisting a newly created id onto the
    user row so later webhook lookups by customer id resolve.

    Customer creation only needs the secret key (not a Price), so this works
    when *either* the consumer or restaurant product is configured.
    """
    if is_configured():
        stripe = _client()
    elif is_restaurant_configured():
        stripe = _restaurant_client()
    else:
        raise RuntimeError("Stripe is not configured.")
    if user.stripe_customer_id:
        return user.stripe_customer_id
    customer = stripe.Customer.create(
        email=user.email,
        metadata={"user_id": str(user.id)},
    )
    return customer.id


def create_checkout_session(user, customer_id: str) -> str:
    """Create a subscription Checkout Session, return its hosted URL.

    When stripe_trial_days > 0 the subscription starts in a free trial: the
    card is collected now, the first charge is deferred. Trial subscriptions
    arrive with status "trialing", which the webhook treats as Premium.
    """
    stripe = _client()
    base = settings.frontend_url.rstrip("/")
    params = dict(
        mode="subscription",
        customer=customer_id,
        line_items=[{"price": settings.stripe_price_id, "quantity": 1}],
        success_url=f"{base}{settings.stripe_success_path}",
        cancel_url=f"{base}{settings.stripe_cancel_path}",
        client_reference_id=str(user.id),
        metadata={"user_id": str(user.id)},
        allow_promotion_codes=True,
    )
    if settings.stripe_trial_days > 0:
        params["subscription_data"] = {"trial_period_days": settings.stripe_trial_days}
    session = stripe.checkout.Session.create(**params)
    return session.url


# ── Restaurant plans ─────────────────────────────────────────────────────────
# Published on /pricing and in /legal/refunds:
#   monthly  — €69/month, 30-day free trial, no card required to start
#   annual   — €690/year ("2 months free"), no trial
#   founders — €149 paid upfront for January–March 2027, first 10 restaurants,
#              on sale until 31 December; it does NOT turn into a paid plan
#              automatically ("you continue after March 2027 only if you
#              choose a plan").
PLAN_MONTHLY = "monthly"
PLAN_ANNUAL = "annual"
PLAN_FOUNDERS = "founders"
RESTAURANT_PLANS = (PLAN_MONTHLY, PLAN_ANNUAL, PLAN_FOUNDERS)

_ROME = ZoneInfo("Europe/Rome")
# Sale window: "Offerta fondatori, fino al 31 dicembre" (Rome time).
FOUNDERS_SALE_ENDS = datetime(2027, 1, 1, 0, 0, tzinfo=_ROME)
# The founding period covers January–March 2027 and ends here.
FOUNDERS_ACCESS_ENDS = datetime(2027, 4, 1, 0, 0, tzinfo=_ROME)
# "Ristoranti fondatori · solo i primi 10".
FOUNDERS_SPOTS = 10
# A price ID alone must never activate a strictly limited offer. Until a durable,
# atomic reservation spans session creation, expiry and payment, fail closed.
FOUNDERS_INVENTORY_READY = False
# Marker written on a founders subscription once it is set to end with the
# founding period, so the webhook schedules that end exactly once and never
# overrides an owner who later chooses to continue in the billing portal.
FOUNDERS_END_SCHEDULED_KEY = "founders_end_scheduled"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def restaurant_price_ids() -> set:
    """Every configured recurring restaurant Price a subscription item may
    carry. The founders offer bills a one-time Price on the first invoice
    and keeps the monthly Price as its single subscription item."""
    return {p for p in (settings.stripe_restaurant_price_id,
                        settings.stripe_restaurant_annual_price_id) if p}


def founders_on_sale(now: Optional[datetime] = None) -> bool:
    return (now or _now()) < FOUNDERS_SALE_ENDS


def available_restaurant_plans(now: Optional[datetime] = None) -> list:
    """Plans that can be bought right now, in display order. Empty when
    restaurant billing isn't configured. Founders stays unavailable until a
    durable inventory reservation exists."""
    if not is_restaurant_configured():
        return []
    plans = [PLAN_MONTHLY]
    if settings.stripe_restaurant_annual_price_id:
        plans.append(PLAN_ANNUAL)
    if FOUNDERS_INVENTORY_READY and settings.stripe_restaurant_founders_price_id and founders_on_sale(now):
        plans.append(PLAN_FOUNDERS)
    return plans


def restaurant_trial_days(user) -> int:
    """Trial length the monthly plan gives this owner: the configured days,
    but only on a first subscription so the free trial can't be restarted
    by cancelling and subscribing again."""
    if settings.stripe_restaurant_trial_days <= 0:
        return 0
    if getattr(user, "stripe_subscription_id", None):
        return 0
    return settings.stripe_restaurant_trial_days


def founders_spots_taken() -> int:
    """Founders subscriptions sold so far, counted in Stripe (any status, so a
    refunded or cancelled founder still holds the spot). Stripe Search is
    eventually consistent (about a minute), so two purchases in the same
    minute could both get through at the last spot. Raises on provider
    errors; the caller fails closed."""
    stripe = _restaurant_client()
    taken = 0
    page = None
    while True:
        kwargs = {"query": f"metadata['plan']:'{PLAN_FOUNDERS}'", "limit": 100}
        if page:
            kwargs["page"] = page
        result = stripe.Subscription.search(**kwargs)
        taken += len(result.get("data") or [])
        if not result.get("has_more") or taken >= FOUNDERS_SPOTS:
            return taken
        page = result.get("next_page")


def create_restaurant_checkout_session(user, customer_id: str, plan: str = PLAN_MONTHLY) -> str:
    """Create a restaurant subscription Checkout Session, return its URL.

    monthly  — the €69/month Price. While a trial applies the session uses
               payment_method_collection="if_required", so Checkout asks for
               no card (nothing is due today), and
               trial_settings.end_behavior.missing_payment_method="cancel", so
               if the owner never adds a card the subscription is cancelled
               when the trial ends — nothing is ever charged — and the
               customer.subscription.deleted webhook drops the plan to free.
               ("pause" would leave a paused subscription behind; the terms
               say the trial "is never charged" and you only pay if you
               choose a plan, which "cancel" matches.)
    annual   — the €690/year Price, charged now, no trial.
    founders — the one-time €149 Price is billed on the first invoice (paid
               now), with the monthly Price as the subscription's only item
               on a trial that ends 1 April 2027 00:00 Rome time. The webhook
               then sets cancel_at_period_end (mark_founders_subscription_ending)
               so it ends with the founding period instead of rolling into
               €69/month.

    Every session carries plan=restaurant metadata so the webhook can tell
    the products apart (it also checks account_type and the Price)."""
    if plan not in available_restaurant_plans():
        raise ValueError(f"Restaurant plan {plan!r} is not available")
    stripe = _restaurant_client()
    base = settings.frontend_url.rstrip("/")
    monthly_item = {"price": settings.stripe_restaurant_price_id, "quantity": 1}
    params = dict(
        mode="subscription",
        customer=customer_id,
        line_items=[monthly_item],
        success_url=f"{base}{settings.stripe_restaurant_success_path}",
        cancel_url=f"{base}{settings.stripe_restaurant_cancel_path}",
        client_reference_id=str(user.id),
        metadata={"user_id": str(user.id), "plan": "restaurant", "offer": plan},
        allow_promotion_codes=True,
    )
    if plan == PLAN_MONTHLY:
        trial_days = restaurant_trial_days(user)
        if trial_days > 0:
            params["payment_method_collection"] = "if_required"
            params["subscription_data"] = {
                "trial_period_days": trial_days,
                "trial_settings": {"end_behavior": {"missing_payment_method": "cancel"}},
                "metadata": {"plan": PLAN_MONTHLY},
            }
    elif plan == PLAN_ANNUAL:
        params["line_items"] = [
            {"price": settings.stripe_restaurant_annual_price_id, "quantity": 1}
        ]
        params["subscription_data"] = {"metadata": {"plan": PLAN_ANNUAL}}
    elif plan == PLAN_FOUNDERS:
        params["line_items"] = [
            monthly_item,
            {"price": settings.stripe_restaurant_founders_price_id, "quantity": 1},
        ]
        params["subscription_data"] = {
            "trial_end": int(FOUNDERS_ACCESS_ENDS.timestamp()),
            "metadata": {"plan": PLAN_FOUNDERS, "user_id": str(user.id)},
        }
        # Checkout's summary shows the monthly Price "after the trial"; say
        # plainly that the founding period ends by itself.
        params["custom_text"] = {"submit": {"message": (
            "Offerta fondatori: €149 per gennaio–marzo 2027. Termina il 31 marzo 2027 "
            "e non si rinnova da sola: i €69/mese partono solo se scegli di continuare. / "
            "Founding offer: €149 for January–March 2027. It ends on 31 March 2027 and "
            "does not renew by itself: €69/month only starts if you choose to continue."
        )}}
    session = stripe.checkout.Session.create(**params)
    return session.url


def is_founders_subscription(sub) -> bool:
    return ((sub or {}).get("metadata") or {}).get("plan") == PLAN_FOUNDERS


def founders_end_needs_scheduling(sub) -> bool:
    """True for a founders subscription the webhook hasn't yet set to end
    with the founding period."""
    if not is_founders_subscription(sub) or sub.get("status") == "canceled":
        return False
    return (sub.get("metadata") or {}).get(FOUNDERS_END_SCHEDULED_KEY) != "1"


def mark_founders_subscription_ending(subscription_id: str):
    """Set a founders subscription to end when the founding period (its trial)
    ends, and record that this was done. Raises on provider errors so the
    webhook answers 503 and Stripe redelivers the event."""
    stripe = _restaurant_client()
    return stripe.Subscription.modify(
        subscription_id,
        cancel_at_period_end=True,
        metadata={FOUNDERS_END_SCHEDULED_KEY: "1"},
    )


def retrieve_subscription(subscription_id: str):
    """Fetch a Stripe Subscription object, or None if it can't be retrieved."""
    if not subscription_id:
        return None
    try:
        stripe = _client() if is_configured() else _restaurant_client()
        return stripe.Subscription.retrieve(subscription_id)
    except Exception:
        logger.exception("Failed to retrieve Stripe subscription %s", subscription_id)
        return None


def create_portal_session(customer_id: str, return_path: str = "/consumer/upgrade") -> str:
    """Create a billing-portal session so the user can manage / cancel.

    return_path defaults to the consumer upgrade page; restaurant callers
    pass "/restaurant/billing". The portal itself works for any customer
    regardless of which Price they're subscribed to, so this only needs
    one of the two Stripe configs to be live."""
    # Use whichever client is configured — the portal is product-agnostic.
    stripe = _client() if is_configured() else _restaurant_client()
    base = settings.frontend_url.rstrip("/")
    session = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=f"{base}{return_path}",
    )
    return session.url


def verify_webhook(payload: bytes, signature: str):
    """Verify + parse a webhook event. Raises ValueError on a bad signature.

    Works when either product is configured — the same webhook secret signs
    events for both the consumer and restaurant plans."""
    stripe = _client() if is_configured() else _restaurant_client()
    if not settings.stripe_webhook_secret:
        raise RuntimeError("STRIPE_WEBHOOK_SECRET is not set.")
    try:
        return stripe.Webhook.construct_event(
            payload, signature, settings.stripe_webhook_secret
        )
    except Exception as e:
        # Includes both signature-verification failures and malformed payloads.
        raise ValueError(f"Invalid Stripe webhook: {e}")


def period_end_to_datetime(ts: Optional[int]) -> Optional[datetime]:
    """Convert a Stripe unix timestamp to a naive-UTC datetime (matching the
    other DateTime columns on the model). None / unparseable → None."""
    if not ts:
        return None
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).replace(tzinfo=None)
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def cancellation_configured() -> bool:
    """Existing subscriptions do not require a new-sale Price to be configured."""
    return bool(_stripe and settings.stripe_secret_key)


def cancel_at_period_end(user):
    """Cancel only the authenticated user's existing subscription; never upsell."""
    if not cancellation_configured():
        raise RuntimeError('Subscription management is not configured')
    _stripe.api_key = settings.stripe_secret_key
    subscription = _stripe.Subscription.retrieve(user.stripe_subscription_id)
    customer = subscription.get('customer')
    if isinstance(customer, dict):
        customer = customer.get('id')
    if customer != user.stripe_customer_id:
        raise ValueError('Subscription ownership could not be verified')
    if subscription.get('status') == 'canceled' or subscription.get('cancel_at_period_end') is True:
        return subscription
    result = _stripe.Subscription.modify(user.stripe_subscription_id, cancel_at_period_end=True)
    if result.get('cancel_at_period_end') is not True and result.get('status') != 'canceled':
        raise RuntimeError('Provider did not confirm cancellation')
    return result
