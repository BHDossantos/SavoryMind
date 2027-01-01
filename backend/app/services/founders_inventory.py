"""Persistence primitives for a capped founders offer.

Not wired into checkout. A dedicated migration and verified Stripe lifecycle
integration are required before enabling the offer. Execute mutations in a
transaction; commit the claim *before* calling Stripe with its token as
idempotency key, and reuse the stored claim on every retry.
"""

# Run in a reviewed migration, never as an application startup side effect.
SCHEMA_SQL = """
CREATE TABLE restaurant_founders_reservations (
    slot INTEGER PRIMARY KEY CHECK (slot BETWEEN 1 AND 10),
    owner_id VARCHAR(128) NOT NULL UNIQUE,
    token VARCHAR(64) NOT NULL UNIQUE,
    stripe_session_id VARCHAR(128) UNIQUE,
    paid_at TIMESTAMP
)
"""

# Each candidate insert is atomic. The unique keys also protect against two
# simultaneous requests from the same owner, even across separate workers.
CLAIM = """
INSERT INTO restaurant_founders_reservations (slot, owner_id, token)
VALUES (:slot, :owner_id, :token)
ON CONFLICT DO NOTHING
RETURNING slot, owner_id, token, stripe_session_id, paid_at
"""
LOOKUP = """
SELECT slot, owner_id, token, stripe_session_id, paid_at
FROM restaurant_founders_reservations WHERE owner_id = :owner_id
"""
BIND = """
UPDATE restaurant_founders_reservations SET stripe_session_id = :stripe_session_id
WHERE token = :token AND paid_at IS NULL
  AND (stripe_session_id IS NULL OR stripe_session_id = :stripe_session_id)
RETURNING slot
"""
PAID = """
UPDATE restaurant_founders_reservations
SET paid_at = COALESCE(paid_at, CURRENT_TIMESTAMP)
WHERE token = :token AND stripe_session_id = :stripe_session_id
RETURNING slot
"""
# Call only after Stripe confirms this exact session is terminally expired.
# A local clock timeout or an ambiguous provider response must never free it.
RELEASE_EXPIRED = """
DELETE FROM restaurant_founders_reservations
WHERE token = :token AND stripe_session_id = :stripe_session_id AND paid_at IS NULL
RETURNING slot
"""


def claim(execute, owner_id, token):
    """Accept a transaction-bound execute(sql, params) returning rows.

    The owner_id should come from the authenticated restaurant account; token
    is a high-entropy server-generated value. The database assigns the slot.
    Use Postgres READ COMMITTED or retry whole serialization failures.
    """
    params = {"owner_id": str(owner_id), "token": token}
    existing = execute(LOOKUP, params).fetchone()
    if existing:
        return existing
    for slot in range(1, 11):
        reserved = execute(CLAIM, {**params, "slot": slot}).fetchone()
        if reserved:
            return reserved
        existing = execute(LOOKUP, params).fetchone()
        if existing:
            return existing
    return None
