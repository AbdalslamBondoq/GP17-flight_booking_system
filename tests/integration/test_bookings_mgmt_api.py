"""Integration tests: My Bookings, cancellation, and notification endpoints with the database (FR-11 to FR-14)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import pytest

TODAY = datetime.now(timezone.utc).date()


@pytest.fixture
def new_flight(admin):
    places = {
        "origin_id": admin.post("/api/airports", json={"code": "AMM", "city": "Amman"}).json()["id"],
        "destination_id": admin.post("/api/airports", json={"code": "DXB", "city": "Dubai"}).json()["id"],
        "aircraft_id": admin.post(
            "/api/aircraft", json={"registration": "FB-1", "model": "A320", "capacity": 12}
        ).json()["id"],
    }

    def create(number, days):
        day = TODAY + timedelta(days=days)
        times = {"departure_time": f"{day}T08:30Z", "arrival_time": f"{day}T11:35Z"}
        response = admin.post("/api/flights", json=places | times | {"flight_number": number, "price": "120.5"})
        assert response.status_code == 201
        return response.json()["id"]

    return create


@pytest.fixture
def customer(new_customer):
    return new_customer("Lina")


def book(client, flight_id, number=0, result="SUCCESSFUL"):
    seat = client.get(f"/api/flights/{flight_id}/seats").json()["seats"][number]
    response = client.post("/api/bookings", json={"flight_id": flight_id, "seat_id": seat["id"]})
    assert response.status_code == 201
    if result:
        payment = client.post("/api/payments", json={"booking_id": response.json()["id"], "result": result})
        assert payment.status_code == 201
    return response.json()["id"]


def cancel(client, booking_id, refund="60.250"):
    return client.post(f"/api/bookings/{booking_id}/cancellation", json={"refund": refund})


def test_my_bookings_shows_the_details_and_the_refund(customer, new_flight):
    far, near = new_flight("FB101", 30), new_flight("FB102", 5)
    first, second = book(customer, far), book(customer, near)
    result = customer.get("/api/bookings").json()
    assert [(b["id"], b["flight_number"], b["refund_now"]) for b in result] == [
        (second, "FB102", "0.000"),
        (first, "FB101", "60.250"),
    ]
    booking = result[1]
    assert (booking["status"], booking["origin"], booking["destination"]) == ("CONFIRMED", "AMM", "DXB")
    assert (booking["seat_number"], booking["total"], booking["refund"]) == ("1A", "120.500", None)


def test_customer_without_bookings_gets_an_empty_list(customer):
    assert customer.get("/api/bookings").json() == []
    assert customer.get("/api/notifications").json() == []


def test_cancellation_returns_the_refund_and_releases_the_seat(customer, new_flight):
    flight_id = new_flight("FB101", 30)
    booking_id = book(customer, flight_id)
    response = cancel(customer, booking_id)
    assert response.status_code == 200
    assert response.json() == {"id": booking_id, "status": "CANCELLED", "refund": "60.250"}
    (booking,) = customer.get("/api/bookings").json()
    assert (booking["status"], booking["refund"], booking["refund_now"]) == ("CANCELLED", "60.250", None)
    assert customer.get(f"/api/bookings/{booking_id}/ticket").status_code == 404
    assert customer.get(f"/api/flights/{flight_id}/seats").json()["seats"][0]["status"] == "AVAILABLE"


def test_a_wrong_refund_and_a_second_cancellation_are_refused(customer, new_flight):
    booking_id = book(customer, new_flight("FB101", 5))
    changed = cancel(customer, booking_id, "60.250")
    assert (changed.status_code, changed.json()["detail"]) == (
        409,
        "The refund for this booking has changed. Check it and confirm again.",
    )
    assert cancel(customer, booking_id, "0").status_code == 200
    second = cancel(customer, booking_id, "0")
    assert (second.status_code, second.json()["detail"]) == (409, "Only a confirmed booking can be cancelled.")


@pytest.mark.parametrize("body", [{}, {"refund": "-1"}, {"refund": "1.0001"}, {"refund": "0", "status": "COMPLETED"}])
def test_invalid_cancellation_input_is_refused(customer, new_flight, body):
    booking_id = book(customer, new_flight("FB101", 30))
    assert customer.post(f"/api/bookings/{booking_id}/cancellation", json=body).status_code == 422
    assert customer.get("/api/bookings").json()[0]["status"] == "CONFIRMED"


def test_only_one_of_two_simultaneous_cancellations_is_accepted(customer, new_flight):
    flight_id = new_flight("FB101", 30)
    for number in range(4):
        booking_id = book(customer, flight_id, number)
        barrier = Barrier(2)

        def request(_, booking_id=booking_id, barrier=barrier):
            barrier.wait()
            return cancel(customer, booking_id).status_code

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(request, range(2))) == [200, 409]


def test_customers_cannot_see_or_cancel_the_bookings_of_others(customer, new_customer, new_flight):
    booking_id = book(customer, new_flight("FB101", 30))
    omar = new_customer("Omar")
    assert omar.get("/api/bookings").json() == []
    assert omar.get("/api/notifications").json() == []
    assert cancel(omar, booking_id).status_code == 404
    assert customer.get("/api/bookings").json()[0]["status"] == "CONFIRMED"


def test_only_a_customer_can_use_my_bookings(new_client, admin, manager, customer, new_flight):
    booking_id = book(customer, new_flight("FB101", 30))
    for client, status in [(new_client(), 401), (admin, 403), (manager, 403)]:
        assert client.get("/api/bookings").status_code == status
        assert client.get("/api/notifications").status_code == status
        assert cancel(client, booking_id).status_code == status


def test_notification_is_listed_after_a_successful_payment_only(customer, new_flight):
    flight_id = new_flight("FB101", 30)
    book(customer, flight_id, 0, "FAILED")
    booking_id = book(customer, flight_id, 0)
    (notification,) = customer.get("/api/notifications").json()
    assert notification["booking_id"] == booking_id
    assert "FB101 from AMM to DXB is confirmed" in notification["message"]
