"""Independent inventory tests: no Stripe credentials or application startup."""
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from app.services import founders_inventory as inv


def _db():
    uri = f"file:{uuid4().hex}?mode=memory&cache=shared"
    connection = sqlite3.connect(uri, uri=True)
    connection.execute(inv.SCHEMA_SQL)
    return uri, connection


def test_parallel_founders_requests_claim_only_ten_slots():
    uri, keeper = _db()
    n = 24
    barrier = Barrier(n)

    def reserve(owner):
        with sqlite3.connect(uri, uri=True) as conn:
            barrier.wait(timeout=5)
            for _ in range(200):
                try:
                    with conn:
                        return inv.claim(conn.execute, owner, f"token-{owner}")
                except sqlite3.OperationalError as err:
                    # SQLite shared-memory allows one writer; PostgreSQL
                    # serializes collisions on the unique constraints.
                    if "locked" not in str(err):
                        raise
                    time.sleep(0.003)
            raise AssertionError("contention did not clear")

    try:
        with ThreadPoolExecutor(max_workers=n) as pool:
            granted = [r for r in pool.map(reserve, range(n)) if r]
        assert len(granted) == 10
        assert sorted(row[0] for row in granted) == list(range(1, 11))
        assert keeper.execute("SELECT count(*) FROM restaurant_founders_reservations").fetchone() == (10,)
    finally:
        keeper.close()


def test_retry_keeps_original_token_and_only_matching_unpaid_session_can_release():
    _, conn = _db()
    try:
        with conn:
            assert inv.claim(conn.execute, "alice", "old")[2] == "old"
            assert inv.claim(conn.execute, "alice", "retry")[2] == "old"
            original = {"token": "old", "stripe_session_id": "cs_test_1"}
            wrong = {**original, "stripe_session_id": "cs_test_other"}
            assert conn.execute(inv.BIND, original).fetchone() == (1,)
            assert conn.execute(inv.RELEASE_EXPIRED, wrong).fetchone() is None
            assert conn.execute(inv.RELEASE_EXPIRED, original).fetchone() == (1,)
            assert inv.claim(conn.execute, "alice", "new")[2] == "new"
            new = {"token": "new", "stripe_session_id": "cs_test_2"}
            assert conn.execute(inv.BIND, new).fetchone() == (1,)
            assert conn.execute(inv.PAID, new).fetchone() == (1,)
            assert conn.execute(inv.PAID, new).fetchone() == (1,)
            assert conn.execute(inv.RELEASE_EXPIRED, new).fetchone() is None
            assert conn.execute(inv.RELEASE_EXPIRED, original).fetchone() is None
    finally:
        conn.close()
