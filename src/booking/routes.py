"""HTTP endpoints for seats and bookings. All of them require a logged-in customer."""

from collections.abc import Iterator
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..auth.access import CurrentUser, Database, require_role
from ..auth.service import CUSTOMER
from ..flights.models import price_in_jod
from . import service
from .models import NewBooking


def booking_errors() -> Iterator[None]:
    """Turns the errors of the service into HTTP answers for every route in this file."""
    try:
        yield
    except service.NotFound:
        raise HTTPException(404, "This record does not exist.")
    except service.BookingRefused as error:
        raise HTTPException(409, str(error))


router = APIRouter(prefix="/api", dependencies=[Depends(require_role(CUSTOMER)), Depends(booking_errors)])


class SeatView(BaseModel):
    id: int
    seat_number: str
    status: str


class SeatMap(BaseModel):
    flight_id: int
    flight_number: str
    origin: str
    destination: str
    departure_time: str
    price: Decimal
    seats: list[SeatView]


class BookingView(BaseModel):
    id: int
    status: str
    flight_id: int
    flight_number: str
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    seat_number: str
    total: Decimal
    hold_expires_at: str
    seconds_left: int


def booking_view(db: Database, user_id: int, booking_id: int) -> BookingView:
    booking, seconds_left = service.get_booking(db, user_id, booking_id)
    return BookingView(**booking, total=price_in_jod(booking["total_fils"]), seconds_left=seconds_left)


@router.get("/flights/{flight_id}/seats")
def view_seats(flight_id: int, db: Database) -> SeatMap:
    flight, seats = service.seat_map(db, flight_id)
    return SeatMap(
        **flight, flight_id=flight["id"], price=price_in_jod(flight["price_fils"]), seats=[SeatView(**seat) for seat in seats]
    )


@router.post("/bookings", status_code=201)
def create_booking(booking: NewBooking, user: CurrentUser, db: Database) -> BookingView:
    booking_id = service.create_booking(db, user["id"], booking.flight_id, booking.seat_id)
    return booking_view(db, user["id"], booking_id)


@router.get("/bookings/{booking_id}")
def read_booking(booking_id: int, user: CurrentUser, db: Database) -> BookingView:
    return booking_view(db, user["id"], booking_id)
