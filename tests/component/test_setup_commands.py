"""Component tests: the two commands that prepare a new installation (FR-02, FR-16, NFR-01)."""

import pytest

from src import load_sample_data, setup_manager
from src.auth import service

PASSWORD = "test-password-1"


@pytest.fixture(autouse=True)
def database_file(db_path, monkeypatch):
    monkeypatch.setenv("FLIGHT_DB", db_path)


@pytest.fixture
def answers(monkeypatch):
    """Gives the answers that a person types when the command asks for them."""

    def give(name, email, password):
        lines = iter([name, email])
        monkeypatch.setattr("builtins.input", lambda question: next(lines))
        monkeypatch.setattr("getpass.getpass", lambda question: password)

    return give


def test_the_manager_can_log_in_after_the_setup(answers, db):
    answers("Test Manager", "manager@example.com", PASSWORD)
    setup_manager.main()
    user = db.execute("SELECT * FROM users").fetchone()
    assert user["role"] == service.SYSTEM_MANAGER
    assert PASSWORD not in user["password_hash"]


def test_a_second_manager_is_not_created(answers, db):
    answers("Test Manager", "manager@example.com", PASSWORD)
    setup_manager.main()
    answers("Another Manager", "another@example.com", PASSWORD)
    with pytest.raises(SystemExit, match="A System Manager account already exists."):
        setup_manager.main()
    assert db.execute("SELECT count(*) FROM users").fetchone()[0] == 1


def test_invalid_answers_are_named_and_nothing_is_created(answers, db):
    answers("Test Manager", "not an email", "short")
    with pytest.raises(SystemExit) as stopped:
        setup_manager.main()
    assert str(stopped.value) == "Not created. Check: email, password."
    assert db.execute("SELECT count(*) FROM users").fetchone()[0] == 0


def test_the_email_of_a_customer_cannot_be_used_for_the_manager(answers, db):
    service.register_customer(db, "Lina", "lina@example.com", PASSWORD)
    answers("Test Manager", "lina@example.com", PASSWORD)
    with pytest.raises(SystemExit, match="This email is already registered."):
        setup_manager.main()
    assert db.execute("SELECT role FROM users").fetchone()["role"] == service.CUSTOMER


def test_the_sample_data_can_be_loaded_again(db, capsys):
    load_sample_data.main()
    counts = [db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in ("airports", "aircraft")]
    load_sample_data.main()
    assert [db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in ("airports", "aircraft")] == counts
    first, second = capsys.readouterr().out.splitlines()
    assert first.startswith(f"Added {sum(counts)} of {sum(counts)} records.")
    assert second.startswith(f"Added 0 of {sum(counts)} records.")
