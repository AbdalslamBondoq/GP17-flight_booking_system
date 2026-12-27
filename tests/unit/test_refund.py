"""Unit tests: the refund calculation on both sides of the 14-day limit (FR-13)."""

from datetime import datetime, timedelta, timezone

import pytest

from src.bookings_mgmt.refund import refund_fils

DEPARTURE = datetime(2027, 1, 15, 8, 30, tzinfo=timezone.utc)
LIMIT = DEPARTURE - timedelta(days=14)


@pytest.mark.parametrize(
    ("time", "expected"),
    [
        (LIMIT - timedelta(days=30), 60_250),
        (LIMIT - timedelta(seconds=1), 60_250),
        (LIMIT, 60_250),
        (LIMIT + timedelta(seconds=1), 0),
        (DEPARTURE - timedelta(minutes=1), 0),
    ],
)
def test_refund_is_half_until_exactly_14_days_before_departure(time, expected):
    assert refund_fils(120_500, "2027-01-15T08:30Z", time) == expected


def test_half_of_an_odd_amount_is_rounded_down():
    assert refund_fils(120_501, "2027-01-15T08:30Z", LIMIT) == 60_250
    assert refund_fils(1, "2027-01-15T08:30Z", LIMIT) == 0
