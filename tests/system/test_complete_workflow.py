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


def add_record(page, section, button, fields, saved):
    page.locator("#admin-nav").get_by_role("button", name=section).click()
    page.get_by_role("button", name=button).click()
    dialog = page.locator("dialog[open]")
    for name, value in fields.items():
        field = dialog.locator(f"[name={name}]")
        if name.endswith("_id"):
            field.select_option(label=value)
        else:
            field.fill(value)
    dialog.get_by_role("button", name="Save").click()
    playwright_api.expect(page.locator("#message")).to_have_text(saved)


def test_three_roles_use_the_application_together(db, page):
    """Nothing is prepared in the database except the System Manager, as in a new installation."""
    expect = playwright_api.expect
    accounts.create_user(db, "Mona", "mona@example.com", PASSWORD, accounts.SYSTEM_MANAGER)
    log_in(page, "mona@example.com")
    page.get_by_role("button", name="Add administrator").click()
    dialog = page.locator("#add-dialog")
    for name, value in {"name": "Adam", "email": "adam@example.com", "password": PASSWORD}.items():
        dialog.locator(f"[name={name}]").fill(value)
    dialog.get_by_role("button", name="Create account").click()
    expect(page.locator("#admins")).to_contain_text("adam@example.com")
    page.get_by_role("button", name="Log out").click()

    log_in(page, "adam@example.com")
    add_record(page, "Airports", "Add airport", {"code": "AMM", "city": "Amman"}, "The airport was saved.")
    add_record(page, "Airports", "Add airport", {"code": "CAI", "city": "Cairo"}, "The airport was saved.")
    aircraft = {"registration": "FB-1", "model": "Small", "capacity": "6"}
    add_record(page, "Aircraft", "Add aircraft", aircraft, "The aircraft was saved.")
    flight = {
        "flight_number": "FB500",
        "origin_id": "AMM - Amman",
        "destination_id": "CAI - Cairo",
        "aircraft_id": "FB-1 - Small, 6 seats",
        "departure_time": DEPARTURE.strftime("%Y-%m-%dT%H:%M"),
        "arrival_time": (DEPARTURE + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
        "price": "80",
    }
    add_record(page, "Flights", "Add flight", flight, "The flight was saved.")
    page.get_by_role("button", name="Log out").click()

    sign_up(page, "Lina", "lina@example.com")
    log_in(page, "lina@example.com")
    search(page, "Amman (AMM)", "Cairo (CAI)", DEPARTURE.date())
    book_and_pay(page, "1A", "80.000")
    page.get_by_role("button", name="Log out").click()

    # The next customer sees the booked seat, and nothing of the first customer.
    sign_up(page, "Omar", "omar@example.com")
    log_in(page, "omar@example.com")
    page.get_by_role("button", name="My Bookings", exact=True).click()
    expect(page.locator("#no-bookings")).to_be_visible()
    page.get_by_role("button", name="Flights", exact=True).click()
    search(page, "Amman (AMM)", "Cairo (CAI)", DEPARTURE.date())
    page.get_by_role("button", name="View seats").click()
    expect(page.get_by_role("button", name="Seat 1A, booked")).to_be_disabled()
