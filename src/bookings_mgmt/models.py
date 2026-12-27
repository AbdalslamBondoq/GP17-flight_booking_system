"""Input rules for cancelling a booking (FR-12)."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Cancellation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The refund that the page displayed, so a customer never confirms one amount and receives another.
    refund: Annotated[Decimal, Field(ge=0, max_digits=8, decimal_places=3)]
