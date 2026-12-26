"""Integration tests: seat and booking endpoints with the database (FR-06, FR-07, FR-08)."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from src.main import create_app

TRAVEL_DATE = str(datetime.now(timezone.utc).date() + timedelta(days=30))


@pytest.fixture
def flight(admin):
    origin = admin.post("/api/airports", json={"code": "AMM", "city": "Amman"}).json()["id"]
    destination = admin.post("/api/airports", json={"code": "DXB", "city": "Dubai"}).json()["id"]
    aircraft = admin.post("/api/aircraft", json={"registration": "FB-1", "model": "A320", "capacity": 12}).json()["id"]
    details = {
        "flight_number": "FB101",
        "origin_id": origin,
        "destination_id": destination,
        "aircraft_id": aircraft,
        "departure_time": f"{TRAVEL_DATE}T08:30Z",
        "arrival_time": f"{TRAVEL_DATE}T11:35Z",
        "price": "120.5",
    }
    response = admin.post("/api/flights", json=details)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def customer(new_customer):
    return new_customer("Lina")


def seat_map(client, flight):
    response = client.get(f"/api/flights/{flight['id']}/seats")
    assert response.status_code == 200
    return response.json()


def book(client, flight, seat):
    return client.post("/api/bookings", json={"flight_id": flight["id"], "seat_id": seat["id"]})


def test_customer_views_every_seat_with_its_status(db, customer, flight):
    seats = seat_map(customer, flight)["seats"]
    with db:
        db.execute("UPDATE seats SET status = 'BOOKED' WHERE id = ?", (seats[1]["id"],))
    assert book(customer, flight, seats[0]).status_code == 201
    result = seat_map(customer, flight)
    assert (result["flight_number"], result["origin"], result["destination"]) == ("FB101", "AMM", "DXB")
    assert (result["flight_id"], result["price"]) == (flight["id"], "120.500")
    assert [seat["status"] for seat in result["seats"]] == ["HELD", "BOOKED"] + ["AVAILABLE"] * 10
    # The map does not show who holds a seat.
    assert set(result["seats"][0]) == {"id", "seat_number", "status"}


def test_booking_returns_its_details_and_the_time_left(customer, flight):
    seat = seat_map(customer, flight)["seats"][0]
    response = book(customer, flight, seat)
    booking = response.json()
    assert response.status_code == 201
    assert (booking["status"], booking["seat_number"], booking["total"]) == ("PENDING", "1A", "120.500")
    assert (booking["flight_number"], booking["departure_time"]) == ("FB101", f"{TRAVEL_DATE}T08:30Z")
    assert 590 <= booking["seconds_left"] <= 600
    assert customer.get(f"/api/bookings/{booking['id']}").json()["status"] == "PENDING"


def test_a_taken_seat_and_an_unknown_flight_are_refused(customer, new_customer, flight):
    seat = seat_map(customer, flight)["seats"][0]
    assert book(customer, flight, seat).status_code == 201
    refused = book(new_customer("Omar"), flight, seat)
    assert refused.status_code == 409
    assert refused.json()["detail"] == "This seat is no longer available. Select another seat."
    assert book(customer, {"id": 999}, seat).status_code == 404
    assert customer.get("/api/flights/999/seats").status_code == 404


def test_only_a_customer_can_view_seats_and_book(new_client, admin, manager, customer, flight):
    seat = seat_map(customer, flight)["seats"][0]
    for client, status in [(new_client(), 401), (admin, 403), (manager, 403)]:
        assert client.get(f"/api/flights/{flight['id']}/seats").status_code == status
        assert book(client, flight, seat).status_code == status
        assert client.get("/api/bookings/1").status_code == status


def test_customer_cannot_read_the_booking_of_another_customer(customer, new_customer, flight):
    booking = book(customer, flight, seat_map(customer, flight)["seats"][0]).json()
    assert new_customer("Omar").get(f"/api/bookings/{booking['id']}").status_code == 404


def test_only_one_of_two_simultaneous_requests_gets_the_seat(db, new_customer, flight):
    clients = [new_customer("Lina"), new_customer("Omar")]
    # Each round uses another seat. The barrier makes both requests start together.
    for seat in seat_map(clients[0], flight)["seats"][:4]:
        barrier = Barrier(2)

        def request(client, seat=seat, barrier=barrier):
            barrier.wait()
            return book(client, flight, seat).status_code

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(request, clients)) == [201, 409]
        assert db.execute("SELECT COUNT(*) FROM bookings WHERE seat_id = ?", (seat["id"],)).fetchone()[0] == 1


def end_holds(db):
    with db:
        db.execute("UPDATE bookings SET hold_expires_at = '2020-01-01T00:00:00Z'")


def test_search_counts_a_seat_again_after_its_hold_ends(db, customer, flight):
    search = {"origin_id": flight["origin_id"], "destination_id": flight["destination_id"], "travel_date": TRAVEL_DATE}

    def available():
        return customer.get("/api/search/flights", params=search).json()["flights"][0]["available_seats"]

    booking = book(customer, flight, seat_map(customer, flight)["seats"][0]).json()
    assert available() == 11
    end_holds(db)
    assert available() == 12
    assert customer.get(f"/api/bookings/{booking['id']}").json()["status"] == "EXPIRED"


def test_background_task_expires_holds_without_a_request(db, db_path, customer, flight):
    assert book(customer, flight, seat_map(customer, flight)["seats"][0]).status_code == 201
    end_holds(db)
    # The task runs only while the application is running, which starts with this block.
    with TestClient(create_app(db_path)):
        deadline = time.monotonic() + 5
        while db.execute("SELECT status FROM bookings").fetchone()["status"] == "PENDING":
            assert time.monotonic() < deadline, "The hold was not expired."
            time.sleep(0.05)
    assert db.execute("SELECT COUNT(*) FROM seats WHERE status = 'HELD'").fetchone()[0] == 0
