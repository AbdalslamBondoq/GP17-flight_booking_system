"""Rules for viewing and cancelling the customer's own bookings (FR-11, FR-12, FR-13).

The rules are described in docs/booking_management_specification.md.
"""

import sqlite3
from datetime import datetime

from ..booking.service import BookingRefused, NotFound, current_time, expire_holds
from ..flights.service import utc_text
from .refund import refund_fils

NOT_CONFIRMED = "Only a confirmed booking can be cancelled."
DEPARTED = "This flight has departed, so the booking cannot be cancelled."
REFUND_CHANGED = "The refund for this booking has changed. Check it and confirm again."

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


def cancel_booking(
    db: sqlite3.Connection, user_id: int, booking_id: int, shown_refund: int, now: datetime | None = None
) -> int:
    """FR-12, FR-13. Cancels a confirmed booking, releases its seat, and returns the recorded refund in fils."""
    now = now or current_time()
    complete_departed(db, now)
    with db:
        # Take the write lock before the checks, so two requests cannot cancel the same booking.
        db.execute("BEGIN IMMEDIATE")
        booking = db.execute(
            """SELECT bookings.status, bookings.seat_id, bookings.total_fils, flights.departure_time
               FROM bookings JOIN flights ON flights.id = bookings.flight_id
               WHERE bookings.id = ? AND bookings.user_id = ?""",
            (booking_id, user_id),
        ).fetchone()
        if booking is None:
            raise NotFound
        if booking["status"] == "COMPLETED":
            raise BookingRefused(DEPARTED)
        if booking["status"] != "CONFIRMED":
            raise BookingRefused(NOT_CONFIRMED)
        refund = refund_now(booking, now)
        if refund is None:
            raise BookingRefused(DEPARTED)
        if refund != shown_refund:
            raise BookingRefused(REFUND_CHANGED)
        db.execute("UPDATE bookings SET status = 'CANCELLED', refund_fils = ? WHERE id = ?", (refund, booking_id))
        db.execute("UPDATE seats SET status = 'AVAILABLE' WHERE id = ?", (booking["seat_id"],))
        if refund:
            db.execute("UPDATE payments SET status = 'REFUNDED' WHERE booking_id = ?", (booking_id,))
    return refund
