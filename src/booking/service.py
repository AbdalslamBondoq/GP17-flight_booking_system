"""Rules for showing seats, creating pending bookings, and holding seats (FR-06, FR-07, FR-08).

The rules are described in docs/booking_specification.md.
"""

import sqlite3
from datetime import datetime, timedelta, timezone

from ..flights.service import utc_text

HOLD_TIME = timedelta(minutes=10)
MAX_PENDING = 4

FLIGHT_CLOSED = "This flight can no longer be booked."
SEAT_UNKNOWN = "The selected seat does not exist on this flight."
SEAT_TAKEN = "This seat is no longer available. Select another seat."
TOO_MANY_HOLDS = f"You can hold up to {MAX_PENDING} seats on a flight at the same time."

FLIGHT_QUERY = """
SELECT flights.id, flights.flight_number, flights.departure_time, flights.arrival_time,
       flights.price_fils, flights.status, origin.code AS origin, destination.code AS destination
FROM flights
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
WHERE flights.id = ?
"""

BOOKING_QUERY = """
SELECT bookings.id, bookings.status, bookings.hold_expires_at, bookings.total_fils, bookings.flight_id,
       seats.seat_number, flights.flight_number, flights.departure_time, flights.arrival_time,
       origin.code AS origin, destination.code AS destination
FROM bookings
JOIN seats ON seats.id = bookings.seat_id
JOIN flights ON flights.id = bookings.flight_id
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
WHERE bookings.id = ? AND bookings.user_id = ?
"""


class NotFound(Exception):
    pass


class BookingRefused(Exception):
    """The booking breaks a rule. The message is shown to the customer."""


def current_time() -> datetime:
    return datetime.now(timezone.utc)


def time_text(value: datetime) -> str:
    """UTC text with seconds, such as 2027-01-15T08:30:05Z, which also sorts correctly."""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def open_flight(db: sqlite3.Connection, flight_id: int, now: datetime) -> sqlite3.Row:
    """Returns the flight if customers can still book it."""
    flight = db.execute(FLIGHT_QUERY, (flight_id,)).fetchone()
    if flight is None:
        raise NotFound
    if flight["status"] == "CANCELLED" or flight["departure_time"] <= utc_text(now):
        raise BookingRefused(FLIGHT_CLOSED)
    return flight


def expire_holds(db: sqlite3.Connection, now: datetime | None = None) -> None:
    """FR-08. Expires the pending bookings whose hold has ended and releases their seats."""
    time = time_text(now or current_time())
    ended = "FROM bookings WHERE status = 'PENDING' AND hold_expires_at <= ?"
    # Most of the time no hold has ended, and then the write lock is not needed.
    if db.execute(f"SELECT 1 {ended}", (time,)).fetchone() is None:
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(f"UPDATE seats SET status = 'AVAILABLE' WHERE id IN (SELECT seat_id {ended})", (time,))
        db.execute("UPDATE bookings SET status = 'EXPIRED' WHERE status = 'PENDING' AND hold_expires_at <= ?", (time,))


def seat_map(
    db: sqlite3.Connection, flight_id: int, now: datetime | None = None
) -> tuple[sqlite3.Row, list[sqlite3.Row]]:
    """FR-06. Returns the flight and all its seats in order."""
    now = now or current_time()
    expire_holds(db, now)
    flight = open_flight(db, flight_id, now)
    seats = db.execute("SELECT id, seat_number, status FROM seats WHERE flight_id = ? ORDER BY id", (flight_id,))
    return flight, seats.fetchall()


def create_booking(
    db: sqlite3.Connection, user_id: int, flight_id: int, seat_id: int, now: datetime | None = None
) -> int:
    """FR-07, FR-08. Creates a PENDING booking, holds its seat, and returns the booking id."""
    now = now or current_time()
    expire_holds(db, now)
    with db:
        # Take the write lock before the seat is checked, so two requests cannot hold the same seat.
        db.execute("BEGIN IMMEDIATE")
        flight = open_flight(db, flight_id, now)
        seat = db.execute("SELECT status FROM seats WHERE id = ? AND flight_id = ?", (seat_id, flight_id)).fetchone()
        if seat is None:
            raise BookingRefused(SEAT_UNKNOWN)
        query = "SELECT COUNT(*) FROM bookings WHERE user_id = ? AND flight_id = ? AND status = 'PENDING'"
        if db.execute(query, (user_id, flight_id)).fetchone()[0] >= MAX_PENDING:
            raise BookingRefused(TOO_MANY_HOLDS)
        if seat["status"] != "AVAILABLE":
            raise BookingRefused(SEAT_TAKEN)
        cursor = db.execute(
            """INSERT INTO bookings (user_id, flight_id, seat_id, created_at, hold_expires_at, total_fils)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, flight_id, seat_id, time_text(now), time_text(now + HOLD_TIME), flight["price_fils"]),
        )
        db.execute("UPDATE seats SET status = 'HELD' WHERE id = ?", (seat_id,))
    return cursor.lastrowid


def get_booking(
    db: sqlite3.Connection, user_id: int, booking_id: int, now: datetime | None = None
) -> tuple[sqlite3.Row, int]:
    """Returns the customer's own booking and the seconds left on its hold."""
    now = now or current_time()
    expire_holds(db, now)
    booking = db.execute(BOOKING_QUERY, (booking_id, user_id)).fetchone()
    if booking is None:
        raise NotFound
    if booking["status"] != "PENDING":
        return booking, 0
    left = datetime.fromisoformat(booking["hold_expires_at"].replace("Z", "+00:00")) - now
    return booking, max(0, int(left.total_seconds()))
