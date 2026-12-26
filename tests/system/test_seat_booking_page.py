"""System test: seat selection and booking in a real browser (FR-06, FR-07, FR-08).

It needs Playwright (pip install playwright) and Google Chrome, and is skipped without them.
"""

from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.booking import service as booking
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, NewFlight

playwright_api = pytest.importorskip("playwright.sync_api")

PASSWORD = "test-password-1"
DEPARTURE = datetime.now(timezone.utc).replace(hour=8, minute=30) + timedelta(days=30)


@pytest.fixture
def flight_id(db):
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    flight = NewFlight(
        flight_number="FB101",
        origin_id=flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        destination_id=flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        aircraft_id=flights.create_aircraft(db, AircraftInput(registration="FB-1", model="Small", capacity=12))["id"],
        departure_time=DEPARTURE,
        arrival_time=DEPARTURE + timedelta(hours=3),
        price="120.5",
    )
    return flights.create_flight(db, flight)["id"]


def test_customer_selects_a_seat_and_the_hold_ends(db, flight_id, page):
    expect = playwright_api.expect
    login = page.locator("#login")
    login.get_by_label("Email").fill("lina@example.com")
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()
    form = page.locator("#search-form")
    form.locator("[name=origin_id]").select_option(label="Amman (AMM)")
    form.locator("[name=destination_id]").select_option(label="Dubai (DXB)")
    form.get_by_label("Travel date").fill(str(DEPARTURE.date()))
    form.get_by_role("button", name="Search").click()
    page.get_by_role("button", name="View seats").click()
    expect(page.locator("#seats button")).to_have_count(12)

    # Another customer takes seat 1A after the map was opened.
    omar = accounts.register_customer(db, "Omar", "omar@example.com", PASSWORD)["id"]
    seat = booking.seat_map(db, flight_id)[1][0]["id"]
    booking.create_booking(db, omar, flight_id, seat)
    page.get_by_role("button", name="Seat 1A").click()
    page.get_by_role("button", name="Book seat").click()
    expect(page.locator("#seat-error")).to_have_text("This seat is no longer available. Select another seat.")
    expect(page.get_by_role("button", name="Seat 1A, held")).to_be_disabled()

    page.get_by_role("button", name="Seat 1B").click()
    page.get_by_role("button", name="Book seat").click()
    expect(page.locator("#held-title")).to_have_text("Seat 1B is held for you")
    expect(page.locator("#held-details")).to_contain_text("JOD 120.500")

    # Move the page and the database to the end of the hold.
    with db:
        db.execute("UPDATE bookings SET hold_expires_at = '2020-01-01T00:00:00Z'")
    page.evaluate("Date.now = () => new Date().getTime() + 11 * 60 * 1000")
    expect(page.locator("#held-title")).to_have_text("Your hold has ended")
    page.get_by_role("button", name="Choose another seat").click()
    expect(page.get_by_role("button", name="Seat 1B, available")).to_be_enabled()
