"""System test: payment and e-ticket in a real browser (FR-09, FR-10).

It needs Playwright (pip install playwright) and Google Chrome, and is skipped without them.
"""

import re
from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, NewFlight

playwright_api = pytest.importorskip("playwright.sync_api")

PASSWORD = "test-password-1"
DEPARTURE = datetime.now(timezone.utc).replace(hour=8, minute=30) + timedelta(days=30)


@pytest.fixture
def seats_page(db, page):
    """The seat map of a flight, opened by a logged-in customer."""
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
    flights.create_flight(db, flight)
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
    return page


def book(page, seat):
    page.get_by_role("button", name=f"Seat {seat}").click()
    page.get_by_role("button", name="Book seat").click()


def test_customer_pays_and_receives_the_ticket(seats_page):
    page, expect = seats_page, playwright_api.expect
    # A failed payment releases the seat, and the customer can book it again.
    book(page, "1A")
    page.get_by_label("Failed payment").check()
    page.get_by_role("button", name="Pay JOD 120.500").click()
    expect(page.locator("#held-title")).to_have_text("The payment failed")
    expect(page.locator("#payment-form")).to_be_hidden()
    page.get_by_role("button", name="Choose another seat").click()

    book(page, "1A")
    expect(page.get_by_label("Successful payment")).to_be_checked()
    page.get_by_role("button", name="Pay JOD 120.500").click()
    expect(page.locator("#booking-title")).to_have_text("Your booking is confirmed")
    expect(page.locator("#ticket-number")).to_have_text(re.compile(r"^TK-[A-Z0-9]{10}$"))
    for text in ("Lina", "FB101", "AMM to DXB", "1A", "JOD 120.500"):
        expect(page.locator("#ticket-details")).to_contain_text(text)


def test_page_shows_the_ticket_when_the_answer_was_lost(seats_page):
    page, expect = seats_page, playwright_api.expect

    def lose_answer(route):
        route.fetch()
        route.abort()

    book(page, "1A")
    page.route("**/api/payments", lose_answer)
    page.get_by_role("button", name="Pay JOD 120.500").click()
    expect(page.locator("#ticket-number")).to_be_visible()


def test_page_shows_that_the_hold_ended_before_the_payment(db, seats_page):
    page, expect = seats_page, playwright_api.expect
    book(page, "1A")
    expect(page.locator("#held-title")).to_have_text("Seat 1A is held for you")
    with db:
        db.execute("UPDATE bookings SET hold_expires_at = '2020-01-01T00:00:00Z'")
    page.get_by_role("button", name="Pay JOD 120.500").click()
    expect(page.locator("#held-title")).to_have_text("Your hold has ended")
    expect(page.locator("#payment-form")).to_be_hidden()
