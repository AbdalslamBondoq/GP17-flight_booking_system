"""Component tests: payment, confirmation, and e-ticket rules with a real database, without HTTP (FR-09, FR-10)."""

import re
from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.booking import service as bookings
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, FlightChanges, NewFlight
from src.payment import service

NOW = datetime(2027, 1, 15, 10, 0, tzinfo=timezone.utc)
HOLD_END = NOW + bookings.HOLD_TIME
LAST_SECOND = HOLD_END - timedelta(seconds=1)


@pytest.fixture
def details(db):
    return {
        "flight_number": "FB101",
        "origin_id": flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        "destination_id": flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        "aircraft_id": flights.create_aircraft(db, AircraftInput(registration="S1", model="Small", capacity=8))["id"],
        "departure_time": NOW + timedelta(days=1),
        "arrival_time": NOW + timedelta(days=1, hours=3),
        "price": "120.500",
    }


@pytest.fixture
def flight_id(db, details):
    return flights.create_flight(db, NewFlight(**details))["id"]


@pytest.fixture
def seat_id(db, flight_id):
    return bookings.seat_map(db, flight_id, NOW)[1][0]["id"]


@pytest.fixture
def lina(db):
    return accounts.register_customer(db, "Lina", "lina@example.com", "test-password-1")["id"]


@pytest.fixture
def omar(db):
    return accounts.register_customer(db, "Omar", "omar@example.com", "test-password-1")["id"]


@pytest.fixture
def booking_id(db, lina, flight_id, seat_id):
    return bookings.create_booking(db, lina, flight_id, seat_id, NOW)


def state(db, booking_id):
    """The status of the payment, booking, and seat, and the number of tickets."""
    query = """SELECT payments.status, bookings.status, seats.status,
                      (SELECT COUNT(*) FROM tickets WHERE booking_id = bookings.id)
               FROM bookings JOIN seats ON seats.id = bookings.seat_id
               LEFT JOIN payments ON payments.booking_id = bookings.id WHERE bookings.id = ?"""
    return tuple(db.execute(query, (booking_id,)).fetchone())


def test_payment_is_pending_until_its_result_is_saved(db, lina, booking_id):
    service.start_payment(db, lina, booking_id, NOW)
    assert state(db, booking_id) == ("PENDING", "PENDING", "HELD", 0)
    assert db.execute("SELECT amount_fils FROM payments").fetchone()[0] == 120_500


@pytest.mark.parametrize(
    ("result", "time", "expected"),
    [
        ("SUCCESSFUL", LAST_SECOND, ("SUCCESSFUL", "CONFIRMED", "BOOKED", 1)),
        ("FAILED", LAST_SECOND, ("FAILED", "CANCELLED", "AVAILABLE", 0)),
        ("SUCCESSFUL", HOLD_END, ("REFUNDED", "EXPIRED", "AVAILABLE", 0)),
        ("FAILED", HOLD_END, ("FAILED", "EXPIRED", "AVAILABLE", 0)),
    ],
)
def test_outcome_depends_on_the_result_and_the_hold(db, lina, booking_id, result, time, expected):
    service.start_payment(db, lina, booking_id, NOW)
    assert service.finish_payment(db, booking_id, result, time) == expected[0]
    assert state(db, booking_id) == expected


def test_a_late_payment_does_not_change_the_seat_of_the_next_customer(db, lina, omar, flight_id, seat_id, booking_id):
    service.start_payment(db, lina, booking_id, NOW)
    # The hold ends during the payment, and Omar holds the same seat.
    second = bookings.create_booking(db, omar, flight_id, seat_id, HOLD_END)
    assert service.finish_payment(db, booking_id, "SUCCESSFUL", HOLD_END) == "REFUNDED"
    assert state(db, booking_id) == ("REFUNDED", "EXPIRED", "HELD", 0)
    assert state(db, second) == (None, "PENDING", "HELD", 0)


def test_nothing_is_confirmed_when_the_ticket_cannot_be_saved(db, lina, booking_id, monkeypatch):
    service.start_payment(db, lina, booking_id, NOW)
    monkeypatch.setattr(service, "new_ticket_number", lambda: None)
    with pytest.raises(Exception, match="NOT NULL"):
        service.finish_payment(db, booking_id, "SUCCESSFUL", NOW)
    assert state(db, booking_id) == ("PENDING", "PENDING", "HELD", 0)


def test_a_booking_cannot_be_paid_after_its_hold_ends(db, lina, booking_id):
    with pytest.raises(bookings.BookingRefused, match="The hold on this seat has ended"):
        service.start_payment(db, lina, booking_id, HOLD_END)
    assert state(db, booking_id) == (None, "EXPIRED", "AVAILABLE", 0)


def test_a_cancelled_flight_cannot_be_paid(db, details, lina, flight_id, booking_id):
    flights.update_flight(db, flight_id, FlightChanges(**details, status="CANCELLED"))
    with pytest.raises(bookings.BookingRefused, match="can no longer be booked"):
        service.start_payment(db, lina, booking_id, NOW)
    assert state(db, booking_id) == (None, "PENDING", "HELD", 0)


def test_a_departed_flight_cannot_be_paid(db, details, lina, flight_id, seat_id):
    departure = details["departure_time"]
    booking_id = bookings.create_booking(db, lina, flight_id, seat_id, departure - timedelta(minutes=1))
    with pytest.raises(bookings.BookingRefused, match="can no longer be booked"):
        service.start_payment(db, lina, booking_id, departure)


@pytest.mark.parametrize("result", ["SUCCESSFUL", "FAILED"])
def test_a_booking_has_only_one_payment(db, lina, booking_id, result):
    service.start_payment(db, lina, booking_id, NOW)
    for _ in ("while the first payment is processed", "after it ended"):
        with pytest.raises(bookings.BookingRefused, match="already has a payment"):
            service.start_payment(db, lina, booking_id, NOW)
        service.finish_payment(db, booking_id, result, NOW)


def test_customer_can_book_the_seat_again_after_a_failed_payment(db, lina, flight_id, seat_id, booking_id):
    service.start_payment(db, lina, booking_id, NOW)
    service.finish_payment(db, booking_id, "FAILED", NOW)
    second = bookings.create_booking(db, lina, flight_id, seat_id, NOW)
    service.start_payment(db, lina, second, NOW)
    service.finish_payment(db, second, "SUCCESSFUL", NOW)
    assert state(db, second) == ("SUCCESSFUL", "CONFIRMED", "BOOKED", 1)


def test_ticket_shows_the_passenger_the_flight_and_the_amount(db, lina, omar, booking_id):
    service.start_payment(db, lina, booking_id, NOW)
    with pytest.raises(bookings.NotFound):
        service.get_ticket(db, lina, booking_id)
    service.finish_payment(db, booking_id, "SUCCESSFUL", NOW)
    ticket = dict(service.get_ticket(db, lina, booking_id))
    assert re.fullmatch(r"TK-[A-Z0-9]{10}", ticket.pop("ticket_number"))
    assert ticket == {
        "passenger_name": "Lina",
        "flight_number": "FB101",
        "origin": "AMM",
        "destination": "DXB",
        "departure_time": "2027-01-16T10:00Z",
        "arrival_time": "2027-01-16T13:00Z",
        "seat_number": "1A",
        "amount_fils": 120_500,
        "issued_at": "2027-01-15T10:00:00Z",
    }
    with pytest.raises(bookings.NotFound):
        service.get_ticket(db, omar, booking_id)
