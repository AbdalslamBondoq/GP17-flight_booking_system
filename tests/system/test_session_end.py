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
    # The page is ready when it shows the result of loading all flights.
    expect(page.locator("#result-text")).to_have_text("No flights were found.")
    with db:
        db.execute("DELETE FROM sessions")
    page.get_by_role("button", name="My Bookings", exact=True).click()
    expect(page.locator("#message")).to_have_text(ENDED)
    expect(page.locator("#login")).to_be_visible()
    expect(page.locator("#account")).to_be_hidden()


def test_open_dialog_closes_when_the_administrator_is_deactivated(db, page):
    expect = playwright_api.expect
    admin = accounts.create_admin(db, "Adam", "adam@example.com", PASSWORD)
    log_in(page, "adam@example.com")
    page.locator("#admin-nav").get_by_role("button", name="Airports").click()
    page.get_by_role("button", name="Add airport").click()
    accounts.configure_admin(db, admin["id"], is_active=False)
    page.get_by_label("Code (three letters)").fill("AMM")
    page.get_by_label("City", exact=True).fill("Amman")
    page.get_by_role("button", name="Save airport").click()
    expect(page.locator("#message")).to_have_text(ENDED)
    expect(page.locator("dialog[open]")).to_have_count(0)
    expect(page.locator("#admin")).to_be_hidden()


def test_wrong_password_is_not_reported_as_an_ended_session(db, page):
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    log_in(page, "lina@example.com", "wrong-password")
    playwright_api.expect(page.locator("#message")).to_have_text("Incorrect email or password.")
