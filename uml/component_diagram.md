# Component Diagram - Flight Booking System (Group 17)

## 1. Overview

The Flight Booking System has three layers: a web application, a FastAPI backend, and a SQLite database. Customers book flights, airline administrators manage flight data, and the System Manager creates and configures administrator accounts.

The backend simulates payments and records booking confirmations internally. The web application accesses the database through the backend API. Flight schedules can be imported from the external Airline Flight Data System, which is simulated.

## 2. Component Diagram

```mermaid
flowchart TB
    subgraph Actors["System Actors"]
        Customer["Customer"]
        Admin["Airline Administrator"]
        Manager["System Manager"]
    end

    subgraph Web["Web Application - HTML, CSS, JavaScript"]
        CustomerUI["Customer Interface"]
        AdminUI["Flight Administration Interface"]
        ManagerUI["System Management Interface"]
    end

    subgraph Backend["Backend API - Python / FastAPI"]
        API["API Routes"]

        subgraph Identity["Identity and Access"]
            Auth["Authentication"]
            Access["Role-Based Access Control"]
            Accounts["Admin Account Management"]
            Records["User and Booking Records"]
        end

        subgraph Flights["Flight Services"]
            Search["Flight Search"]
            FlightAdmin["Flight Management"]
            Import["Airline Data Import"]
        end

        subgraph Reservations["Booking Services"]
            Booking["Booking Management"]
            Seats["Seat Availability and Holding"]
            Expiry["Seat Hold Expiry<br/>(background task)"]
            Cancellation["Cancellation and Refund Calculation"]
        end

        subgraph Payments["Payment, Ticketing and Notifications"]
            Payment["Simulated Payment Processing"]
            Ticket["E-ticket Generation"]
            Notification["Simulated Booking Confirmation"]
        end
    end

    DB[("SQLite Database")]
    Airline["«External System»<br/>Airline Flight Data System<br/>(simulated)"]

    Customer --> CustomerUI
    Admin --> AdminUI
    Manager --> ManagerUI

    CustomerUI -->|HTTPS / JSON| API
    AdminUI -->|HTTPS / JSON| API
    ManagerUI -->|HTTPS / JSON| API

    API -->|Register, log in or log out| Auth
    API -->|Check permissions for protected operations| Access
    Access -->|System Manager only| Accounts
    Access -->|System Manager only| Records
    Access -->|Airline Administrator only| FlightAdmin
    Access -->|Customer booking operations| Booking
    API -->|Search and filter flights| Search
    API -->|View flight seats| Seats

    FlightAdmin -->|Import schedules| Import
    Import -->|Request flight schedules and prices| Airline

    Booking -->|Acquire, confirm or release a seat hold| Seats
    Expiry -->|Expire overdue holds every 30 seconds| Booking
    Booking -->|Process payment| Payment
    Booking -->|Issue ticket after confirmation| Ticket
    Booking -->|Record confirmation| Notification
    Booking -->|Cancel a confirmed booking| Cancellation
    Cancellation -->|Process an eligible refund| Payment
    Cancellation -->|Release the booked seat| Seats

    Auth --> DB
    Accounts --> DB
    Records --> DB
    FlightAdmin --> DB
    Search --> DB
    Booking --> DB
    Seats --> DB
    Cancellation --> DB
    Payment --> DB
    Ticket --> DB
    Notification --> DB
```

Rendered image: [component_diagram.png](rendered/component_diagram.png)

## 3. Main Component Responsibilities

The last column lists the requirements that each component implements.

| Component | Responsibility | Requirements |
|---|---|---|
| API Routes | Receive requests from the web application and route them to the appropriate backend components. | All FR |
| Authentication | Registers customers, hashes passwords, validates login credentials, and ends user sessions on logout. | FR-01, FR-03, NFR-01 |
| Role-Based Access Control | Checks the authenticated user's role before allowing a protected operation. | FR-03, NFR-04 |
| Admin Account Management | Allows the System Manager to create and configure administrator accounts. | FR-02 |
| User and Booking Records | Shows the System Manager read-only lists of all users and bookings, without password hashes. | FR-17 |
| Flight Management | Allows airline administrators to manage flights, schedules, airports, and aircraft. | FR-15, FR-16 |
| Airline Data Import | Reads flight schedules and prices from the simulated Airline Flight Data System and passes them to Flight Management, which validates and saves them. | FR-15 |
| Flight Search | Finds flights by origin, destination, and date. Supports filtering and sorting results by price and time. | FR-04, FR-05, NFR-02 |
| Seat Availability and Holding | Displays seat availability, manages 10-minute holds, and releases seats when a hold expires or a booking is cancelled. | FR-06, FR-08 |
| Seat Hold Expiry | Runs in the background while the backend is running. Every 30 seconds it asks Booking Management to expire the pending bookings whose hold has ended and to release their seats. | FR-08 |
| Booking Management | Creates pending bookings, retrieves the customer's own bookings, and coordinates payment, confirmation, ticket issuance, and cancellation. | FR-07, FR-09, FR-11 |
| Simulated Payment Processing | Produces a simulated payment result, records the transaction, and processes eligible simulated refunds. | FR-09, FR-13 |
| E-ticket Generation | Generates a unique e-ticket for a confirmed booking and stores it in the database. | FR-10 |
| Simulated Booking Confirmation | Records a confirmation message after the booking is confirmed. | FR-14 |
| Cancellation and Refund Calculation | Checks booking ownership and cancellation eligibility, calculates the refund, and coordinates seat release. | FR-12, FR-13 |

## 4. Data Storage

| Data | Stored information |
|---|---|
| Users | Customer, airline administrator, and System Manager accounts, including roles and password hashes. |
| Airports, aircraft, and flights | Airport codes, aircraft capacity, flight schedules, routes, and prices. |
| Seats | Seat number, associated flight, and availability status. |
| Bookings | Booking owner, flight, seat, booking status, hold expiration time, amount, and applicable refund. |
| Payments and tickets | Simulated payment results and electronic tickets linked to bookings. |
| Booking confirmations | Simulated confirmation records associated with confirmed bookings. |

## 5. Important Design Rules

1. Customers register through the public registration interface. Only the System Manager can create administrator accounts.
2. Only authorized airline administrators can manage flights, airports, and aircraft. Customers can view and cancel only their own bookings.
3. Checking seat availability, acquiring the seat hold, and creating the pending booking happen in one database transaction. Only one active booking can own a seat on a given flight.
4. A seat hold lasts 10 minutes. When the hold expires, the system marks the pending booking as `EXPIRED` and releases its seat.
5. If payment fails while the hold is active, the system marks the pending booking as `CANCELLED` and releases its seat.
6. Before confirming a booking, the backend verifies that payment succeeded and that the booking still owns an active hold. It then marks the booking as `CONFIRMED` and the seat as `BOOKED`.
7. After confirmation, the system issues an e-ticket and records a simulated booking confirmation.
8. A customer can cancel a confirmed booking before departure. Cancellation at least 14 days before departure gives a 50% refund. Cancellation less than 14 days before departure gives no refund.
9. Payment processing, refunds, and booking notifications are simulated inside the backend.

## 6. Technology Stack

| Layer or activity | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| Testing | pytest |
| Agentic AI development | Claude Code |
| Version control | Git and GitHub |

## 7. Related Documentation

- [Project Description](../docs/project_description.md)
- [Requirements](../docs/requirements.md)
- [Architecture](../docs/architecture.md)
- [C4 System Context Diagram](c4_context.md)
- [C4 Container Diagram](c4_container.md)
- [Use Case Diagram](use_case_diagram.md)
- [Booking Sequence Diagram](sequence_booking.md)
- [Booking State Diagram](state_booking.md)
- [Booking Activity Diagram](activity_booking.md)
- [Class Diagram](class_diagram.md)
- [Entity Relationship Diagram](erd.md)
- [Deployment Diagram](deployment_diagram.md)