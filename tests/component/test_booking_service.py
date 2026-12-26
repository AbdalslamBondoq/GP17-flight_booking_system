"""Component tests: seat and booking rules with a real database, without HTTP (FR-06, FR-07, FR-08)."""

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.booking import service
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, FlightChanges, NewFlight

NOW = datetime(2027, 1, 15, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def details(db):
    origin = flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"]
    destination = flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"]
    aircraft = flights.create_aircraft(db, AircraftInput(registration="S1", model="Small", capacity=8))["id"]
    return {
        "flight_number": "FB101",
        "origin_id": origin,
        "destination_id": destination,
        "aircraft_id": aircraft,
        "departure_time": NOW + timedelta(days=1),
        "arrival_time": NOW + timedelta(days=1, hours=3),
        "price": "120.500",
    }


@pytest.fixture
def flight_id(db, details):
    return flights.create_flight(db, NewFlight(**details))["id"]


@pytest.fixture
def seats(db, flight_id):
    """The seat ids of the flight by seat number."""
    return {seat["seat_number"]: seat["id"] for seat in service.seat_map(db, flight_id, NOW)[1]}


@pytest.fixture
def customers(db):
    return [
        accounts.register_customer(db, name, f"{name}@example.com", "test-password-1")["id"] for name in ("lina", "omar")
    ]


def seat_status(db, flight_id, number, now=NOW):
    return {seat["seat_number"]: seat["status"] for seat in service.seat_map(db, flight_id, now)[1]}[number]


def test_seat_map_shows_every_seat_in_order(db, flight_id):
    flight, seats = service.seat_map(db, flight_id, NOW)
    assert (flight["flight_number"], flight["origin"], flight["destination"]) == ("FB101", "AMM", "DXB")
    assert [seat["seat_number"] for seat in seats] == ["1A", "1B", "1C", "1D", "1E", "1F", "2A", "2B"]
    assert {seat["status"] for seat in seats} == {"AVAILABLE"}


def test_booking_is_pending_and_holds_the_seat_for_ten_minutes(db, flight_id, seats, customers):
    booking_id = service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    booking, seconds_left = service.get_booking(db, customers[0], booking_id, NOW)
    assert (booking["status"], booking["seat_number"], booking["total_fils"]) == ("PENDING", "1A", 120_500)
    assert (booking["hold_expires_at"], seconds_left) == ("2027-01-15T10:10:00Z", 600)
    assert seat_status(db, flight_id, "1A") == "HELD"
    assert seat_status(db, flight_id, "1B") == "AVAILABLE"


def test_booking_keeps_its_price_when_the_flight_price_changes(db, details, flight_id, seats, customers):
    booking_id = service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    flights.update_flight(db, flight_id, FlightChanges(**details | {"price": "200"}, status="SCHEDULED"))
    assert service.get_booking(db, customers[0], booking_id, NOW)[0]["total_fils"] == 120_500


@pytest.mark.parametrize("status", ["HELD", "BOOKED"])
def test_a_held_or_booked_seat_is_refused(db, flight_id, seats, customers, status):
    with db:
        db.execute("UPDATE seats SET status = ? WHERE id = ?", (status, seats["1A"]))
    with pytest.raises(service.BookingRefused, match="no longer available"):
        service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    assert db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0


def test_a_seat_of_another_flight_is_refused(db, details, flight_id, seats, customers):
    other = flights.create_flight(db, NewFlight(**details | {"flight_number": "FB102"}))["id"]
    with pytest.raises(service.BookingRefused, match="does not exist on this flight"):
        service.create_booking(db, customers[0], other, seats["1A"], NOW)


def test_cancelled_and_departed_flights_cannot_be_booked(db, details, flight_id, seats, customers):
    departure = details["departure_time"]
    with pytest.raises(service.BookingRefused, match="can no longer be booked"):
        service.create_booking(db, customers[0], flight_id, seats["1A"], departure)
    flights.update_flight(db, flight_id, FlightChanges(**details, status="DELAYED"))
    service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    flights.update_flight(db, flight_id, FlightChanges(**details, status="CANCELLED"))
    with pytest.raises(service.BookingRefused, match="can no longer be booked"):
        service.create_booking(db, customers[0], flight_id, seats["1B"], NOW)
    with pytest.raises(service.BookingRefused, match="can no longer be booked"):
        service.seat_map(db, flight_id, NOW)


def test_a_customer_can_hold_four_seats_on_a_flight(db, flight_id, seats, customers):
    for number in ("1A", "1B", "1C", "1D"):
        service.create_booking(db, customers[0], flight_id, seats[number], NOW)
    with pytest.raises(service.BookingRefused, match="up to 4 seats"):
        service.create_booking(db, customers[0], flight_id, seats["1E"], NOW)
    # The limit is for each customer, and ended holds are not counted.
    service.create_booking(db, customers[1], flight_id, seats["1E"], NOW)
    service.create_booking(db, customers[0], flight_id, seats["1F"], NOW + service.HOLD_TIME)


def test_hold_ends_after_exactly_ten_minutes(db, flight_id, seats, customers):
    booking_id = service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    end = NOW + timedelta(minutes=10)
    service.expire_holds(db, end - timedelta(seconds=1))
    assert service.get_booking(db, customers[0], booking_id, end - timedelta(seconds=1))[0]["status"] == "PENDING"
    service.expire_holds(db, end)
    booking, seconds_left = service.get_booking(db, customers[0], booking_id, end)
    assert (booking["status"], seconds_left) == ("EXPIRED", 0)
    assert seat_status(db, flight_id, "1A", end) == "AVAILABLE"


def test_a_released_seat_can_be_booked_again(db, flight_id, seats, customers):
    first = service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    end = NOW + service.HOLD_TIME
    second = service.create_booking(db, customers[1], flight_id, seats["1A"], end)
    assert service.get_booking(db, customers[0], first, end)[0]["status"] == "EXPIRED"
    assert service.get_booking(db, customers[1], second, end)[0]["status"] == "PENDING"
    assert seat_status(db, flight_id, "1A", end) == "HELD"


def test_expiry_does_not_change_a_confirmed_booking(db, flight_id, seats, customers):
    booking_id = service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    with db:
        db.execute("UPDATE bookings SET status = 'CONFIRMED'")
        db.execute("UPDATE seats SET status = 'BOOKED' WHERE id = ?", (seats["1A"],))
    later = NOW + timedelta(hours=1)
    assert service.get_booking(db, customers[0], booking_id, later)[0]["status"] == "CONFIRMED"
    assert seat_status(db, flight_id, "1A", later) == "BOOKED"


def test_database_allows_only_one_active_booking_for_a_seat(db, flight_id, seats, customers):
    service.create_booking(db, customers[0], flight_id, seats["1A"], NOW)
    with db:
        # Even if the seat status were wrong, the unique index stops the second booking.
        db.execute("UPDATE seats SET status = 'AVAILABLE'")
    with pytest.raises(sqlite3.IntegrityError):
        service.create_booking(db, customers[1], flight_id, seats["1A"], NOW)
