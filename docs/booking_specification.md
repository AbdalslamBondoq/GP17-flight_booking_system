# Seat Selection and Booking Specification

This document describes how seats are displayed, how a pending booking is created, and how the 10-minute seat hold works (FR-06, FR-07, FR-08). The user steps are in UC-05 to UC-08 of the [use case descriptions](../uml/use_case_description.md). Payment and confirmation are designed in v0.5.0.

## Seat Map

- The customer opens the seat map from a flight in the search results.
- The map shows every seat of the flight in rows of six, with its number and status: `AVAILABLE`, `HELD`, or `BOOKED`.
- Only an available seat can be selected.
- The map does not show who holds or booked a seat.

## Creating a Booking

One booking is for one seat on one flight. The backend accepts the request only when all of these conditions are met:

| Condition | Message when it is not met |
|---|---|
| The seat belongs to the selected flight | The selected seat does not exist on this flight. |
| The flight is not cancelled and has not departed | This flight can no longer be booked. |
| The customer has fewer than 4 pending bookings on this flight | You can hold up to 4 seats on a flight at the same time. |
| The seat is available | This seat is no longer available. Select another seat. |

When the request is accepted, the backend does the following in one database transaction:

1. Creates a booking with status `PENDING` and a hold expiry time 10 minutes later.
2. Records the current flight price as the booking amount. A later price change does not affect the booking.
3. Marks the seat as `HELD`.

The customer then sees the flight, the seat, the amount, and the time left on the hold.

## Two Requests for the Same Seat

The transaction takes the database write lock before it checks the seat, so two requests cannot check the same seat at the same time. The first request obtains the hold, and the second one receives the message that the seat is no longer available. A unique index in the database also allows only one active booking for each seat.

## Hold Expiry

- A hold is active until its expiry time. At that time or later, the booking cannot be confirmed.
- When a hold expires, the booking becomes `EXPIRED` and the seat becomes `AVAILABLE` in one transaction.
- A background task expires old holds every 30 seconds.
- The backend also expires old holds before it searches flights, shows a seat map, or creates a booking. The customer therefore never sees a seat as held after its 10 minutes have ended.

## Effect on Flight Administration

A flight that has any booking, including a cancelled or expired one, cannot be deleted and its aircraft cannot be changed, so booking records are never lost. The administrator can set the flight status to `CANCELLED` instead.

## Access

Only a logged-in customer can open the seat map and create a booking. A customer can see only their own booking details.
