"""System test: the printed e-ticket (FR-10).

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

# The contrast of each visible text of the ticket with white paper, by the formula of WCAG 2.
CONTRAST = """() => [...document.querySelectorAll("#ticket *")]
  .filter((item) => item.checkVisibility() && [...item.childNodes].some((node) => node.nodeType === 3 && node.data.trim()))
  .map((item) => {
    const [r, g, b] = getComputedStyle(item).color.match(/[0-9.]+/g).slice(0, 3).map((value) => {
      const part = value / 255;
      return part <= 0.03928 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
    });
    return [item.textContent.trim(), 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)];
  })"""


def test_all_text_of_the_printed_ticket_can_be_read(db, page):
    customer_id = accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)["id"]
    flight = NewFlight(
        flight_number="FB101",
        origin_id=flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"],
        destination_id=flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"],
        aircraft_id=flights.create_aircraft(db, AircraftInput(registration="FB-1", model="Small", capacity=6))["id"],
        departure_time=DEPARTURE,
        arrival_time=DEPARTURE + timedelta(hours=3),
        price="120.5",
    )
    flight_id = flights.create_flight(db, flight)["id"]
    booking_id = bookings.create_booking(db, customer_id, flight_id, bookings.seat_map(db, flight_id)[1][0]["id"])
    payments.pay(db, customer_id, booking_id, "SUCCESSFUL")

    login = page.locator("#login")
    login.get_by_label("Email").fill("lina@example.com")
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()
    page.get_by_role("button", name="My Bookings", exact=True).click()
    page.get_by_role("button", name="View e-ticket").click()
    playwright_api.expect(page.locator("#ticket")).to_be_visible()

    page.emulate_media(media="print")
    texts = page.evaluate(CONTRAST)
    assert len(texts) > 15
    assert [text for text in texts if text[1] < 4.5] == []
    # The controls of the page are not printed.
    playwright_api.expect(page.locator("header")).to_be_hidden()
    playwright_api.expect(page.get_by_role("button", name="Print or save ticket")).to_be_hidden()
