"""Rules for viewing and cancelling the customer's own bookings (FR-11, FR-12, FR-13).

The rules are described in docs/booking_management_specification.md.
"""

import sqlite3
from datetime import datetime

from ..booking.service import current_time, expire_holds
from ..flights.service import utc_text
from .refund import refund_fils

BOOKINGS_QUERY = """
SELECT bookings.id, bookings.status, bookings.total_fils, bookings.refund_fils, bookings.created_at,
       seats.seat_number, flights.flight_number, flights.departure_time, flights.arrival_time,
       flights.status AS flight_status, origin.code AS origin, destination.code AS destination
FROM bookings
JOIN seats ON seats.id = bookings.seat_id
JOIN flights ON flights.id = bookings.flight_id
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
WHERE bookings.user_id = ?
ORDER BY bookings.id DESC
"""


def complete_departed(db: sqlite3.Connection, now: datetime | None = None) -> None:
    """Completes the confirmed bookings of departed flights. A flight that the airline cancelled did not depart."""
    with db:
        db.execute(
            """UPDATE bookings SET status = 'COMPLETED' WHERE status = 'CONFIRMED' AND flight_id IN
               (SELECT id FROM flights WHERE departure_time <= ? AND status <> 'CANCELLED')""",
            (utc_text(now or current_time()),),
        )


def refund_now(booking: sqlite3.Row, now: datetime) -> int | None:
    """The refund if the booking is cancelled now, or None if it cannot be cancelled."""
    if booking["status"] != "CONFIRMED" or booking["departure_time"] <= utc_text(now):
        return None
    return refund_fils(booking["total_fils"], booking["departure_time"], now)


def list_bookings(
    db: sqlite3.Connection, user_id: int, now: datetime | None = None
) -> list[tuple[sqlite3.Row, int | None]]:
    """FR-11. Returns the customer's own bookings, the newest first, each with its refund if it is cancelled now."""
    now = now or current_time()
    expire_holds(db, now)
    complete_departed(db, now)
    return [(booking, refund_now(booking, now)) for booking in db.execute(BOOKINGS_QUERY, (user_id,)).fetchall()]
