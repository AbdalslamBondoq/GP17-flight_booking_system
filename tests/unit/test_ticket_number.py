"""Unit test: the format of the ticket numbers (FR-10)."""

import re

from src.payment.service import new_ticket_number


def test_ticket_numbers_are_random_and_have_the_documented_format():
    numbers = {new_ticket_number() for _ in range(1000)}
    assert len(numbers) == 1000
    assert all(re.fullmatch(r"TK-[A-Z0-9]{10}", number) for number in numbers)
