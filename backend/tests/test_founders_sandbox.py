import sqlite3
import time
from types import SimpleNamespace

import pytest

from app.services import founders_inventory as inv
from app.services.founders_sandbox import FoundersSandbox, SandboxSessionMismatch


def test_mock_stripe_retry_and_lifecycle():
    conn = sqlite3.connect(":memory:")
    with conn:
        conn.execute(inv.SCHEMA_SQL)
        inv.claim(conn.execute, "alice", "reservation")
    session = {"id": "cs_test_a", "mode": "subscription", "livemode": False,
               "metadata": {"founders_reservation": "reservation"},
               "status": "open", "payment_status": "unpaid"}
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise TimeoutError("provider response lost")
        return session.copy()

    def retrieve(session_id, **kwargs):
        assert session_id == "cs_test_a"
        assert kwargs == {"api_key": "sk_test_fixture"}
        return session.copy()

    sdk = SimpleNamespace(checkout=SimpleNamespace(Session=SimpleNamespace(
        create=create, retrieve=retrieve)))
    with pytest.raises(SandboxSessionMismatch):
        FoundersSandbox(sdk, "sk_live_forbidden")
    adapter = FoundersSandbox(sdk, "sk_test_fixture")
    params = {"expires_at": int(time.time()) + 3600}
    with pytest.raises(TimeoutError):
        adapter.recover_or_create("reservation", params)
    assert adapter.recover_or_create("reservation", params)["id"] == "cs_test_a"
    assert calls[0] == calls[1]
    assert calls[0]["idempotency_key"] == "founders:reservation"

    with conn:
        bind = {"token": "reservation", "stripe_session_id": "cs_test_a"}
        assert conn.execute(inv.BIND, bind).fetchone() == (1,)
        session["status"] = "complete"
        assert adapter.reconcile(conn.execute, "reservation", "cs_test_a") == "held"
        session["payment_status"] = "paid"
        assert adapter.reconcile(conn.execute, "reservation", "cs_test_a") == "paid"
        assert adapter.reconcile(conn.execute, "reservation", "cs_test_a") == "paid"
        session.update(status="expired", payment_status="unpaid")
        assert adapter.reconcile(conn.execute, "reservation", "cs_test_a") == "ignored"
        session["livemode"] = True
        with pytest.raises(SandboxSessionMismatch):
            adapter.reconcile(conn.execute, "reservation", "cs_test_a")
        assert calls[0] == calls[1] and len(calls) == 2
