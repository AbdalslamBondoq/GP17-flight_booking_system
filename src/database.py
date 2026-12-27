"""SQLite connection and schema for the Flight Booking System."""

import os
import sqlite3
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "flight_booking.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('CUSTOMER', 'ADMIN', 'SYSTEM_MANAGER')),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS airports (
    id   INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS aircraft (
    id           INTEGER PRIMARY KEY,
    registration TEXT NOT NULL UNIQUE,
    model        TEXT NOT NULL,
    capacity     INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 600)
);

-- Times are UTC text such as 2027-01-15T08:30Z, which also sorts correctly.
-- Prices are whole fils (1 JOD = 1000 fils), so money is never rounded.
CREATE TABLE IF NOT EXISTS flights (
    id             INTEGER PRIMARY KEY,
    flight_number  TEXT NOT NULL,
    origin_id      INTEGER NOT NULL REFERENCES airports (id),
    destination_id INTEGER NOT NULL REFERENCES airports (id),
    aircraft_id    INTEGER NOT NULL REFERENCES aircraft (id),
    departure_time TEXT NOT NULL,
    arrival_time   TEXT NOT NULL,
    price_fils     INTEGER NOT NULL CHECK (price_fils > 0),
    status         TEXT NOT NULL DEFAULT 'SCHEDULED' CHECK (status IN ('SCHEDULED', 'DELAYED', 'CANCELLED')),
    UNIQUE (flight_number, departure_time),
    CHECK (origin_id <> destination_id),
    CHECK (departure_time < arrival_time)
);

CREATE TABLE IF NOT EXISTS seats (
    id          INTEGER PRIMARY KEY,
    flight_id   INTEGER NOT NULL REFERENCES flights (id) ON DELETE CASCADE,
    seat_number TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'HELD', 'BOOKED')),
    UNIQUE (flight_id, seat_number)
);

-- total_fils is the flight price when the booking was created.
CREATE TABLE IF NOT EXISTS bookings (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users (id),
    flight_id       INTEGER NOT NULL REFERENCES flights (id),
    seat_id         INTEGER NOT NULL REFERENCES seats (id),
    created_at      TEXT NOT NULL,
    hold_expires_at TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'PENDING'
                    CHECK (status IN ('PENDING', 'CONFIRMED', 'CANCELLED', 'EXPIRED', 'COMPLETED')),
    total_fils      INTEGER NOT NULL CHECK (total_fils > 0),
    refund_fils     INTEGER
);

-- A seat can have many past bookings, but only one active booking (FR-08).
CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking_per_seat
    ON bookings (seat_id) WHERE status IN ('PENDING', 'CONFIRMED', 'COMPLETED');

-- booking_id is unique, so a booking cannot be paid twice (FR-09). No card details are stored.
CREATE TABLE IF NOT EXISTS payments (
    id           INTEGER PRIMARY KEY,
    booking_id   INTEGER NOT NULL UNIQUE REFERENCES bookings (id),
    amount_fils  INTEGER NOT NULL CHECK (amount_fils > 0),
    status       TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'SUCCESSFUL', 'FAILED', 'REFUNDED')),
    payment_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    id            INTEGER PRIMARY KEY,
    booking_id    INTEGER NOT NULL UNIQUE REFERENCES bookings (id),
    ticket_number TEXT NOT NULL UNIQUE,
    issued_at     TEXT NOT NULL
);

-- The simulated confirmation of a booking (FR-14). A booking has at most one.
CREATE TABLE IF NOT EXISTS notifications (
    id         INTEGER PRIMARY KEY,
    booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings (id),
    message    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def database_path() -> str:
    return os.environ.get("FLIGHT_DB", str(DEFAULT_PATH))


def connect(path: str) -> sqlite3.Connection:
    # FastAPI may open and use one request's connection from different worker threads.
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def create_tables(path: str) -> None:
    db = connect(path)
    try:
        db.executescript(SCHEMA)
    finally:
        db.close()
