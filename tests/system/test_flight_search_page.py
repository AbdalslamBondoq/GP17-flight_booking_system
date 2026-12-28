"""System tests: flight search in a real browser (FR-04, FR-05, NFR-02).

They need Playwright (pip install playwright) and Google Chrome, and are skipped without them.
"""

import time
from datetime import datetime, timedelta, timezone

import pytest

from src.auth import service as accounts
from src.flights import service as flights
from src.flights.models import AircraftInput, AirportInput

playwright_api = pytest.importorskip("playwright.sync_api")

PASSWORD = "test-password-1"
FLIGHTS = 1000
SEATS = 150
TRAVEL_DATE = str(datetime.now(timezone.utc).date() + timedelta(days=30))


@pytest.fixture
def many_flights(db):
    """1,000 flights with their seats, all on one route and date, which is the slowest case for one search.

    One more flight leaves on the next day, so the list of all flights is different from the search result.
    """
    accounts.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    origin = flights.create_airport(db, AirportInput(code="AMM", city="Amman"))["id"]
    destination = flights.create_airport(db, AirportInput(code="DXB", city="Dubai"))["id"]
    aircraft = AircraftInput(registration="FB-1", model="Airbus A320", capacity=SEATS)
    aircraft_id = flights.create_aircraft(db, aircraft)["id"]
    start = datetime.fromisoformat(TRAVEL_DATE)
    rows = []
    for index in range(FLIGHTS):
        departure = start + timedelta(minutes=index)
        times = [moment.strftime("%Y-%m-%dT%H:%MZ") for moment in (departure, departure + timedelta(hours=3))]
        rows.append((index + 1, f"FB{index}", origin, destination, aircraft_id, *times, 50_000 + index))
    next_day = start + timedelta(days=1)
    times = [moment.strftime("%Y-%m-%dT%H:%MZ") for moment in (next_day, next_day + timedelta(hours=3))]
    rows.append((FLIGHTS + 1, "FB9999", origin, destination, aircraft_id, *times, 40_000))
    seats = [(flight[0], number) for flight in rows for number in flights.seat_numbers(SEATS)]
    with db:
        db.executemany(
            """INSERT INTO flights (id, flight_number, origin_id, destination_id, aircraft_id,
                                    departure_time, arrival_time, price_fils)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        db.executemany("INSERT INTO seats (flight_id, seat_number) VALUES (?, ?)", seats)


def test_customer_searches_filters_and_sorts_within_three_seconds(many_flights, page):
    login = page.locator("#login")
    login.get_by_label("Email").fill("lina@example.com")
    login.get_by_label("Password").fill(PASSWORD)
    login.get_by_role("button").click()
    expect = playwright_api.expect
    expect(page.locator("#result-text")).to_have_text(f"{FLIGHTS + 1} flights found")
    form = page.locator("#search-form")
    form.locator("[name=origin_id]").select_option(label="Amman (AMM)")
    form.locator("[name=destination_id]").select_option(label="Dubai (DXB)")
    form.get_by_label("Travel date").fill(TRAVEL_DATE)

    cards = page.locator("#found .flight")
    started = time.perf_counter()
    form.get_by_role("button", name="Search").click()
    page.get_by_text(f"{FLIGHTS} flights found", exact=True).wait_for()
    seconds = time.perf_counter() - started
    print(f"{FLIGHTS} flights were displayed after {seconds:.2f} seconds.")
    assert seconds < 3

    # The result is divided into pages of six flights.
    expect(cards).to_have_count(6)
    expect(cards.first).to_contain_text("FB0")
    page.locator("#result-pages").get_by_role("button", name="Next").click()
    expect(cards.first).to_contain_text("FB6")

    filters = page.locator("#filter-form")
    filters.get_by_label("Maximum price").fill("50.004")
    filters.get_by_label("Price: high to low").check()
    playwright_api.expect(page.locator("#result-text")).to_have_text("5 flights found")
    playwright_api.expect(cards.first).to_contain_text("JOD 50.004")
    filters.get_by_label("Maximum price").fill("1")
    filters.get_by_label("Maximum price").press("Enter")
    playwright_api.expect(page.locator("#result-text")).to_contain_text("No flights match these filters.")
