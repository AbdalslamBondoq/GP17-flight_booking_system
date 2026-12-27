"""Rules for viewing and cancelling the customer's own bookings (FR-11, FR-12, FR-13).

The rules are described in docs/booking_management_specification.md.
"""

import sqlite3
from datetime import datetime

from ..booking.service import current_time
from ..flights.service import utc_text


def complete_departed(db: sqlite3.Connection, now: datetime | None = None) -> None:
    """Completes the confirmed bookings of departed flights. A flight that the airline cancelled did not depart."""
    with db:
        db.execute(
            """UPDATE bookings SET status = 'COMPLETED' WHERE status = 'CONFIRMED' AND flight_id IN
               (SELECT id FROM flights WHERE departure_time <= ? AND status <> 'CANCELLED')""",
            (utc_text(now or current_time()),),
        )
