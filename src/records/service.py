"""Lists of all users and all bookings (FR-17). Nothing can be changed here."""

import sqlite3
from datetime import datetime

from ..booking.service import current_time, expire_holds
from ..bookings_mgmt.service import complete_departed

BOOKINGS_QUERY = """
SELECT bookings.id, bookings.status, bookings.total_fils, bookings.created_at, users.name AS customer, users.email,
       seats.seat_number, flights.flight_number, flights.departure_time,
       origin.code AS origin, destination.code AS destination
FROM bookings
JOIN users ON users.id = bookings.user_id
JOIN seats ON seats.id = bookings.seat_id
JOIN flights ON flights.id = bookings.flight_id
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
ORDER BY bookings.id DESC
"""


def list_users(db: sqlite3.Connection) -> list[sqlite3.Row]:
    """The newest account first. The password hash is not read from the database."""
    return db.execute("SELECT id, name, email, role, is_active, created_at FROM users ORDER BY id DESC").fetchall()


def list_all_bookings(db: sqlite3.Connection, now: datetime | None = None) -> list[sqlite3.Row]:
    """The newest booking first. Ended holds and departed flights are updated first, as in My Bookings."""
    now = now or current_time()
    expire_holds(db, now)
    complete_departed(db, now)
    return db.execute(BOOKINGS_QUERY).fetchall()
