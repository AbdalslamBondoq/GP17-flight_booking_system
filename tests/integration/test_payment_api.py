"""Integration tests: payment and e-ticket endpoints with the database (FR-09, FR-10)."""

from datetime import datetime, timedelta, timezone

import pytest

TRAVEL_DATE = str(datetime.now(timezone.utc).date() + timedelta(days=30))


@pytest.fixture
def flight(admin):
    details = {
        "flight_number": "FB101",
        "origin_id": admin.post("/api/airports", json={"code": "AMM", "city": "Amman"}).json()["id"],
        "destination_id": admin.post("/api/airports", json={"code": "DXB", "city": "Dubai"}).json()["id"],
        "aircraft_id": admin.post(
            "/api/aircraft", json={"registration": "FB-1", "model": "A320", "capacity": 12}
        ).json()["id"],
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


def seats(client, flight):
    return client.get(f"/api/flights/{flight['id']}/seats").json()["seats"]


def book(client, flight, number=0):
    seat = seats(client, flight)[number]
    response = client.post("/api/bookings", json={"flight_id": flight["id"], "seat_id": seat["id"]})
    assert response.status_code == 201
    return response.json()["id"]


def pay(client, booking_id, result="SUCCESSFUL"):
    return client.post("/api/payments", json={"booking_id": booking_id, "result": result})


def test_successful_payment_confirms_the_booking_and_returns_the_ticket(customer, flight):
    booking_id = book(customer, flight)
    response = pay(customer, booking_id)
    payment = response.json()
    assert response.status_code == 201
    assert (payment["status"], payment["booking"]["status"]) == ("SUCCESSFUL", "CONFIRMED")
    ticket = payment["ticket"]
    assert (ticket["passenger_name"], ticket["seat_number"], ticket["amount_paid"]) == ("Lina", "1A", "120.500")
    assert (ticket["flight_number"], ticket["departure_time"]) == ("FB101", f"{TRAVEL_DATE}T08:30Z")
    assert customer.get(f"/api/bookings/{booking_id}/ticket").json() == ticket
    assert seats(customer, flight)[0]["status"] == "BOOKED"


def test_each_booking_has_its_own_ticket_number(customer, flight):
    tickets = [pay(customer, book(customer, flight, number)).json()["ticket"] for number in range(3)]
    assert len({ticket["ticket_number"] for ticket in tickets}) == 3


def test_failed_payment_cancels_the_booking_and_issues_no_ticket(customer, flight):
    booking_id = book(customer, flight)
    response = pay(customer, booking_id, "FAILED")
    payment = response.json()
    assert response.status_code == 201
    assert (payment["status"], payment["booking"]["status"], payment["ticket"]) == ("FAILED", "CANCELLED", None)
    assert customer.get(f"/api/bookings/{booking_id}/ticket").status_code == 404
    assert seats(customer, flight)[0]["status"] == "AVAILABLE"
