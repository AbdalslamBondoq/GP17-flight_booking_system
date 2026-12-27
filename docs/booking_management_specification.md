# Booking Management Specification

This document describes how a customer views and cancels bookings, how the refund is calculated, and how the booking confirmation is recorded (FR-11, FR-12, FR-13, FR-14). The user steps are in UC-11 to UC-14 of the [use case descriptions](../uml/use_case_description.md), and the order of the interactions is in the [cancellation sequence diagram](../uml/sequence_cancellation.md).

## My Bookings

- Only a logged-in customer can open My Bookings, and it shows only their own bookings.
- The newest booking is displayed first.
- Each booking shows the flight number, route, departure and arrival times in UTC, seat, amount, and status.
- If the airline cancelled the flight, the booking also shows that the flight is cancelled.
- If the customer has no bookings, the page displays a message.

| Status | What the customer can do |
|---|---|
| `PENDING` | Open the booking and pay while the hold is active |
| `CONFIRMED` | View the e-ticket, and cancel before departure |
| `COMPLETED` | View the e-ticket |
| `CANCELLED` | View the recorded refund, if a confirmed booking was cancelled |
| `EXPIRED` | Nothing |

## Completed Bookings

A confirmed booking becomes `COMPLETED` when its flight has departed. The backend checks this before it shows or cancels bookings. The seat stays `BOOKED`. A booking on a flight that the airline cancelled does not become `COMPLETED`, because the flight did not depart.

## Cancellation

The backend cancels a booking only when all of these conditions are met:

| Condition | Message when it is not met |
|---|---|
| The booking belongs to the logged-in customer | This record does not exist. |
| The booking is confirmed | Only a confirmed booking can be cancelled. |
| The flight has not reached its departure time | This flight has departed, so the booking cannot be cancelled. |
| The refund is still the amount that the page displayed | The refund for this booking has changed. Check it and confirm again. |

1. The page displays the refund and asks the customer to confirm.
2. In one transaction, the backend checks the conditions, marks the booking as `CANCELLED`, releases the seat, and records the refund.

All changes are saved together or not at all. A booking can be cancelled only once, even when two requests arrive at the same time. The e-ticket of a cancelled booking is no longer displayed.

## Refund

| Time of cancellation | Refund |
|---|---|
| 14 days or more before departure | 50% of the amount paid |
| Less than 14 days before departure | Zero |

- 14 days are exactly 14 times 24 hours before the current departure time of the flight, in UTC.
- Amounts are whole fils. Half of an odd amount is rounded down to a whole fils.
- The refund is recorded in the booking. A payment with a refund greater than zero is marked as `REFUNDED`. Otherwise it stays `SUCCESSFUL`.
- The same rules apply when the airline cancelled the flight.
- Refunds are simulated. No real money is returned.

## Booking Confirmation

- After a booking is confirmed, the system records one simulated confirmation notification for it. No email is sent.
- The notification contains the flight number, route, departure time in UTC, seat, and ticket number.
- The notification is recorded after the transaction that confirms the booking. If it cannot be recorded, the error is logged and the booking stays confirmed.
- The customer views the notifications in My Bookings. A failed payment and an expired booking have no notification.
