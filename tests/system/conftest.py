"""Shared fixtures of the system tests: the running application, Google Chrome, and an open page."""

import threading
import time

import pytest
import uvicorn

from src.main import create_app


@pytest.fixture
def address(db_path):
    server = uvicorn.Server(uvicorn.Config(create_app(db_path), port=0, log_level="warning"))
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        assert thread.is_alive(), "The server did not start."
        time.sleep(0.05)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    thread.join()


@pytest.fixture
def browser():
    playwright_api = pytest.importorskip("playwright.sync_api")
    with playwright_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(channel="chrome")
        except playwright_api.Error as error:
            pytest.skip(f"Google Chrome is not available: {error}")
        yield browser
        browser.close()


@pytest.fixture
def page(browser, address):
    page = browser.new_page()
    page.goto(address)
    return page
