"""Rules for showing seats, creating pending bookings, and holding seats (FR-06, FR-07, FR-08).

The rules are described in docs/booking_specification.md.
"""

import sqlite3
from datetime import datetime, timezone

from ..flights.service import utc_text

FLIGHT_CLOSED = "This flight can no longer be booked."

FLIGHT_QUERY = """
SELECT flights.id, flights.flight_number, flights.departure_time, flights.arrival_time,
       flights.price_fils, flights.status, origin.code AS origin, destination.code AS destination
FROM flights
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
WHERE flights.id = ?
"""


class NotFound(Exception):
    pass


class BookingRefused(Exception):
    """The booking breaks a rule. The message is shown to the customer."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _open_flight(db: sqlite3.Connection, flight_id: int, now: datetime) -> sqlite3.Row:
    """Returns the flight if customers can still book it."""
    flight = db.execute(FLIGHT_QUERY, (flight_id,)).fetchone()
    if flight is None:
        raise NotFound
    if flight["status"] == "CANCELLED" or flight["departure_time"] <= utc_text(now):
        raise BookingRefused(FLIGHT_CLOSED)
    return flight


def seat_map(
    db: sqlite3.Connection, flight_id: int, now: datetime | None = None
) -> tuple[sqlite3.Row, list[sqlite3.Row]]:
    """FR-06. Returns the flight and all its seats in order."""
    flight = _open_flight(db, flight_id, now or _now())
    seats = db.execute("SELECT id, seat_number, status FROM seats WHERE flight_id = ? ORDER BY id", (flight_id,))
    return flight, seats.fetchall()
