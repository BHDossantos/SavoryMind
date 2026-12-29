"""Booking-time daylight-saving regressions; SQLite and mocked notifications only."""
from datetime import date, datetime, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from .conftest import register_user, auth_headers
from .test_public_booking import _onboard_restaurant


ROME = ZoneInfo("Europe/Rome")


def _venue(client, db_session):
    from app.models.user import User

    venue_id, slug, _ = _onboard_restaurant(client, db_session, phone="+393334445566")
    venue = db_session.query(User).filter(User.id == venue_id).one()
    venue.timezone = "Europe/Rome"
    # Explicit custom service times on both DST transition days.
    venue.available_time_slots = "01:30,02:30,03:30,19:00"
    db_session.commit()
    return venue_id, slug


def _row_counts(db_session, venue_id):
    from app.models.restaurant_ext import Booking
    from app.models.diner import DinerBooking
    from app.models.notification import Notification

    return (
        db_session.query(Booking).filter(Booking.user_id == venue_id).count(),
        db_session.query(DinerBooking).filter(DinerBooking.restaurant_user_id == venue_id).count(),
        db_session.query(Notification).filter(Notification.user_id == venue_id).count(),
    )


@pytest.mark.parametrize("month,day", [(3, 28), (10, 31)])
@pytest.mark.parametrize("authenticated", [False, True])
@pytest.mark.parametrize("slot,expected", [("02:30", 400), ("03:30", 201), ("19:00", 201)])
def test_booking_dst_transitions(client, db_session, month, day, authenticated, slot, expected):
    from app.services import discover_service

    venue_id, slug = _venue(client, db_session)
    fixed_now = datetime(2027, month, day - 1, 18, 0, tzinfo=ROME)
    payload = {"booking_date": str(date(2027, month, day)), "booking_time": slot, "party_size": 2}
    if authenticated:
        token, _ = register_user(client, email="diner@example.com", account_type="consumer")
        url = "/api/discover/book"
        payload["restaurant_id"] = venue_id
        headers = auth_headers(token)
    else:
        url = f"/api/public/restaurants/{slug}/book"
        payload.update(customer_name="Synthetic Guest", customer_phone="+393330000001")
        headers = {}

    before = _row_counts(db_session, venue_id)
    with patch.object(discover_service, "_venue_now", return_value=fixed_now), \
         patch("app.services.resend_client.send_email") as email, \
         patch("app.services.twilio_client.send_sms") as sms, \
         patch("app.services.push_service.send_to_user") as push:
        response = client.post(url, json=payload, headers=headers)

    assert response.status_code == expected, response.text
    after = _row_counts(db_session, venue_id)
    if expected == 400:
        assert "not unique or does not exist" in response.json()["detail"]
        assert after == before
        email.assert_not_called()
        sms.assert_not_called()
        push.assert_not_called()
    else:
        assert response.json()["status"] == "confirmed"
        assert after == (before[0] + 1, before[1] + int(authenticated), before[2] + 1)


@pytest.mark.parametrize("month,day", [(3, 28), (10, 31)])
def test_public_availability_hides_only_ambiguous_or_nonexistent_slot(client, db_session, month, day):
    from app.services import discover_service

    venue_id, slug = _venue(client, db_session)
    fixed_now = datetime(2027, month, day - 1, 18, 0, tzinfo=ROME)
    with patch.object(discover_service, "_venue_now", return_value=fixed_now):
        result = client.get(f"/api/public/restaurants/{slug}")
        assert result.status_code == 200, result.text
        upcoming = result.json()["upcoming"]
        transition_day = upcoming[1]
        assert transition_day["date"] == str(date(2027, month, day))
        assert {s["time"] for s in transition_day["slots"]} == {"01:30", "03:30", "19:00"}
        assert "02:30" in {s["time"] for s in upcoming[2]["slots"]}
        availability = discover_service.get_availability(db_session, venue_id, date(2027, month, day))
        assert "02:30" not in {s["time"] for s in availability["slots"]}


def test_actual_utc_order_and_legacy_utc():
    from app.services import discover_service

    day = date(2027, 10, 31)
    after_second_fold = datetime(2027, 10, 31, 2, 50, tzinfo=ROME, fold=1)
    assert discover_service._slot_bookable(day, "03:00", after_second_fold)
    assert not discover_service._slot_bookable(day, "02:30", after_second_fold)
    assert discover_service._slot_bookable(day, "19:00", datetime(2027, 10, 31, 18, tzinfo=timezone.utc))
    assert not discover_service._slot_bookable(day, "17:00", datetime(2027, 10, 31, 18, tzinfo=timezone.utc))
