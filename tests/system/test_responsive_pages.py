"""System test: every page at screen widths from 360 px to 1920 px (NFR-03).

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
# 1101 px is the narrowest width that shows tables with columns.
WIDTHS = [360, 768, 1101, 1920]
# Long values show layout problems that short test data hides.
NAME = "Maximiliana-Alexandrina Konstantinopoulou-Featherstonehaugh"
CITY = "Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch"


@pytest.fixture
def flight_id(db):
    flight = NewFlight(
        flight_number="FB1010",
        origin_id=flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        destination_id=flights.create_airport(db, AirportInput(code="LLA", city=CITY))["id"],
        aircraft_id=flights.create_aircraft(
            db, AircraftInput(registration="JY-ABCDEFG", model="Boeing 787-9 Dreamliner Extended Range", capacity=40)
        )["id"],
        departure_time=DEPARTURE,
        arrival_time=DEPARTURE + timedelta(hours=3),
        price="99999.999",
    )
    return flights.create_flight(db, flight)["id"]


@pytest.fixture(params=WIDTHS)
def page(request, browser, address):
    page = browser.new_page(viewport={"width": request.param, "height": 800})
    page.goto(address)
    return page


def log_in(page, email):
    login = page.locator("#login")
    login.get_by_label("Email").fill(email)
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()
    playwright_api.expect(page.locator("#who")).to_have_text(NAME)


def check_layout(page):
    """The page has no horizontal scrolling, and no visible element ends outside the window."""
    outside = page.evaluate("""() => {
      const width = document.documentElement.clientWidth;
      const boxes = [...document.querySelectorAll("body *")].map((item) => [item, item.getBoundingClientRect()]);
      const names = boxes.filter(([, box]) => box.width && (box.right > width + 1 || box.left < -1))
        .map(([item]) => `${item.tagName} ${item.id || item.className}`);
      return document.documentElement.scrollWidth > width ? ["horizontal scrolling", ...names] : names;
    }""")
    assert outside == []


def test_guest_pages_fit_the_screen(page):
    check_layout(page)
    page.get_by_role("button", name="Sign up").first.click()
    playwright_api.expect(page.locator("#register")).to_be_visible()
    check_layout(page)


def test_search_and_seat_pages_fit_the_screen(db, flight_id, page):
    accounts.register_customer(db, NAME, "customer@example.com", PASSWORD)
    log_in(page, "customer@example.com")
    check_layout(page)
    form = page.locator("#search-form")
    form.locator("[name=origin_id]").select_option(label="Amman (AMM)")
    form.locator("[name=destination_id]").select_option(label=f"{CITY} (LLA)")
    form.get_by_label("Travel date").fill(str(DEPARTURE.date()))
    form.get_by_role("button", name="Search").click()
    playwright_api.expect(page.locator(".flight")).to_have_count(1)
    check_layout(page)
    page.get_by_role("button", name="View seats").click()
    playwright_api.expect(page.locator("#seats .seat")).to_have_count(40)
    check_layout(page)


def test_booking_pages_fit_the_screen(db, flight_id, page):
    customer_id = accounts.register_customer(db, NAME, "customer@example.com", PASSWORD)["id"]
    seats = bookings.seat_map(db, flight_id)[1]
    paid = bookings.create_booking(db, customer_id, flight_id, seats[0]["id"])
    payments.pay(db, customer_id, paid, "SUCCESSFUL")
    bookings.create_booking(db, customer_id, flight_id, seats[1]["id"])
    log_in(page, "customer@example.com")
    my_bookings = page.get_by_role("button", name="My Bookings", exact=True)
    my_bookings.click()
    playwright_api.expect(page.locator(".booking")).to_have_count(2)
    check_layout(page)
    page.get_by_role("button", name="Cancel booking").click()
    playwright_api.expect(page.locator("#cancel-dialog")).to_be_visible()
    check_layout(page)
    page.get_by_role("button", name="Keep booking").click()
    page.locator(".booking").get_by_role("button", name="Pay").click()
    playwright_api.expect(page.locator("#payment-form")).to_be_visible()
    check_layout(page)
    my_bookings.click()
    page.get_by_role("button", name="View e-ticket").click()
    playwright_api.expect(page.locator("#ticket")).to_be_visible()
    check_layout(page)


def test_flight_administration_pages_fit_the_screen(db, flight_id, page):
    accounts.create_admin(db, NAME, "admin@example.com", PASSWORD)
    log_in(page, "admin@example.com")
    for section, add_button in (("Flights", "Add flight"), ("Airports", "Add airport"), ("Aircraft", "Add aircraft")):
        page.locator("#admin-nav").get_by_role("button", name=section).click()
        playwright_api.expect(page.locator("tbody:visible tr").first).to_contain_text("Edit")
        check_layout(page)
        page.get_by_role("button", name=add_button).click()
        playwright_api.expect(page.locator("dialog[open]")).to_be_visible()
        check_layout(page)
        page.locator("dialog[open]").get_by_role("button", name="Cancel").click()


def test_administrator_accounts_page_fits_the_screen(db, page):
    accounts.create_user(db, NAME, "manager@example.com", PASSWORD, accounts.SYSTEM_MANAGER)
    accounts.create_admin(db, NAME, "a.very.long.administrator.address@subdomain.example.com", PASSWORD)
    log_in(page, "manager@example.com")
    row = page.locator("#admins tr")
    playwright_api.expect(row).to_contain_text("Active")
    check_layout(page)
    # One line of text: 24 px, with 10 px of space and a border of 1 px above and below.
    for button in row.get_by_role("button").all():
        assert button.bounding_box()["height"] <= 46, "The text of the button is broken into two lines."
    page.get_by_role("button", name="Add administrator").click()
    check_layout(page)


def test_user_and_booking_lists_fit_the_screen(db, flight_id, page):
    accounts.create_user(db, NAME, "manager@example.com", PASSWORD, accounts.SYSTEM_MANAGER)
    email = "a.very.long.customer.address@subdomain.example.com"
    customer_id = accounts.register_customer(db, NAME, email, PASSWORD)["id"]
    bookings.create_booking(db, customer_id, flight_id, bookings.seat_map(db, flight_id)[1][0]["id"])
    log_in(page, "manager@example.com")
    for name in ("Users", "Bookings"):
        page.locator("#manager-nav").get_by_role("button", name=name).click()
        playwright_api.expect(page.locator("tbody:visible tr").first).to_contain_text(email)
        check_layout(page)
