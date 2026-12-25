"""Tier-based feature entitlements for restaurants.

SavoryMind sells one restaurant plan today: €69/month or €690/year, plus the
founding offer (€149 for January–March 2027). Every paying restaurant is
"pro" and gets every feature. The starter / growth / pro tiers below are
internal gates kept for a possible tiered price list later; they are not
prices. The `has_feature` helper is the gate the frontend and route guards
consult.

If tiered Stripe Prices are ever added, each tier maps to its own Price id.
Until then all paid users fall back to "pro" (entitled to everything).

| Tier    | Includes                                                 |
| ------- | -------------------------------------------------------- |
| starter | bookings · booking link · menu broadcast · CRM · billing |
| growth  | + marketing campaigns · food waste · staff insights      |
|         |   · reports · review-response AI · weekly digest         |
| pro     | + inventory · advanced AI · multi-user                   |
"""
from __future__ import annotations

from ..models.user import User


TIER_STARTER = "starter"
TIER_GROWTH  = "growth"
TIER_PRO     = "pro"

# Order matters — higher index implies a superset.
TIER_RANK = {TIER_STARTER: 0, TIER_GROWTH: 1, TIER_PRO: 2}


# Feature → minimum tier required. Adding a new tier-gated feature is one
# line here; the frontend reads the same map via /entitlements.
FEATURE_MIN_TIER = {
    "bookings":          TIER_STARTER,
    "booking_link":      TIER_STARTER,
    "menu_broadcast":    TIER_STARTER,
    "crm":               TIER_STARTER,
    "billing":           TIER_STARTER,

    "marketing":         TIER_GROWTH,
    "campaigns":         TIER_GROWTH,
    "food_waste":        TIER_GROWTH,
    "staff_insights":    TIER_GROWTH,
    "reports":           TIER_GROWTH,
    "review_response":   TIER_GROWTH,
    "weekly_digest":     TIER_GROWTH,

    "inventory":         TIER_PRO,
    "advanced_ai":       TIER_PRO,
    "multi_user":        TIER_PRO,
    "predictions":       TIER_PRO,
}


def current_tier(user: User) -> str:
    """Return the operator's currently-entitled tier. Free users get
    starter-only access to the marketing screens; paying users without a
    tier explicitly set get pro so the pilot keeps working until tiered
    Stripe Prices are configured."""
    plan = (user.plan or "free").lower()
    if plan == "free":
        # Free users still get the booking link + CRM + menu broadcast —
        # that's the wedge that pulls them onto a paid tier. We just
        # don't unlock growth/pro features.
        return TIER_STARTER
    # Tier column (if set on the user) takes precedence over the legacy plan.
    tier = getattr(user, "restaurant_tier", None)
    if tier in TIER_RANK:
        return tier
    # Legacy entitlement: any active "pro" plan grants every feature.
    return TIER_PRO


def has_feature(user: User, feature: str, overrides: dict | None = None) -> bool:
    """True when the feature is unlocked. A per-account override (from the
    feature_overrides table) wins over the tier default in both directions —
    it can grant a locked feature or revoke an unlocked one."""
    if overrides and feature in overrides:
        return bool(overrides[feature])
    needed = FEATURE_MIN_TIER.get(feature, TIER_STARTER)
    return TIER_RANK[current_tier(user)] >= TIER_RANK[needed]


def entitlements_for(user: User, overrides: dict | None = None) -> dict:
    tier = current_tier(user)
    return {
        "tier": tier,
        "features": {f: has_feature(user, f, overrides) for f in FEATURE_MIN_TIER},
        "overrides": dict(overrides or {}),
    }


def overrides_map(db, user_id: int) -> dict:
    """Load {feature: enabled} overrides for a restaurant. Deploy-free flag
    control: flip a feature_overrides row and the entitlement changes on the
    next request — no release needed (notes §5.2)."""
    from ..models.feature_override import FeatureOverride
    rows = db.query(FeatureOverride).filter(FeatureOverride.user_id == user_id).all()
    return {r.feature: r.enabled for r in rows}
