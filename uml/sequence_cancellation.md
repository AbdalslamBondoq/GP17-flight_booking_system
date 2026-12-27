# Sequence Diagram - Cancel a Booking (UC-12 to UC-14)

## 1. Overview

This sequence diagram shows how a customer views their bookings and cancels a confirmed booking, and how the refund is calculated. The participants are the components of the [Component Diagram](component_diagram.md). The rules are in the [booking management specification](../docs/booking_management_specification.md).

## 2. Sequence Diagram

```mermaid
sequenceDiagram
    actor C as Customer
    participant UI as Customer Interface
    participant API as API Routes
    participant BM as Booking Management
    participant CR as Cancellation and Refund Calculation
    participant D as SQLite Database

    C->>UI: Open My Bookings
    UI->>API: GET /bookings
    API->>BM: Get the customer's bookings
    BM->>D: Mark bookings of departed flights as COMPLETED
    BM->>D: Read the customer's own bookings
    D-->>BM: Bookings
    BM-->>API: Bookings and the refund if cancelled now
    API-->>UI: Bookings and the refund if cancelled now
    UI-->>C: Display bookings and statuses

    C->>UI: Select cancel
    UI-->>C: Display the refund and ask for confirmation
    C->>UI: Confirm cancellation
    UI->>API: POST /bookings/{id}/cancellation (displayed refund)
    API->>CR: Cancel booking
    CR->>D: Begin transaction, read booking, payment, and departure time
    D-->>CR: Booking details
    CR->>CR: Check eligibility and calculate refund

    alt Booking can be cancelled and the refund is unchanged
        CR->>D: Booking CANCELLED, seat AVAILABLE, refund recorded
        CR->>D: Payment REFUNDED if the refund is greater than zero, commit
        CR-->>API: Booking cancelled + refund
        API-->>UI: Booking cancelled + refund
        UI-->>C: Display cancellation and refund
    else Booking cannot be cancelled or the refund has changed
        CR->>D: End transaction without changes
        CR-->>API: Reason
        API-->>UI: Reason
        UI-->>C: Display the reason
    end
```

Rendered image: [sequence_cancellation.png](rendered/sequence_cancellation.png)

## 3. Main Process Description

| Step | Description |
|---|---|
| 1. View Bookings | The backend returns only the bookings of the logged-in customer. |
| 2. Display Refund | The page displays the refund before the customer confirms. |
| 3. Check Eligibility | The backend checks the owner, the status, and the departure time inside the transaction. |
| 4. Calculate Refund | The refund is 50% at 14 days or more before departure, and zero otherwise. |
| 5. Save | The booking, seat, refund, and payment status are saved together. |
