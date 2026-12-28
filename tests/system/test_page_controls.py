"""System test: the controls that filter and arrange data in the pages (FR-05, FR-11, FR-15).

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
DEPARTURE = datetime.now(timezone.utc).replace(hour=0, minute=30) + timedelta(days=30)


@pytest.fixture
def flight_ids(db):
    """Twelve flights from Amman to Dubai on one day. Their prices are JOD 10, 20, and so on to 120."""
    amman = flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"]
    dubai = flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"]
    ids = []
    for number in range(1, 13):
        aircraft = AircraftInput(registration=f"FB-{number}", model="Small", capacity=6)
        departure = DEPARTURE + timedelta(hours=number)
        flight = NewFlight(
            flight_number=f"FB{number}",
            origin_id=amman,
            destination_id=dubai,
            aircraft_id=flights.create_aircraft(db, aircraft)["id"],
            departure_time=departure,
            arrival_time=departure + timedelta(hours=3),
            price=number * 10,
        )
        ids.append(flights.create_flight(db, flight)["id"])
    return ids


def log_in(page, email):
    login = page.locator("#login")
    login.get_by_label("Email").fill(email)
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()


def test_customer_browses_all_flights_and_searches_without_a_date(db, flight_ids, page):
    expect = playwright_api.expect
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    log_in(page, "lina@example.com")
    expect(page.locator("#result-text")).to_have_text("12 flights found")
    expect(page.locator(".flight")).to_have_count(6)
    form = page.locator("#search-form")
    form.locator("[name=origin_id]").select_option(label="Dubai (DXB)")
    form.get_by_role("button", name="Search").click()
    expect(page.locator("#result-text")).to_have_text("No flights were found.")
    form.locator("[name=origin_id]").select_option(label="Amman (AMM)")
    form.get_by_role("button", name="Search").click()
    expect(page.locator("#result-text")).to_have_text("12 flights found")


def test_customer_swaps_the_airports_and_limits_the_price_with_the_slider(db, flight_ids, page):
    expect = playwright_api.expect
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    log_in(page, "lina@example.com")
    form = page.locator("#search-form")
    form.locator("[name=origin_id]").select_option(label="Dubai (DXB)")
    form.locator("[name=destination_id]").select_option(label="Amman (AMM)")
    form.get_by_role("button", name="Swap the two airports").click()
    form.get_by_label("Travel date").fill(str(DEPARTURE.date()))
    form.get_by_role("button", name="Search").click()
    expect(page.locator("#result-text")).to_have_text("12 flights found")

    slider = page.get_by_label("Price limit slider")
    slider.fill("30")
    expect(page.get_by_label("Maximum price")).to_have_value("30")
    expect(page.locator("#result-text")).to_have_text("3 flights found")
    slider.fill("120")
    expect(page.get_by_label("Maximum price")).to_have_value("")
    expect(page.locator("#result-text")).to_have_text("12 flights found")


def test_customer_filters_the_bookings_by_status(db, flight_ids, page):
    expect = playwright_api.expect
    lina = accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)["id"]
    for flight_id, paid in zip(flight_ids, (True, False)):
        booking = bookings.create_booking(db, lina, flight_id, bookings.seat_map(db, flight_id)[1][0]["id"])
        if paid:
            payments.pay(db, lina, booking, "SUCCESSFUL")
    log_in(page, "lina@example.com")
    page.get_by_role("button", name="My Bookings", exact=True).click()
    expect(page.locator(".booking")).to_have_count(2)
    status = page.locator("#booking-filter")
    status.select_option("CONFIRMED")
    expect(page.locator(".booking")).to_have_count(1)
    expect(page.locator(".booking")).to_contain_text("FB1")
    status.select_option("CANCELLED")
    expect(page.locator("#no-bookings")).to_have_text("No bookings have this status.")


def test_administrator_filters_the_flights_and_opens_the_next_page(db, flight_ids, page):
    expect = playwright_api.expect
    accounts.create_admin(db, "Adam", "adam@example.com", PASSWORD)
    with db:
        db.execute("UPDATE flights SET status = 'DELAYED' WHERE id = ?", (flight_ids[0],))
    log_in(page, "adam@example.com")
    rows = page.locator("#flights-rows tr")
    expect(rows).to_have_count(10)
    page.get_by_role("button", name="Next").click()
    expect(rows).to_have_count(2)
    expect(page.get_by_role("button", name="Next")).to_be_disabled()
    page.locator("#flights-section").get_by_label("Status").select_option("DELAYED")
    expect(rows).to_have_count(1)
    page.locator("#flights-section").get_by_label("Status").select_option("CANCELLED")
    expect(rows).to_have_text("No flights match these filters.")
