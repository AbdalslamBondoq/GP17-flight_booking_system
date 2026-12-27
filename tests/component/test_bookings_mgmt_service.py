"""Component tests: My Bookings, cancellation, and refund rules with a real database, without HTTP (FR-11 to FR-13)."""

from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.booking import service as bookings
from src.bookings_mgmt import service
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, FlightChanges, NewFlight
from src.payment import service as payments

NOW = datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc)
DEPARTURE = NOW + timedelta(days=20)
LIMIT = DEPARTURE - timedelta(days=14)


@pytest.fixture
def details(db):
    return {
        "flight_number": "FB101",
        "origin_id": flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        "destination_id": flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        "aircraft_id": flights.create_aircraft(db, AircraftInput(registration="S1", model="Small", capacity=8))["id"],
        "departure_time": DEPARTURE,
        "arrival_time": DEPARTURE + timedelta(hours=3),
        "price": "120.500",
    }


@pytest.fixture
def flight_id(db, details):
    return flights.create_flight(db, NewFlight(**details))["id"]


@pytest.fixture
def lina(db):
    return accounts.register_customer(db, "Lina", "lina@example.com", "test-password-1")["id"]


@pytest.fixture
def omar(db):
    return accounts.register_customer(db, "Omar", "omar@example.com", "test-password-1")["id"]


@pytest.fixture
def book(db, flight_id):
    def create(user_id, number=0, result=None):
        seat_id = bookings.seat_map(db, flight_id, NOW)[1][number]["id"]
        booking_id = bookings.create_booking(db, user_id, flight_id, seat_id, NOW)
        if result:
            payments.start_payment(db, user_id, booking_id, NOW)
            payments.finish_payment(db, booking_id, result, NOW)
        return booking_id

    return create


def state(db, booking_id):
    """The status of the booking, seat, and payment, and the recorded refund."""
    query = """SELECT bookings.status, seats.status, payments.status, bookings.refund_fils
               FROM bookings JOIN seats ON seats.id = bookings.seat_id
               LEFT JOIN payments ON payments.booking_id = bookings.id WHERE bookings.id = ?"""
    return tuple(db.execute(query, (booking_id,)).fetchone())


def listed(db, user_id, now=NOW):
    return [(booking["id"], booking["status"], refund) for booking, refund in service.list_bookings(db, user_id, now)]


def test_customer_sees_only_their_own_bookings_the_newest_first(db, lina, omar, book):
    first, second, other = book(lina, 0, "SUCCESSFUL"), book(lina, 1), book(omar, 2, "FAILED")
    assert listed(db, lina) == [(second, "PENDING", None), (first, "CONFIRMED", 60_250)]
    assert listed(db, omar) == [(other, "CANCELLED", None)]


def test_an_ended_hold_is_listed_as_expired(db, lina, book):
    booking_id = book(lina)
    assert listed(db, lina, NOW + bookings.HOLD_TIME) == [(booking_id, "EXPIRED", None)]


def test_booking_is_completed_when_the_flight_departs(db, lina, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    assert listed(db, lina, DEPARTURE - timedelta(minutes=1)) == [(booking_id, "CONFIRMED", 0)]
    assert listed(db, lina, DEPARTURE) == [(booking_id, "COMPLETED", None)]
    assert state(db, booking_id) == ("COMPLETED", "BOOKED", "SUCCESSFUL", None)
    assert payments.get_ticket(db, lina, booking_id)["seat_number"] == "1A"


def test_booking_is_not_completed_when_the_airline_cancelled_the_flight(db, details, flight_id, lina, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    flights.update_flight(db, flight_id, FlightChanges(**details, status="CANCELLED"))
    assert listed(db, lina, DEPARTURE) == [(booking_id, "CONFIRMED", None)]


@pytest.mark.parametrize(
    ("time", "refund", "payment"), [(LIMIT, 60_250, "REFUNDED"), (LIMIT + timedelta(seconds=1), 0, "SUCCESSFUL")]
)
def test_cancellation_releases_the_seat_and_records_the_refund(db, lina, book, time, refund, payment):
    booking_id = book(lina, 0, "SUCCESSFUL")
    assert service.cancel_booking(db, lina, booking_id, refund, time) == refund
    assert state(db, booking_id) == ("CANCELLED", "AVAILABLE", payment, refund)


def test_a_cancelled_booking_has_no_ticket_and_its_seat_can_be_booked_again(db, lina, omar, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    service.cancel_booking(db, lina, booking_id, 60_250, NOW)
    with pytest.raises(bookings.NotFound):
        payments.get_ticket(db, lina, booking_id)
    assert state(db, book(omar, 0, "SUCCESSFUL"))[:2] == ("CONFIRMED", "BOOKED")


def test_a_booking_cannot_be_cancelled_twice(db, lina, omar, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    service.cancel_booking(db, lina, booking_id, 60_250, NOW)
    second = book(omar, 0)
    with pytest.raises(bookings.BookingRefused, match="Only a confirmed booking"):
        service.cancel_booking(db, lina, booking_id, 60_250, NOW)
    # The seat of the next customer is not released.
    assert state(db, second)[:2] == ("PENDING", "HELD")


@pytest.mark.parametrize("result", [None, "FAILED"])
def test_only_a_confirmed_booking_can_be_cancelled(db, lina, book, result):
    booking_id = book(lina, 0, result)
    before = state(db, booking_id)
    with pytest.raises(bookings.BookingRefused, match="Only a confirmed booking"):
        service.cancel_booking(db, lina, booking_id, 0, NOW)
    assert state(db, booking_id) == before


def test_a_departed_flight_cannot_be_cancelled(db, lina, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    with pytest.raises(bookings.BookingRefused, match="has departed"):
        service.cancel_booking(db, lina, booking_id, 0, DEPARTURE)
    assert state(db, booking_id) == ("COMPLETED", "BOOKED", "SUCCESSFUL", None)


def test_a_changed_refund_must_be_confirmed_again(db, lina, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    # The page displayed 50%, but the 14-day limit passed before the customer confirmed.
    with pytest.raises(bookings.BookingRefused, match="refund for this booking has changed"):
        service.cancel_booking(db, lina, booking_id, 60_250, LIMIT + timedelta(minutes=1))
    assert state(db, booking_id) == ("CONFIRMED", "BOOKED", "SUCCESSFUL", None)


def test_customer_cannot_cancel_the_booking_of_another_customer(db, lina, omar, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    with pytest.raises(bookings.NotFound):
        service.cancel_booking(db, omar, booking_id, 60_250, NOW)
    assert state(db, booking_id)[0] == "CONFIRMED"


def test_the_same_policy_applies_when_the_airline_cancelled_the_flight(db, details, flight_id, lina, book):
    booking_id = book(lina, 0, "SUCCESSFUL")
    flights.update_flight(db, flight_id, FlightChanges(**details, status="CANCELLED"))
    assert service.cancel_booking(db, lina, booking_id, 60_250, NOW) == 60_250
