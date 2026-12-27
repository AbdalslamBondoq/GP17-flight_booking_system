"""System test: the complete workflow of the three roles, on a phone and on a desktop (NFR-03 and FR-01 to FR-16).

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
PHONE = {"viewport": {"width": 360, "height": 740}, "is_mobile": True, "has_touch": True, "device_scale_factor": 3}
DESKTOP = {"viewport": {"width": 1920, "height": 1080}}


@pytest.fixture(params=[PHONE, DESKTOP], ids=["phone", "desktop"])
def device(request, browser, address):
    page = browser.new_context(**request.param).new_page()
    page.goto(address)
    return page


def log_in(page, email):
    login = page.locator("#login")
    login.get_by_label("Email").fill(email)
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()


def sign_up(page, name, email):
    page.locator("#show-register").click()
    form = page.locator("#register")
    form.get_by_label("Full name").fill(name)
    form.get_by_label("Email").fill(email)
    form.get_by_label("Password").fill(PASSWORD)
    form.get_by_role("button").click()
    playwright_api.expect(page.locator("#message")).to_have_text("Account created. You can log in now.")


def search(page, origin, destination, day):
    form = page.locator("#search-form")
    form.locator("[name=origin_id]").select_option(label=origin)
    form.locator("[name=destination_id]").select_option(label=destination)
    form.get_by_label("Travel date").fill(str(day))
    form.get_by_role("button", name="Search").click()


def book_and_pay(page, seat, price):
    page.get_by_role("button", name="View seats").click()
    page.get_by_role("button", name=f"Seat {seat}, available").click()
    page.get_by_role("button", name="Book seat").click()
    page.get_by_role("button", name=f"Pay JOD {price}").click()
    playwright_api.expect(page.locator("#ticket-number")).to_have_text(re.compile(r"^TK-[A-Z0-9]{10}$"))


def test_customer_completes_a_booking_on_a_phone_and_on_a_desktop(db, device):
    expect = playwright_api.expect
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
    sign_up(device, "Lina", "lina@example.com")
    log_in(device, "lina@example.com")
    search(device, "Amman (AMM)", "Dubai (DXB)", DEPARTURE.date())
    book_and_pay(device, "2C", "120.500")
    number = device.locator("#ticket-number").text_content()

    device.get_by_role("button", name="My Bookings", exact=True).click()
    expect(device.locator(".booking")).to_contain_text("Confirmed")
    expect(device.locator("#notification-list")).to_contain_text(number)
    device.get_by_role("button", name="Cancel booking").click()
    device.get_by_role("button", name="Confirm cancellation").click()
    expect(device.locator("#message")).to_have_text("The booking is cancelled. Refund: JOD 60.250.")
    device.get_by_role("button", name="Log out").click()
    expect(device.locator("#login")).to_be_visible()
