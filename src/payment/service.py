"""Rules for paying for a booking, confirming it, and issuing its e-ticket (FR-09, FR-10).

The rules are described in docs/payment_specification.md.
"""

import secrets
import sqlite3
import string
from datetime import datetime

from ..booking.service import BookingRefused, NotFound, current_time, expire_holds, open_flight, time_text

HOLD_ENDED = "The hold on this seat has ended. Choose a seat again."
ALREADY_PAID = "This booking already has a payment."

TICKET_CHARACTERS = string.ascii_uppercase + string.digits


def new_ticket_number() -> str:
    """The number is random, so it cannot be guessed from another ticket."""
    return "TK-" + "".join(secrets.choice(TICKET_CHARACTERS) for _ in range(10))


def start_payment(db: sqlite3.Connection, user_id: int, booking_id: int, now: datetime | None = None) -> None:
    """Step 1. Checks that the booking can be paid and saves a PENDING payment."""
    now = now or current_time()
    expire_holds(db, now)
    with db:
        # Take the write lock before the checks, so two requests cannot pay for the same booking.
        db.execute("BEGIN IMMEDIATE")
        booking = db.execute(
            "SELECT flight_id, status, total_fils FROM bookings WHERE id = ? AND user_id = ?", (booking_id, user_id)
        ).fetchone()
        if booking is None:
            raise NotFound
        if db.execute("SELECT 1 FROM payments WHERE booking_id = ?", (booking_id,)).fetchone():
            raise BookingRefused(ALREADY_PAID)
        if booking["status"] != "PENDING":
            raise BookingRefused(HOLD_ENDED)
        open_flight(db, booking["flight_id"], now)
        db.execute(
            "INSERT INTO payments (booking_id, amount_fils, payment_date) VALUES (?, ?, ?)",
            (booking_id, booking["total_fils"], time_text(now)),
        )
