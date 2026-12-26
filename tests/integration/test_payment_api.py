"""Integration tests: payment and e-ticket endpoints with the database (FR-09, FR-10)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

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


def test_a_second_payment_and_a_late_payment_are_refused(db, customer, flight):
    paid, late = book(customer, flight, 0), book(customer, flight, 1)
    assert pay(customer, paid).status_code == 201
    second = pay(customer, paid)
    assert (second.status_code, second.json()["detail"]) == (409, "This booking already has a payment.")
    with db:
        db.execute("UPDATE bookings SET hold_expires_at = '2020-01-01T00:00:00Z' WHERE id = ?", (late,))
    refused = pay(customer, late)
    assert (refused.status_code, refused.json()["detail"]) == (
        409,
        "The hold on this seat has ended. Choose a seat again.",
    )


def test_only_one_of_two_simultaneous_payments_is_accepted(db, customer, flight):
    for number in range(4):
        booking_id = book(customer, flight, number)
        barrier = Barrier(2)

        def request(result, booking_id=booking_id, barrier=barrier):
            barrier.wait()
            return pay(customer, booking_id, result).status_code

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(request, ["SUCCESSFUL", "SUCCESSFUL"])) == [201, 409]
        assert db.execute("SELECT COUNT(*) FROM payments WHERE booking_id = ?", (booking_id,)).fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM tickets WHERE booking_id = ?", (booking_id,)).fetchone()[0] == 1


def test_customer_cannot_use_the_booking_of_another_customer(customer, new_customer, flight):
    omar = new_customer("Omar")
    booking_id = book(customer, flight)
    assert pay(omar, booking_id).status_code == 404
    assert pay(customer, booking_id).status_code == 201
    assert omar.get(f"/api/bookings/{booking_id}/ticket").status_code == 404


def test_only_a_customer_can_pay_and_view_a_ticket(new_client, admin, manager, customer, flight):
    booking_id = book(customer, flight)
    for client, status in [(new_client(), 401), (admin, 403), (manager, 403)]:
        assert pay(client, booking_id).status_code == status
        assert client.get(f"/api/bookings/{booking_id}/ticket").status_code == status


@pytest.mark.parametrize("extra", [{"result": "REFUNDED"}, {"amount": "1"}, {"card_number": "test"}])
def test_an_unknown_result_an_amount_and_card_details_are_refused(db, customer, flight, extra):
    body = {"booking_id": book(customer, flight), "result": "SUCCESSFUL"} | extra
    assert customer.post("/api/payments", json=body).status_code == 422
    assert db.execute("SELECT COUNT(*) FROM payments").fetchone()[0] == 0
