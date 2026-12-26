# Payment and E-ticket Specification

This document describes how a pending booking is paid, when it is confirmed, and what the e-ticket contains (FR-09, FR-10). The user steps are in UC-09, UC-10, and UC-19 of the [use case descriptions](../uml/use_case_description.md). The seat hold is described in the [booking specification](booking_specification.md). The confirmation notification (FR-14) is added in v0.6.0.

## Simulated Payment

- No real payment is made. The page does not ask for card details or any other payment data, and none are stored.
- The customer selects the result to simulate: a successful payment or a failed payment.
- The amount is the booking amount. The customer cannot change it.

## When a Payment Is Accepted

The backend starts a payment only when all of these conditions are met:

| Condition | Message when it is not met |
|---|---|
| The booking belongs to the logged-in customer | This record does not exist. |
| The booking is pending and its hold is active | The hold on this seat has ended. Choose a seat again. |
| The flight is not cancelled and has not departed | This flight can no longer be booked. |
| The booking has no payment yet | This booking already has a payment. |

A booking has at most one payment. The database enforces this rule, so pressing the button twice or sending two requests at the same time cannot pay twice.

## Payment Steps

1. In one transaction, the backend checks the conditions and saves the payment with status `PENDING`.
2. The simulated payment service returns the result.
3. In a second transaction, the backend checks the booking and its hold again, and then saves the outcome.

| Result | Hold at step 3 | Payment | Booking | Seat | E-ticket |
|---|---|---|---|---|---|
| Successful | Active | `SUCCESSFUL` | `CONFIRMED` | `BOOKED` | Issued |
| Failed | Active | `FAILED` | `CANCELLED` | `AVAILABLE` | None |
| Successful | Ended | `REFUNDED` | `EXPIRED` | `AVAILABLE` | None |
| Failed | Ended | `FAILED` | `EXPIRED` | `AVAILABLE` | None |

All changes in one row are saved together or not at all. A confirmed booking therefore always has a booked seat and an e-ticket.

After a failed payment the customer can select a seat again, which creates a new booking.

## E-ticket

- Each confirmed booking has exactly one e-ticket.
- The ticket number is unique. It is `TK-` followed by 10 random letters and digits, so it cannot be guessed from another ticket.
- The e-ticket shows the ticket number, passenger name, flight number, route, departure and arrival times in UTC, seat, amount paid, and issue time.
- The passenger is the customer who made the booking.

## Access

Only a logged-in customer can pay for a booking and view an e-ticket, and only for their own bookings. In v0.5.0 the e-ticket is displayed after payment. My Bookings, which lists earlier bookings and their e-tickets, is added in v0.6.0.
