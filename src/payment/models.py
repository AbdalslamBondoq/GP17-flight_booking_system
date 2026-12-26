"""Input rules for a simulated payment (FR-09)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class NewPayment(BaseModel):
    # Extra fields are refused, so card details or another amount cannot be sent.
    model_config = ConfigDict(extra="forbid")

    booking_id: int
    result: Literal["SUCCESSFUL", "FAILED"]
