"""System test: the Users and Bookings pages of the System Manager (FR-17).

It needs Playwright (pip install playwright) and Google Chrome, and is skipped without them.
"""

from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.booking import service as bookings
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput, NewFlight
from src.payment import service as payments

playwright_api = pytest.importorskip("playwright.sync_api")

PASSWORD = "test-password-1"
DEPARTURE = datetime.now(timezone.utc).replace(hour=8, minute=30) + timedelta(days=30)


@pytest.fixture
def menu(db, page):
    """The menu of a logged-in System Manager."""
    accounts.create_user(db, "Test Manager", "manager@example.com", PASSWORD, accounts.SYSTEM_MANAGER)
    login = page.locator("#login")
    login.get_by_label("Email").fill("manager@example.com")
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()
    return page.locator("#manager-nav")


def test_manager_refreshes_and_filters_the_users(db, menu, page):
    expect = playwright_api.expect
    menu.get_by_role("button", name="Users").click()
    rows = page.locator("#users-rows tr")
    expect(rows).to_have_count(1)

    accounts.create_admin(db, "Adam", "adam@example.com", PASSWORD)
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    page.get_by_role("button", name="Refresh").click()
    expect(rows).to_have_count(3)
    expect(rows.first).to_contain_text("lina@example.com")

    page.get_by_label("Role").select_option(label="Airline Administrator")
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text("Adam")
    page.get_by_label("Role").select_option(label="All roles")
    page.get_by_label("Find a user by name or email").fill("LINA@")
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text("Lina")


def test_manager_opens_the_next_page_and_filters_the_bookings(db, menu, page):
    expect = playwright_api.expect
    flight = NewFlight(
        flight_number="FB101",
        origin_id=flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        destination_id=flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        aircraft_id=flights.create_aircraft(db, AircraftInput(registration="FB-1", model="Small", capacity=24))["id"],
        departure_time=DEPARTURE,
        arrival_time=DEPARTURE + timedelta(hours=3),
        price="120.5",
    )
    flight_id = flights.create_flight(db, flight)["id"]
    # Each customer has one booking. Only the booking of the first customer is paid.
    for number, seat in enumerate(bookings.seat_map(db, flight_id)[1][:12]):
        name = f"Customer{number}"
        customer_id = accounts.register_customer(db, name, f"{name.lower()}@example.com", PASSWORD)["id"]
        booking_id = bookings.create_booking(db, customer_id, flight_id, seat["id"])
        if number == 0:
            payments.pay(db, customer_id, booking_id, "SUCCESSFUL")

    menu.get_by_role("button", name="Bookings").click()
    rows = page.locator("#bookings-rows tr")
    expect(rows.first).to_contain_text("Customer11")
    first_page = rows.count()
    assert first_page < 12
    page.locator("#bookings-pages").get_by_role("button", name="2").click()
    expect(rows).to_have_count(12 - first_page)

    # A filter starts again at the first page.
    page.get_by_label("Booking status").select_option(label="Confirmed")
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text("customer0@example.com")
    expect(rows).to_contain_text("JOD 120.500")
