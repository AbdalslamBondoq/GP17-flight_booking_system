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
