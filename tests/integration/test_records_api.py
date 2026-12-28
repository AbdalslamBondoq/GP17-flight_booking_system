"""Integration tests: the lists of users and bookings for the System Manager (FR-17)."""

from datetime import datetime, timedelta, timezone

import pytest

TRAVEL_DATE = str(datetime.now(timezone.utc).date() + timedelta(days=30))


@pytest.fixture
def booking(admin, new_customer):
    details = {
        "flight_number": "FB101",
        "origin_id": admin.post("/api/airports", json={"code": "AMM", "city": "Amman"}).json()["id"],
        "destination_id": admin.post("/api/airports", json={"code": "DXB", "city": "Dubai"}).json()["id"],
        "aircraft_id": admin.post(
            "/api/aircraft", json={"registration": "FB-1", "model": "A320", "capacity": 6}
        ).json()["id"],
        "departure_time": f"{TRAVEL_DATE}T08:30Z",
        "arrival_time": f"{TRAVEL_DATE}T11:35Z",
        "price": "120.5",
    }
    flight = admin.post("/api/flights", json=details).json()
    customer = new_customer("Lina")
    seat = customer.get(f"/api/flights/{flight['id']}/seats").json()["seats"][0]
    response = customer.post("/api/bookings", json={"flight_id": flight["id"], "seat_id": seat["id"]})
    assert response.status_code == 201
    return response.json()


def test_manager_sees_all_users_newest_first_without_passwords(manager, new_customer):
    new_customer("Lina")
    users = manager.get("/api/records/users").json()
    assert [(user["name"], user["role"]) for user in users] == [
        ("Lina", "CUSTOMER"),
        ("Test Manager", "SYSTEM_MANAGER"),
    ]
    assert set(users[0]) == {"id", "name", "email", "role", "is_active", "created_at"}


def test_manager_sees_the_booking_of_a_customer(manager, booking):
    [record] = manager.get("/api/records/bookings").json()
    assert record["id"] == booking["id"]
    assert (record["customer"], record["email"]) == ("Lina", "lina@example.com")
    assert (record["flight_number"], record["seat_number"], record["status"]) == ("FB101", "1A", "PENDING")
    assert record["total"] == "120.500"


def test_an_ended_hold_is_shown_as_expired(manager, booking, db):
    with db:
        db.execute("UPDATE bookings SET hold_expires_at = '2020-01-01T00:00:00Z'")
    assert manager.get("/api/records/bookings").json()[0]["status"] == "EXPIRED"


@pytest.mark.parametrize("path", ["users", "bookings"])
def test_only_the_manager_can_see_the_lists(client, admin, new_customer, path):
    assert client.get(f"/api/records/{path}").status_code == 401
    assert admin.get(f"/api/records/{path}").status_code == 403
    assert new_customer("Lina").get(f"/api/records/{path}").status_code == 403
