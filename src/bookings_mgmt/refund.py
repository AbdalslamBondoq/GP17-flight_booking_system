"""Refund calculation for a cancelled booking (FR-13)."""

from datetime import datetime, timedelta

REFUND_PERIOD = timedelta(days=14)


def refund_fils(paid_fils: int, departure_time: str, now: datetime) -> int:
    """Half of the amount at 14 days or more before departure, rounded down to a whole fils. Otherwise zero."""
    departure = datetime.fromisoformat(departure_time.replace("Z", "+00:00"))
    return paid_fils // 2 if departure - now >= REFUND_PERIOD else 0
