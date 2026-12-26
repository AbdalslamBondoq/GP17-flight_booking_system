"""Input rules for a new booking (FR-07)."""

from pydantic import BaseModel, ConfigDict


class NewBooking(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flight_id: int
    seat_id: int
