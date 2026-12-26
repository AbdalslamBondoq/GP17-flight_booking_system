"""Component tests: seat and booking rules with a real database, without HTTP (FR-06, FR-07, FR-08)."""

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
