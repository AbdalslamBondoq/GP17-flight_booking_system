"""Component tests: preparing the database of an online server (FR-02, FR-15, NFR-01)."""

import pytest

from src import prepare_server
from src.auth import service


@pytest.fixture
def server(db_path, monkeypatch):
    monkeypatch.setenv("FLIGHT_DB", db_path)
    monkeypatch.setenv("MANAGER_PASSWORD", "manager-password-1")
    monkeypatch.setenv("ADMIN_PASSWORD", "admin-password-1")


def test_accounts_and_sample_flights_are_created(server, db):
    prepare_server.main()
    users = db.execute("SELECT email, role, password_hash FROM users ORDER BY id").fetchall()
    assert [(user["email"], user["role"]) for user in users] == [
        ("manager@example.com", service.SYSTEM_MANAGER),
        ("admin@example.com", service.ADMIN),
    ]
    assert not any("password-1" in user["password_hash"] for user in users)
    assert db.execute("SELECT count(*) FROM flights").fetchone()[0] == 6


def test_a_second_start_keeps_the_existing_records(server, db, monkeypatch):
    prepare_server.main()
    before = db.execute("SELECT id, password_hash FROM users").fetchall()
    monkeypatch.setenv("ADMIN_PASSWORD", "another-password-1")
    prepare_server.main()
    assert db.execute("SELECT id, password_hash FROM users").fetchall() == before
    assert db.execute("SELECT count(*) FROM flights").fetchone()[0] == 6


@pytest.mark.parametrize("password", [None, "short"])
def test_a_missing_or_short_password_stops_the_start_without_showing_it(server, monkeypatch, password):
    if password is None:
        monkeypatch.delenv("ADMIN_PASSWORD")
    else:
        monkeypatch.setenv("ADMIN_PASSWORD", password)
    with pytest.raises(SystemExit) as stopped:
        prepare_server.main()
    assert str(stopped.value) == "Set ADMIN_PASSWORD to a password with 8 to 128 characters."
