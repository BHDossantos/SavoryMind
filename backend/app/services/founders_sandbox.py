"""Sandbox-only Stripe adapter for isolated founders lifecycle tests.

No API route imports this module. Callers must commit their atomic inventory
claim before creating/retrying the Stripe session; run reconciliation mutations
in a new transaction. A completed signed webhook can schedule reconciliation,
but state transitions use a fresh Stripe retrieve rather than webhook order.
"""
import time

from . import founders_inventory as inv


class SandboxSessionMismatch(ValueError):
    pass


class FoundersSandbox:
    def __init__(self, stripe, test_secret_key):
        if not test_secret_key.startswith("sk_test_"):
            raise SandboxSessionMismatch("Only a Stripe test secret is allowed")
        self._stripe = stripe
        self._key = test_secret_key

    def _check(self, session, token, session_id=None):
        found = session.get("id") or ""
        metadata = session.get("metadata") or {}
        if (session.get("livemode") is not False
                or not isinstance(found, str) or not found.startswith("cs_test_")
                or (session_id is not None and session_id != found)
                or metadata.get("founders_reservation") != token
                or session.get("mode") != "subscription"):
            raise SandboxSessionMismatch("Unexpected Stripe session")
        return found

    def recover_or_create(self, token, params, session_id=None):
        if session_id is not None:
            if not session_id.startswith("cs_test_"):
                raise SandboxSessionMismatch("Only test-mode sessions are allowed")
            session = self._stripe.checkout.Session.retrieve(session_id, api_key=self._key)
        else:
            forbidden = {"api_key", "idempotency_key", "stripe_account"}
            if forbidden.intersection(params):
                raise SandboxSessionMismatch("Per-request Stripe credentials are not allowed")
            now = int(time.time())
            expires_at = params.get("expires_at")
            if type(expires_at) is not int or not now < expires_at <= now + 3600:
                raise SandboxSessionMismatch("Use an immutable expiration within one hour")
            # The checkout caller must reuse the exact immutable parameters on
            # retries. If the outcome is ambiguous, keep the reservation held.
            p = {**params, "mode": "subscription", "metadata": {
                **(params.get("metadata") or {}), "founders_reservation": token}}
            session = self._stripe.checkout.Session.create(
                **p, api_key=self._key, idempotency_key="founders:" + token)
        self._check(session, token, session_id)
        return session

    def reconcile(self, execute, token, session_id):
        """Process authoritative sandbox state; unknown/unpaid keeps the slot."""
        session = self.recover_or_create(token, {}, session_id)
        kw = {"token": token, "stripe_session_id": session_id}
        status, payment = session.get("status"), session.get("payment_status")
        if status == "complete" and payment == "paid":
            return "paid" if execute(inv.PAID, kw).fetchone() else "ignored"
        if status == "expired" and payment == "unpaid":
            return "released" if execute(inv.RELEASE_EXPIRED, kw).fetchone() else "ignored"
        return "held"
