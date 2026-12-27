"""System test: My Bookings and cancellation in a real browser (FR-11 to FR-14).

It needs Playwright (pip install playwright) and Google Chrome, and is skipped without them.
"""

import re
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
def lina(db):
    return accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)["id"]


@pytest.fixture
def flight_id(db):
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


@pytest.fixture
def book(db, lina, flight_id):
    def create(number, paid):
        seat_id = bookings.seat_map(db, flight_id)[1][number]["id"]
        booking_id = bookings.create_booking(db, lina, flight_id, seat_id)
        if paid:
            payments.pay(db, lina, booking_id, "SUCCESSFUL")
        return booking_id

    return create


def open_my_bookings(page):
    login = page.locator("#login")
    login.get_by_label("Email").fill("lina@example.com")
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()
    page.get_by_role("button", name="My Bookings", exact=True).click()


def test_customer_views_the_ticket_and_cancels_the_booking(book, page):
    expect = playwright_api.expect
    book(0, paid=True)
    open_my_bookings(page)
    card = page.locator(".booking")
    expect(card).to_contain_text("FB101: AMM to DXB")
    expect(card).to_contain_text("Confirmed")
    expect(page.locator("#notification-list")).to_contain_text("is confirmed")

    card.get_by_role("button", name="View e-ticket").click()
    expect(page.locator("#ticket-number")).to_have_text(re.compile(r"^TK-[A-Z0-9]{10}$"))
    page.get_by_role("button", name="Back to My Bookings").click()

    card.get_by_role("button", name="Cancel booking").click()
    expect(page.locator("#cancel-text")).to_contain_text("Your refund is JOD 60.250.")
    page.get_by_role("button", name="Keep booking").click()
    expect(card).to_contain_text("Confirmed")
    card.get_by_role("button", name="Cancel booking").click()
    page.get_by_role("button", name="Confirm cancellation").click()
    expect(page.locator("#message")).to_have_text("The booking is cancelled. Refund: JOD 60.250.")
    expect(card).to_contain_text("Cancelled")
    expect(card.get_by_role("button")).to_have_count(0)


def test_customer_pays_for_a_pending_booking_from_my_bookings(book, page):
    expect = playwright_api.expect
    book(0, paid=False)
    open_my_bookings(page)
    page.locator(".booking").get_by_role("button", name="Pay").click()
    expect(page.locator("#held-title")).to_have_text("Seat 1A is held for you")
    page.get_by_role("button", name="Pay JOD 120.500").click()
    expect(page.locator("#booking-title")).to_have_text("Your booking is confirmed")
    page.get_by_role("button", name="Back to My Bookings").click()
    expect(page.locator(".booking")).to_contain_text("Confirmed")


def test_customer_can_choose_another_seat_from_my_bookings(book, page):
    expect = playwright_api.expect
    book(0, paid=False)
    open_my_bookings(page)
    page.locator(".booking").get_by_role("button", name="Pay").click()
    page.get_by_role("button", name="Choose another seat").click()
    expect(page.get_by_role("button", name="Seat 1A, held")).to_be_disabled()
    expect(page.get_by_role("button", name="Seat 1B, available")).to_be_enabled()


def test_page_shows_the_reason_when_the_booking_was_already_cancelled(db, book, page):
    expect = playwright_api.expect
    book(0, paid=True)
    open_my_bookings(page)
    page.get_by_role("button", name="Cancel booking").click()
    with db:
        db.execute("UPDATE bookings SET status = 'CANCELLED', refund_fils = 60250")
        db.execute("UPDATE seats SET status = 'AVAILABLE'")
    page.get_by_role("button", name="Confirm cancellation").click()
    expect(page.locator("#message")).to_have_text("Only a confirmed booking can be cancelled.")
    expect(page.locator(".booking")).to_contain_text("Cancelled")


def test_page_shows_a_message_when_there_are_no_bookings(lina, page):
    open_my_bookings(page)
    playwright_api.expect(page.locator("#no-bookings")).to_be_visible()
    page.get_by_role("button", name="Find a flight").click()
    playwright_api.expect(page.locator("#search-form")).to_be_visible()
