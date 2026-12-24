"""Booking readiness regressions: reject stale/invalid bookings before side effects."""
from datetime import date, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from .conftest import register_user, auth_headers
from .test_public_booking import _onboard_restaurant


@pytest.mark.parametrize("delta,slot,expected", [
    (-1, "19:00", 400),
    (61, "19:00", 400),
    (1, "25:99", 400),
    (1, "7:00", 400),
    (0, "12:00", 400),
    (1, "19:00", 201),
])
@pytest.mark.parametrize("authenticated", [False, True])
def test_booking_request_validation(client, db_session, delta, slot, expected, authenticated):
    from app.models.restaurant_ext import Booking
    from app.services import discover_service
    venue_id, slug, _ = _onboard_restaurant(client, db_session, phone="+393334445566")
    fixed_now = datetime(2027, 1, 5, 17, 0, tzinfo=ZoneInfo("Europe/Rome"))
    booking_date = str(fixed_now.date() + timedelta(days=delta))
    payload = {"booking_date": booking_date, "booking_time": slot, "party_size": 2}
    if authenticated:
        token, _ = register_user(client, email="diner@example.com", account_type="consumer")
        url = "/api/discover/book"
        payload["restaurant_id"] = venue_id
        headers = auth_headers(token)
    else:
        url = f"/api/public/restaurants/{slug}/book"
        payload.update(customer_name="Synthetic Guest", customer_phone="+393330000001")
        headers = {}
    # Restaurant onboarding seeds demo bookings; verify no new booking IDs.
    before = {row.id for row in db_session.query(Booking).filter(Booking.user_id == venue_id).all()}
    with patch.object(discover_service, "_venue_now", return_value=fixed_now), \
         patch("app.services.resend_client.send_email") as email, \
         patch("app.services.twilio_client.send_sms") as sms:
        response = client.post(url, json=payload, headers=headers)
    assert response.status_code == expected, response.text
    if expected == 400:
        email.assert_not_called()
        sms.assert_not_called()
        assert {row.id for row in db_session.query(Booking).filter(Booking.user_id == venue_id).all()} == before
    else:
        assert response.json()["status"] == "confirmed"
        after = {row.id for row in db_session.query(Booking).filter(Booking.user_id == venue_id).all()}
        assert len(after - before) == 1 and before <= after


@pytest.mark.parametrize("party", [0, -5, 21])
def test_authenticated_party_size_bounded(client, db_session, party):
    from app.models.restaurant_ext import Booking
    venue_id, _, _ = _onboard_restaurant(client, db_session)
    token, _ = register_user(client, email="diner@example.com", account_type="consumer")
    before = {row.id for row in db_session.query(Booking).filter(Booking.user_id == venue_id).all()}
    response = client.post("/api/discover/book", headers=auth_headers(token), json={
        "restaurant_id": venue_id, "booking_date": str(date.today() + timedelta(days=1)),
        "booking_time": "19:00", "party_size": party,
    })
    assert response.status_code == 422
    assert {row.id for row in db_session.query(Booking).filter(Booking.user_id == venue_id).all()} == before


def test_authenticated_booking_cannot_target_a_diner(client, db_session):
    from app.models.restaurant_ext import Booking
    _, target = register_user(client, email="target@example.com", account_type="consumer")
    token, _ = register_user(client, email="diner@example.com", account_type="consumer")
    response = client.post("/api/discover/book", headers=auth_headers(token), json={
        "restaurant_id": target["id"], "booking_date": str(date.today() + timedelta(days=1)),
        "booking_time": "19:00", "party_size": 2,
    })
    assert response.status_code == 404
    assert db_session.query(Booking).filter(Booking.user_id == target["id"]).count() == 0


def test_availability_hides_expired_slots(client, db_session):
    from app.services import discover_service
    venue_id, slug, _ = _onboard_restaurant(client, db_session)
    fixed_now = datetime(2027, 1, 5, 17, 0, tzinfo=ZoneInfo("Europe/Rome"))
    with patch.object(discover_service, "_venue_now", return_value=fixed_now):
        result = client.get(f"/api/public/restaurants/{slug}").json()
        assert result["upcoming"][0]["date"] == "2027-01-05"
        slots = [slot["time"] for slot in result["upcoming"][0]["slots"]]
        assert "12:00" not in slots and "19:00" in slots
        assert discover_service.get_availability(db_session, venue_id, date(2027, 1, 4))["slots"] == []
        assert discover_service.get_availability(db_session, venue_id, date(2027, 3, 8))["slots"] == []
