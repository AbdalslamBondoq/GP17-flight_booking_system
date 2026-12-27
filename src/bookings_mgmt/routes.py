"""HTTP endpoints for My Bookings and cancellation. All of them require a logged-in customer."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth.access import CurrentUser, Database, require_role
from ..auth.service import CUSTOMER
from ..booking.routes import booking_errors
from ..flights.models import price_in_jod
from . import service
from .models import Cancellation

router = APIRouter(prefix="/api", dependencies=[Depends(require_role(CUSTOMER)), Depends(booking_errors)])


class MyBooking(BaseModel):
    id: int
    status: str
    flight_number: str
    flight_status: str
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    seat_number: str
    total: Decimal
    refund: Decimal | None
    # The refund if the booking is cancelled now. It is empty when the booking cannot be cancelled.
    refund_now: Decimal | None


class CancelledBooking(BaseModel):
    id: int
    status: str
    refund: Decimal


def optional_price(fils: int | None) -> Decimal | None:
    return None if fils is None else price_in_jod(fils)


@router.get("/bookings")
def my_bookings(user: CurrentUser, db: Database) -> list[MyBooking]:
    return [
        MyBooking(
            **booking,
            total=price_in_jod(booking["total_fils"]),
            refund=optional_price(booking["refund_fils"]),
            refund_now=optional_price(refund),
        )
        for booking, refund in service.list_bookings(db, user["id"])
    ]


@router.post("/bookings/{booking_id}/cancellation")
def cancel_booking(booking_id: int, cancellation: Cancellation, user: CurrentUser, db: Database) -> CancelledBooking:
    refund = service.cancel_booking(db, user["id"], booking_id, int(cancellation.refund * 1000))
    return CancelledBooking(id=booking_id, status="CANCELLED", refund=price_in_jod(refund))
