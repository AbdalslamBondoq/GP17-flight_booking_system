"""Records the simulated confirmation of a booking and lists the customer's notifications (FR-14).

The rules are described in docs/booking_management_specification.md. No email is sent.
"""

import logging
import sqlite3
from datetime import datetime

from ..booking.service import current_time, time_text

CONFIRMATION_QUERY = """
SELECT flights.flight_number, flights.departure_time, seats.seat_number, tickets.ticket_number,
       origin.code AS origin, destination.code AS destination
FROM bookings
JOIN tickets ON tickets.booking_id = bookings.id
JOIN seats ON seats.id = bookings.seat_id
JOIN flights ON flights.id = bookings.flight_id
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
WHERE bookings.id = ? AND bookings.status = 'CONFIRMED'
"""

LIST_QUERY = """
SELECT notifications.id, notifications.booking_id, notifications.message, notifications.created_at
FROM notifications
JOIN bookings ON bookings.id = notifications.booking_id
WHERE bookings.user_id = ?
ORDER BY notifications.id DESC
"""


def confirmation_message(booking: sqlite3.Row) -> str:
    departure = booking["departure_time"].replace("T", " ").replace("Z", " UTC")
    return (
        f"Your booking on flight {booking['flight_number']} from {booking['origin']} to {booking['destination']} "
        f"is confirmed. Departure: {departure}. Seat: {booking['seat_number']}. Ticket: {booking['ticket_number']}."
    )


def record_confirmation(db: sqlite3.Connection, booking_id: int, now: datetime | None = None) -> None:
    """Records the confirmation of a confirmed booking. An error is logged and does not change the booking."""
    try:
        with db:
            booking = db.execute(CONFIRMATION_QUERY, (booking_id,)).fetchone()
            if booking is None:
                return
            db.execute(
                "INSERT INTO notifications (booking_id, message, created_at) VALUES (?, ?, ?)",
                (booking_id, confirmation_message(booking), time_text(now or current_time())),
            )
    except sqlite3.Error:
        logging.getLogger(__name__).exception("The confirmation of booking %s could not be recorded.", booking_id)


def list_notifications(db: sqlite3.Connection, user_id: int) -> list[sqlite3.Row]:
    """Returns the customer's own notifications, the newest first."""
    return db.execute(LIST_QUERY, (user_id,)).fetchall()
