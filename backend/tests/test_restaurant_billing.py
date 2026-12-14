"""Restaurant subscription billing tests (€69/month, €690/year, founders €149).

Mirrors the consumer billing suite but for the restaurant plan: the
checkout endpoint is restaurant-only and 503s until the restaurant Price
is configured, the status endpoint reports the right shape, and the
webhook flips a restaurant's plan to "pro" (not "premium") when its
subscription goes active. Nothing here touches Stripe's network —
checkout/portal are monkeypatched; the webhook is signed locally.
"""
import hashlib
import hmac
import json
import time

import pytest

pytestmark = pytest.mark.usefixtures("block_stripe_subscription_network")

from .conftest import register_user, auth_headers

WEBHOOK_SECRET = "whsec_test_secret_for_restaurant_billing"


def _sign(event: dict, secret: str = WEBHOOK_SECRET):
    payload = json.dumps(event).encode()
    ts = int(time.time())
    signed = str(ts).encode() + b"." + payload
    sig = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return payload, f"t={ts},v1={sig}"


def _configure_restaurant_billing(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_dummy")
    monkeypatch.setattr(settings, "stripe_restaurant_price_id", "price_restaurant_dummy")
    monkeypatch.setattr(settings, "stripe_webhook_secret", WEBHOOK_SECRET)


def _register_restaurant(client, email="owner@example.com"):
    token, user = register_user(client, email=email, account_type="restaurant")
    return token, user


# ── /billing/restaurant/status ───────────────────────────────────────────────

def test_restaurant_status_for_free_restaurant(client):
    token, _ = _register_restaurant(client)
    r = client.get("/api/billing/restaurant/status", headers=auth_headers(token))
    assert r.status_code == 200
    body = r.json()
    assert body["plan"] == "free"
    assert body["is_pro"] is False
    assert body["billing_configured"] is False  # unconfigured in tests
    assert body["trial_days"] == 30             # config default: 30-day trial
    assert body["plans"] == []                  # nothing on sale while unconfigured


def test_restaurant_status_rejects_non_restaurant(client):
    token, _ = register_user(client, email="diner@example.com", account_type="consumer")
    r = client.get("/api/billing/restaurant/status", headers=auth_headers(token))
    assert r.status_code == 403


# ── /billing/restaurant/checkout ─────────────────────────────────────────────

def test_restaurant_checkout_503_when_unconfigured(client):
    token, _ = _register_restaurant(client)
    r = client.post("/api/billing/restaurant/checkout", headers=auth_headers(token))
    assert r.status_code == 503


def test_restaurant_checkout_403_for_consumer(client, monkeypatch):
    _configure_restaurant_billing(monkeypatch)
    token, _ = register_user(client, email="c@example.com", account_type="consumer")
    r = client.post("/api/billing/restaurant/checkout", headers=auth_headers(token))
    assert r.status_code == 403


def test_restaurant_checkout_happy_path(client, monkeypatch):
    _configure_restaurant_billing(monkeypatch)
    token, _ = _register_restaurant(client)

    from app.services import stripe_service
    monkeypatch.setattr(stripe_service, "get_or_create_customer", lambda u: "cus_rest_123")
    monkeypatch.setattr(
        stripe_service, "create_restaurant_checkout_session",
        lambda u, cid, plan="monthly": "https://checkout.stripe.com/c/rest_session",
    )
    r = client.post("/api/billing/restaurant/checkout", headers=auth_headers(token))
    assert r.status_code == 200
    assert r.json()["url"] == "https://checkout.stripe.com/c/rest_session"


def test_restaurant_checkout_409_when_already_pro(client, monkeypatch):
    _configure_restaurant_billing(monkeypatch)
    token, user = _register_restaurant(client)
    # Flip to pro directly.
    from app.models.user import User
    from app.core.database import SessionLocal
    db = SessionLocal()
    db.query(User).filter(User.id == user["id"]).update({"plan": "pro"})
    db.commit(); db.close()
    r = client.post("/api/billing/restaurant/checkout", headers=auth_headers(token))
    assert r.status_code == 409


# ── webhook → restaurant entitlement ─────────────────────────────────────────

def test_webhook_sets_restaurant_to_pro_not_premium(client, monkeypatch):
    """A subscription.updated for a restaurant account must grant 'pro',
    never 'premium' — the two products are distinct."""
    _configure_restaurant_billing(monkeypatch)
    token, user = _register_restaurant(client)

    # Attach a known customer id so the webhook resolves this user.
    from app.models.user import User
    from app.core.database import SessionLocal
    db = SessionLocal()
    db.query(User).filter(User.id == user["id"]).update({"stripe_customer_id": "cus_rest_123"})
    db.commit(); db.close()

    event = {
        "type": "customer.subscription.updated",
        "data": {"object": {
            "id": "sub_rest_1",
            "customer": "cus_rest_123",
            "status": "active",
            "current_period_end": int(time.time()) + 30 * 86400,
        }},
    }
    from app.services import stripe_service
    from .test_billing import subscription_snapshot
    monkeypatch.setattr(stripe_service, "retrieve_subscription", lambda _: subscription_snapshot(
        sid="sub_rest_1", customer="cus_rest_123", price="price_restaurant_dummy"))
    payload, sig = _sign(event)
    r = client.post(
        "/api/billing/webhook",
        data=payload,
        headers={"stripe-signature": sig, "content-type": "application/json"},
    )
    assert r.status_code == 200

    db = SessionLocal()
    row = db.query(User).filter(User.id == user["id"]).first()
    plan, status = row.plan, row.subscription_status
    db.close()
    assert plan == "pro"
    assert status == "active"


def test_webhook_canceled_reverts_restaurant_to_free(client, monkeypatch):
    _configure_restaurant_billing(monkeypatch)
    token, user = _register_restaurant(client)

    from app.models.user import User
    from app.core.database import SessionLocal
    db = SessionLocal()
    db.query(User).filter(User.id == user["id"]).update(
        {"stripe_customer_id": "cus_rest_9", "stripe_subscription_id": "sub_rest_9", "plan": "pro"}
    )
    db.commit(); db.close()

    event = {
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_rest_9", "customer": "cus_rest_9", "status": "canceled"}},
    }
    payload, sig = _sign(event)
    r = client.post(
        "/api/billing/webhook",
        data=payload,
        headers={"stripe-signature": sig, "content-type": "application/json"},
    )
    assert r.status_code == 200

    db = SessionLocal()
    row = db.query(User).filter(User.id == user["id"]).first()
    plan = row.plan
    db.close()
    assert plan == "free"


# ── plans: trial without card, annual, founders ─────────────────────────────

from datetime import datetime, timezone


class _FakeSession:
    url = "https://checkout.stripe.com/c/fake"


def _capture_checkout(monkeypatch):
    from app.services import stripe_service
    captured = {}

    def _fake_create(**kwargs):
        captured.update(kwargs)
        return _FakeSession()

    monkeypatch.setattr(stripe_service._stripe.checkout.Session, "create", _fake_create)
    return captured


class _Owner:
    id = 7
    stripe_subscription_id = None


def _configure_all_plans(monkeypatch):
    from app.core.config import settings
    _configure_restaurant_billing(monkeypatch)
    monkeypatch.setattr(settings, "stripe_restaurant_annual_price_id", "price_annual_dummy")
    monkeypatch.setattr(settings, "stripe_restaurant_founders_price_id", "price_founders_dummy")
    from app.services import stripe_service
    # Exercise the dormant implementation separately from its release gate.
    monkeypatch.setattr(stripe_service, "FOUNDERS_INVENTORY_READY", True)


def test_trial_days_blank_env_keeps_30_and_zero_disables(monkeypatch):
    from app.core.config import Settings
    for value, expected in (("", 30), ("0", 0), ("14", 14)):
        monkeypatch.setenv("STRIPE_RESTAURANT_TRIAL_DAYS", value)
        assert Settings().stripe_restaurant_trial_days == expected


def test_monthly_checkout_trial_needs_no_card_and_cancels_without_one(monkeypatch):
    from app.services import stripe_service
    _configure_restaurant_billing(monkeypatch)
    captured = _capture_checkout(monkeypatch)
    url = stripe_service.create_restaurant_checkout_session(_Owner(), "cus_1", "monthly")
    assert url == _FakeSession.url
    assert captured["mode"] == "subscription"
    assert captured["line_items"] == [{"price": "price_restaurant_dummy", "quantity": 1}]
    assert captured["payment_method_collection"] == "if_required"
    sub = captured["subscription_data"]
    assert sub["trial_period_days"] == 30
    assert sub["trial_settings"] == {"end_behavior": {"missing_payment_method": "cancel"}}


def test_monthly_checkout_without_trial_collects_card(monkeypatch):
    from app.core.config import settings
    from app.services import stripe_service
    _configure_restaurant_billing(monkeypatch)
    monkeypatch.setattr(settings, "stripe_restaurant_trial_days", 0)
    captured = _capture_checkout(monkeypatch)
    stripe_service.create_restaurant_checkout_session(_Owner(), "cus_1", "monthly")
    assert "payment_method_collection" not in captured  # Stripe default: always
    assert "subscription_data" not in captured


def test_trial_is_only_for_a_first_subscription(monkeypatch):
    from app.services import stripe_service
    _configure_restaurant_billing(monkeypatch)
    captured = _capture_checkout(monkeypatch)

    class _Returning(_Owner):
        stripe_subscription_id = "sub_old"

    assert stripe_service.restaurant_trial_days(_Returning()) == 0
    stripe_service.create_restaurant_checkout_session(_Returning(), "cus_1", "monthly")
    assert "payment_method_collection" not in captured
    assert "subscription_data" not in captured


def test_annual_checkout_uses_annual_price_and_no_trial(monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    captured = _capture_checkout(monkeypatch)
    stripe_service.create_restaurant_checkout_session(_Owner(), "cus_1", "annual")
    assert captured["line_items"] == [{"price": "price_annual_dummy", "quantity": 1}]
    assert "payment_method_collection" not in captured
    assert "trial_period_days" not in captured["subscription_data"]
    assert captured["metadata"]["offer"] == "annual"


def test_founders_checkout_bills_149_now_and_runs_to_end_of_march(monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    monkeypatch.setattr(stripe_service, "_now", lambda: datetime(2026, 12, 11, tzinfo=timezone.utc))
    captured = _capture_checkout(monkeypatch)
    stripe_service.create_restaurant_checkout_session(_Owner(), "cus_1", "founders")
    assert captured["line_items"] == [
        {"price": "price_restaurant_dummy", "quantity": 1},
        {"price": "price_founders_dummy", "quantity": 1},
    ]
    sub = captured["subscription_data"]
    # 1 April 2027 00:00 Europe/Rome (CEST, UTC+2) = 31 March 22:00 UTC.
    assert sub["trial_end"] == int(datetime(2027, 3, 31, 22, 0, tzinfo=timezone.utc).timestamp())
    assert sub["metadata"]["plan"] == "founders"
    assert "payment_method_collection" not in captured  # the €149 is paid now
    assert "31 March 2027" in captured["custom_text"]["submit"]["message"]


def test_unset_prices_mean_plans_not_offered(monkeypatch):
    from app.services import stripe_service
    _configure_restaurant_billing(monkeypatch)
    assert stripe_service.available_restaurant_plans() == ["monthly"]
    with pytest.raises(ValueError):
        stripe_service.create_restaurant_checkout_session(_Owner(), "cus_1", "annual")


def test_founders_off_sale_from_1_january_rome(monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    before = datetime(2026, 12, 31, 22, 59, tzinfo=timezone.utc)  # 23:59 Rome
    after = datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc)    # 00:00 Rome
    assert stripe_service.available_restaurant_plans(before) == ["monthly", "annual", "founders"]
    assert stripe_service.available_restaurant_plans(after) == ["monthly", "annual"]


def test_status_lists_available_plans(client, monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    monkeypatch.setattr(stripe_service, "_now", lambda: datetime(2026, 12, 11, tzinfo=timezone.utc))
    token, _ = _register_restaurant(client)
    body = client.get("/api/billing/restaurant/status", headers=auth_headers(token)).json()
    assert body["plans"] == ["monthly", "annual", "founders"]
    assert body["trial_days"] == 30
    assert body["founders_spots"] == 10


def _checkout(client, token, plan):
    return client.post("/api/billing/restaurant/checkout", json={"plan": plan},
                       headers=auth_headers(token))


def _stub_customer_and_session(monkeypatch, seen):
    from app.services import stripe_service
    monkeypatch.setattr(stripe_service, "get_or_create_customer", lambda u: "cus_rest_123")

    def _session(u, cid, plan="monthly"):
        seen.append(plan)
        return "https://checkout.stripe.com/c/" + plan
    monkeypatch.setattr(stripe_service, "create_restaurant_checkout_session", _session)


def test_checkout_rejects_unknown_plan(client, monkeypatch):
    _configure_all_plans(monkeypatch)
    token, _ = _register_restaurant(client)
    assert _checkout(client, token, "lifetime").status_code == 422


def test_checkout_409_for_plan_without_price(client, monkeypatch):
    _configure_restaurant_billing(monkeypatch)  # monthly only
    token, _ = _register_restaurant(client)
    seen = []
    _stub_customer_and_session(monkeypatch, seen)
    assert _checkout(client, token, "annual").status_code == 409
    assert _checkout(client, token, "founders").status_code == 409
    assert seen == []


def test_checkout_passes_plan_through(client, monkeypatch):
    _configure_all_plans(monkeypatch)
    token, _ = _register_restaurant(client)
    seen = []
    _stub_customer_and_session(monkeypatch, seen)
    r = _checkout(client, token, "annual")
    assert r.status_code == 200 and r.json()["url"].endswith("/annual")
    assert seen == ["annual"]


def test_founders_inventory_gate_blocks_checkout_even_with_configured_price(client, monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    monkeypatch.setattr(stripe_service, "FOUNDERS_INVENTORY_READY", False)
    monkeypatch.setattr(stripe_service, "_now", lambda: datetime(2026, 12, 11, tzinfo=timezone.utc))
    token, _ = _register_restaurant(client)
    seen = []
    _stub_customer_and_session(monkeypatch, seen)
    assert stripe_service.available_restaurant_plans() == ["monthly", "annual"]
    assert _checkout(client, token, "founders").status_code == 409
    assert seen == []


def test_founders_checkout_refused_when_spots_taken(client, monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    monkeypatch.setattr(stripe_service, "_now", lambda: datetime(2026, 12, 11, tzinfo=timezone.utc))
    token, _ = _register_restaurant(client)
    seen = []
    _stub_customer_and_session(monkeypatch, seen)
    monkeypatch.setattr(stripe_service, "founders_spots_taken", lambda: 10)
    r = _checkout(client, token, "founders")
    assert r.status_code == 409 and "founding" in r.json()["detail"]
    monkeypatch.setattr(stripe_service, "founders_spots_taken", lambda: 9)
    assert _checkout(client, token, "founders").status_code == 200
    assert seen == ["founders"]


def test_founders_checkout_fails_closed_when_count_unavailable(client, monkeypatch):
    from app.services import stripe_service
    _configure_all_plans(monkeypatch)
    monkeypatch.setattr(stripe_service, "_now", lambda: datetime(2026, 12, 11, tzinfo=timezone.utc))
    token, _ = _register_restaurant(client)
    seen = []
    _stub_customer_and_session(monkeypatch, seen)

    def _boom():
        raise RuntimeError("stripe down")
    monkeypatch.setattr(stripe_service, "founders_spots_taken", _boom)
    assert _checkout(client, token, "founders").status_code == 503
    assert seen == []


def _bind_customer(user_id, customer="cus_rest_123"):
    from app.models.user import User
    from app.core.database import SessionLocal
    db = SessionLocal()
    db.query(User).filter(User.id == user_id).update({"stripe_customer_id": customer})
    db.commit(); db.close()


def _sub_updated_event(sid="sub_rest_1"):
    return {"type": "customer.subscription.updated",
            "data": {"object": {"id": sid, "customer": "cus_rest_123", "status": "trialing"}}}


def test_webhook_grants_pro_for_annual_price(client, monkeypatch):
    from app.models.user import User
    from app.core.database import SessionLocal
    from app.services import stripe_service
    from .test_billing import subscription_snapshot
    _configure_all_plans(monkeypatch)
    _, user = _register_restaurant(client)
    _bind_customer(user["id"])
    monkeypatch.setattr(stripe_service, "retrieve_subscription", lambda _: subscription_snapshot(
        sid="sub_rest_1", customer="cus_rest_123", price="price_annual_dummy"))
    payload, sig = _sign(_sub_updated_event())
    r = client.post("/api/billing/webhook", data=payload,
                    headers={"stripe-signature": sig, "content-type": "application/json"})
    assert r.status_code == 200
    db = SessionLocal()
    assert db.get(User, user["id"]).plan == "pro"
    db.close()


def test_webhook_schedules_founders_end_once(client, monkeypatch):
    from app.models.user import User
    from app.core.database import SessionLocal
    from app.services import stripe_service
    from .test_billing import subscription_snapshot
    _configure_all_plans(monkeypatch)
    _, user = _register_restaurant(client)
    _bind_customer(user["id"])
    snap = subscription_snapshot(sid="sub_rest_1", customer="cus_rest_123",
                                 price="price_restaurant_dummy", status="trialing")
    snap["metadata"] = {"plan": "founders"}
    monkeypatch.setattr(stripe_service, "retrieve_subscription", lambda _: snap)
    calls = []
    monkeypatch.setattr(stripe_service, "mark_founders_subscription_ending",
                        lambda sid: calls.append(sid))

    payload, sig = _sign(_sub_updated_event())
    r = client.post("/api/billing/webhook", data=payload,
                    headers={"stripe-signature": sig, "content-type": "application/json"})
    assert r.status_code == 200
    assert calls == ["sub_rest_1"]
    db = SessionLocal()
    row = db.get(User, user["id"])
    assert row.plan == "pro" and row.subscription_cancel_at_period_end is True
    db.close()

    # Once marked, later events (e.g. the owner choosing to continue in the
    # billing portal) never re-cancel it.
    snap["metadata"]["founders_end_scheduled"] = "1"
    snap["cancel_at_period_end"] = False
    event = _sub_updated_event()
    event["created"] = int(time.time()) + 5
    payload, sig = _sign(event)
    assert client.post("/api/billing/webhook", data=payload,
                       headers={"stripe-signature": sig, "content-type": "application/json"}).status_code == 200
    assert calls == ["sub_rest_1"]


def test_webhook_retries_when_founders_end_cannot_be_scheduled(client, monkeypatch):
    from app.models.user import User
    from app.core.database import SessionLocal
    from app.services import stripe_service
    from .test_billing import subscription_snapshot
    _configure_all_plans(monkeypatch)
    _, user = _register_restaurant(client)
    _bind_customer(user["id"])
    snap = subscription_snapshot(sid="sub_rest_1", customer="cus_rest_123",
                                 price="price_restaurant_dummy", status="trialing")
    snap["metadata"] = {"plan": "founders"}
    monkeypatch.setattr(stripe_service, "retrieve_subscription", lambda _: snap)

    def _fail(sid):
        raise RuntimeError("stripe down")
    monkeypatch.setattr(stripe_service, "mark_founders_subscription_ending", _fail)
    payload, sig = _sign(_sub_updated_event())
    r = client.post("/api/billing/webhook", data=payload,
                    headers={"stripe-signature": sig, "content-type": "application/json"})
    assert r.status_code == 503
    db = SessionLocal()
    row = db.get(User, user["id"])
    assert row.plan == "free" and row.stripe_subscription_id is None
    db.close()
