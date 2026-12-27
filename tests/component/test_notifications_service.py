"""Component tests: the simulated booking confirmation with a real database, without HTTP (FR-14)."""

from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.booking import service as bookings
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, NewFlight
from src.notifications import service
from src.payment import service as payments

DEPARTURE = datetime.now(timezone.utc).replace(hour=8, minute=30, second=0, microsecond=0) + timedelta(days=30)


@pytest.fixture
def lina(db):
    return accounts.register_customer(db, "Lina", "lina@example.com", "test-password-1")["id"]


@pytest.fixture
def booking_id(db, lina):
    flight = NewFlight(
        flight_number="FB101",
        origin_id=flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        destination_id=flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        aircraft_id=flights.create_aircraft(db, AircraftInput(registration="S1", model="Small", capacity=8))["id"],
        departure_time=DEPARTURE,
        arrival_time=DEPARTURE + timedelta(hours=3),
        price="120.500",
    )
    flight_id = flights.create_flight(db, flight)["id"]
    return bookings.create_booking(db, lina, flight_id, bookings.seat_map(db, flight_id)[1][0]["id"])


def test_a_confirmed_booking_has_one_notification_with_its_details(db, lina, booking_id):
    payments.pay(db, lina, booking_id, "SUCCESSFUL")
    ticket = payments.get_ticket(db, lina, booking_id)["ticket_number"]
    (notification,) = service.list_notifications(db, lina)
    assert notification["booking_id"] == booking_id
    assert notification["message"] == (
        "Your booking on flight FB101 from AMM to DXB is confirmed. "
        f"Departure: {DEPARTURE:%Y-%m-%d} 08:30 UTC. Seat: 1A. Ticket: {ticket}."
    )


def test_a_failed_payment_has_no_notification(db, lina, booking_id):
    payments.pay(db, lina, booking_id, "FAILED")
    assert service.list_notifications(db, lina) == []


def test_an_expired_booking_has_no_notification(db, lina, booking_id):
    bookings.expire_holds(db, datetime.now(timezone.utc) + bookings.HOLD_TIME)
    service.record_confirmation(db, booking_id)
    assert service.list_notifications(db, lina) == []


def test_customer_sees_only_their_own_notifications(db, lina, booking_id):
    omar = accounts.register_customer(db, "Omar", "omar@example.com", "test-password-1")["id"]
    payments.pay(db, lina, booking_id, "SUCCESSFUL")
    assert service.list_notifications(db, omar) == []


def test_an_error_does_not_change_the_confirmed_booking(db, lina, booking_id, caplog):
    db.execute("DROP TABLE notifications")
    assert payments.pay(db, lina, booking_id, "SUCCESSFUL") == "SUCCESSFUL"
    assert bookings.get_booking(db, lina, booking_id)[0]["status"] == "CONFIRMED"
    assert "could not be recorded" in caplog.text


def test_a_second_notification_for_the_same_booking_is_not_saved(db, lina, booking_id):
    payments.pay(db, lina, booking_id, "SUCCESSFUL")
    service.record_confirmation(db, booking_id)
    assert len(service.list_notifications(db, lina)) == 1
