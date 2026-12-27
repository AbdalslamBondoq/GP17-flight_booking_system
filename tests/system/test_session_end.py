"""System test: the page after a session has ended (FR-03).

It needs Playwright (pip install playwright) and Google Chrome, and is skipped without them.
"""

import pytest

from src.auth import service as accounts

playwright_api = pytest.importorskip("playwright.sync_api")

PASSWORD = "test-password-1"
ENDED = "Your session has ended. Please log in again."


def log_in(page, email, password=PASSWORD):
    login = page.locator("#login")
    login.get_by_label("Email").fill(email)
    login.get_by_label("Password").fill(password)
    login.get_by_role("button").click()


def test_customer_returns_to_the_login_page(db, page):
    expect = playwright_api.expect
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    log_in(page, "lina@example.com")
    expect(page.locator("#search-form")).to_be_visible()
    with db:
        db.execute("DELETE FROM sessions")
    page.get_by_role("button", name="My Bookings", exact=True).click()
    expect(page.locator("#message")).to_have_text(ENDED)
    expect(page.locator("#login")).to_be_visible()
    expect(page.locator("#account")).to_be_hidden()
