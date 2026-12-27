"""Rules for paying for a booking, confirming it, and issuing its e-ticket (FR-09, FR-10).

The rules are described in docs/payment_specification.md.
"""

import secrets
import sqlite3
import string
from datetime import datetime

from ..booking.service import BookingRefused, NotFound, current_time, expire_holds, open_flight, time_text
from ..notifications.service import record_confirmation

HOLD_ENDED = "The hold on this seat has ended. Choose a seat again."
ALREADY_PAID = "This booking already has a payment."

TICKET_CHARACTERS = string.ascii_uppercase + string.digits

TICKET_QUERY = """
SELECT tickets.ticket_number, tickets.issued_at, users.name AS passenger_name, payments.amount_fils,
       seats.seat_number, flights.flight_number, flights.departure_time, flights.arrival_time,
       origin.code AS origin, destination.code AS destination
FROM tickets
JOIN bookings ON bookings.id = tickets.booking_id
JOIN payments ON payments.booking_id = bookings.id
JOIN users ON users.id = bookings.user_id
JOIN seats ON seats.id = bookings.seat_id
JOIN flights ON flights.id = bookings.flight_id
JOIN airports AS origin ON origin.id = flights.origin_id
JOIN airports AS destination ON destination.id = flights.destination_id
WHERE bookings.id = ? AND bookings.user_id = ? AND bookings.status IN ('CONFIRMED', 'COMPLETED')
"""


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


def finish_payment(db: sqlite3.Connection, booking_id: int, result: str, now: datetime | None = None) -> str:
    """Step 3. Saves the outcome of the payment in one transaction and returns the payment status."""
    time = time_text(now or current_time())
    with db:
        db.execute("BEGIN IMMEDIATE")
        booking = db.execute("SELECT seat_id, status, hold_expires_at FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        # The background task may have expired the booking, and then the seat may belong to another customer.
        pending = booking["status"] == "PENDING"
        active = pending and booking["hold_expires_at"] > time
        if active and result == "SUCCESSFUL":
            payment_status, booking_status, seat_status = "SUCCESSFUL", "CONFIRMED", "BOOKED"
            db.execute(
                "INSERT INTO tickets (booking_id, ticket_number, issued_at) VALUES (?, ?, ?)",
                (booking_id, new_ticket_number(), time),
            )
        else:
            payment_status = "REFUNDED" if result == "SUCCESSFUL" else "FAILED"
            booking_status, seat_status = "CANCELLED" if active else "EXPIRED", "AVAILABLE"
        db.execute("UPDATE payments SET status = ? WHERE booking_id = ?", (payment_status, booking_id))
        if pending:
            db.execute("UPDATE bookings SET status = ? WHERE id = ?", (booking_status, booking_id))
            db.execute("UPDATE seats SET status = ? WHERE id = ?", (seat_status, booking["seat_id"]))
    return payment_status


def pay(db: sqlite3.Connection, user_id: int, booking_id: int, result: str) -> str:
    """FR-09. Pays for a booking. The payment service is simulated: it returns the result the customer selected."""
    start_payment(db, user_id, booking_id)
    status = finish_payment(db, booking_id, result)
    if status == "SUCCESSFUL":
        record_confirmation(db, booking_id)
    return status


def get_ticket(db: sqlite3.Connection, user_id: int, booking_id: int) -> sqlite3.Row:
    """FR-10. Returns the e-ticket of the customer's own booking. A cancelled booking has no valid e-ticket."""
    ticket = db.execute(TICKET_QUERY, (booking_id, user_id)).fetchone()
    if ticket is None:
        raise NotFound
    return ticket
