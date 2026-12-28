"""System test: a complete booking with the keyboard only (FR-07, FR-09, FR-10).

It needs Playwright (pip install playwright) and Google Chrome, and is skipped without them.
"""

from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, NewFlight

playwright_api = pytest.importorskip("playwright.sync_api")

PASSWORD = "test-password-1"
DEPARTURE = datetime.now(timezone.utc).replace(hour=8, minute=30) + timedelta(days=30)


def press_tab_until(page, name):
    """Moves forward with the Tab key, as a user without a mouse does."""
    for _ in range(15):
        page.keyboard.press("Tab")
        focused = page.evaluate("document.activeElement.ariaLabel || document.activeElement.innerText || ''")
        if focused.strip() == name:
            return
    raise AssertionError(f"{name} was not reached with 15 presses of the Tab key.")


def test_customer_books_and_pays_without_a_mouse(db, page):
    expect = playwright_api.expect
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    flight = NewFlight(
        flight_number="FB101",
        origin_id=flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        destination_id=flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        aircraft_id=flights.create_aircraft(db, AircraftInput(registration="FB-1", model="Small", capacity=6))["id"],
        departure_time=DEPARTURE,
        arrival_time=DEPARTURE + timedelta(hours=3),
        price="120.5",
    )
    flights.create_flight(db, flight)

    login = page.locator("#login")
    login.get_by_label("Email").fill("lina@example.com")
    login.get_by_label("Password").fill(PASSWORD)
    page.keyboard.press("Enter")
    page.get_by_role("button", name="View seats").focus()
    page.keyboard.press("Enter")

    # Every step starts at its title, so the next control is only a few presses away.
    title = page.locator("#booking-title")
    expect(title).to_have_text("Choose a seat on FB101")
    expect(title).to_be_focused()
    press_tab_until(page, "Seat 1B, available")
    page.keyboard.press("Space")
    press_tab_until(page, "Book seat")
    page.keyboard.press("Enter")

    expect(title).to_have_text("Your booking")
    expect(title).to_be_focused()
    press_tab_until(page, "Pay JOD 120.500")
    page.keyboard.press("Enter")

    expect(title).to_have_text("Your booking is confirmed")
    expect(title).to_be_focused()
    expect(page.locator("#ticket-details")).to_contain_text("1B")
