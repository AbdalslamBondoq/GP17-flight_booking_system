# Architecture - Flight Booking System (Group 17)

## Overview

The Flight Booking System is a three-tier web application. Customers, airline administrators, and the system manager use the web interface. The Backend API enforces access permissions and booking rules. The database stores the records used by the application.

The backend includes two internal modules for simulated payments and booking notifications. It also uses one external system, the Airline Flight Data System, which is simulated in this project.

## Components

| Component | Responsibility |
|-----------|----------------|
| Web Application | Provides pages for registration, login, flight search, seat selection, payment, e-tickets, and My Bookings. Provides management screens according to the user's role. |
| Backend API | Authenticates users, checks permissions, searches flights, and manages seat holds, bookings, cancellations, refunds, and ticket issuance. |
| Database | Stores users, airports, aircraft, flights, seats, bookings, payments, tickets, and notifications. |
| Payment Service (simulated) | Processes simulated payment requests, returns success or failure, and processes simulated refunds. |
| Notification Service (simulated) | Records a booking confirmation that the customer can view after the booking is confirmed. |

## External Systems

| External system | Used by | Purpose |
|---|---|---|
| Airline Flight Data System (simulated) | Backend API, Airline Data Import component | Provides flight schedules and prices from the airline companies. An airline administrator starts the import, and the backend applies the same validation as for a flight entered by hand (FR-15). |

The import component is the only part of the backend that communicates with the airline system, so a real airline API could replace the simulation without changing the other components.

## Technology Stack

The team reviewed the alternatives and selected the following technologies.

| Area | Technology |
|------|---------------------|
| Backend | Python with FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Testing | pytest |
| Deployment (optional) | Docker Compose with nginx |
| Online versions | alwaysdata, and Render (free plan) |
| Development tools | Claude Code and GitHub |

## Key Design Decisions

### 1. Access to the database

The web application sends requests to the Backend API. The API validates each request, applies the business rules, and reads or updates the database.

### 2. Seat holds and booking outcomes

When a customer requests a booking, the backend checks that the seat belongs to the selected flight and is available. In one database transaction, it creates a `PENDING` booking, marks the seat as `HELD`, and records a hold expiry time 10 minutes later. This prevents two customers from reserving the same seat on the same flight.

| Outcome | Backend action |
|---------|----------------|
| Payment succeeds while the hold is active | Recheck the hold. In one transaction, update the booking to `CONFIRMED` and the seat to `BOOKED` and issue the e-ticket. Then record the simulated confirmation. |
| Payment fails while the hold is active | Mark the pending booking as `CANCELLED` and release its seat. |
| The hold expires before confirmation | Mark the pending booking as `EXPIRED` and release its seat. A late payment result cannot confirm the expired booking, and a payment that succeeded is marked as `REFUNDED`. |

FR-07 covers seat selection and booking creation. FR-08 covers the 10-minute hold that prevents double booking. See [Requirements](requirements.md).

### 3. Simulated payments and notifications

The backend calls the Payment Service and Notification Service as internal modules. Payment processing, refunds, and confirmation messages are simulated within the application. The confirmation is recorded after the booking is confirmed, so an error in it cannot undo a confirmed booking.

### 4. Role-based access

The Backend API checks the user's role before allowing a protected operation.

| Role | Permissions |
|------|-------------|
| Customer | Registers through the public interface, searches flights, selects seats, pays for bookings, and views or cancels their own eligible bookings. |
| Airline Administrator | Manages flights, airports, and aircraft. |
| System Manager | Creates and configures airline administrator accounts. Views all users and bookings, without changing them. |

Public registration creates customer accounts only.

FR-02 assigns administrator account creation to the System Manager. NFR-04 restricts flight, airport, and aircraft management to authorized airline administrators. See [Requirements](requirements.md).

### 5. Cancellations and refunds

A customer can cancel a confirmed booking before departure. The backend cancels the booking, releases the seat, and records the refund amount. A cancellation at least 14 days before departure receives a 50% refund. A cancellation less than 14 days before departure receives no refund. All these changes are saved in one transaction. See the [booking management specification](booking_management_specification.md).

### 6. Responsive pages

All pages use one HTML document and one style sheet (NFR-03). The layout depends only on the width of the window.

| Window width | Layout |
|---|---|
| 360 px to 720 px | The fields of the search, the parts of a flight result, and the fields of the flight form are placed below each other. Tables are displayed as a list of records. |
| 721 px to 1100 px | The filters are placed above the flight results, and the price summary is placed below the seat map. Tables are still displayed as a list of records. |
| More than 1100 px | The filters and the price summary are placed beside the content. Tables use columns. The content has a maximum width of 1280 px and is centered. |

The pages use the Inter font from Google Fonts when the internet is available, and a system font otherwise. The search page uses `src/web/hero.svg`, an original drawing.

Long names, cities, and email addresses can break into several lines, so they do not make a page wider than the window.

### 7. Deployment in two containers

The application can run without Docker, and the backend then also serves the pages. With Docker Compose, nginx serves the pages in one container and the backend runs in another. The browser reaches only nginx, which passes the requests under `/api` to the backend. Both use the same address, so the session cookie works without changes in the code. The database file is in a volume, so it is kept when a container is replaced. See the [deployment diagram](../uml/deployment_diagram.md).

### 8. Online deployment

The application is online on alwaysdata and on the free plan of Render. Both run it as one web service without Docker. The backend serves the pages and the API, and the hosting service adds HTTPS, so the session cookie is sent only over HTTPS (`SECURE_COOKIES=1`). alwaysdata keeps the database file in the folder of the account. The free plan of Render does not keep files, so `src/prepare_server.py` creates the first accounts and the sample flights at every start. This is suitable for a demonstration, but a real system needs persistent storage. See the [deployment guide](deployment_guide.md).

## Diagrams

- [C4 System Context Diagram](../uml/c4_context.md)
- [C4 Container Diagram](../uml/c4_container.md)
- [Component Diagram](../uml/component_diagram.md)
- [Deployment Diagram](../uml/deployment_diagram.md)
- [Use Case Diagram](../uml/use_case_diagram.md)
- [Use Case Descriptions](../uml/use_case_description.md)
- [Class Diagram](../uml/class_diagram.md)
- [Booking Activity Diagram](../uml/activity_booking.md)
- [Booking Sequence Diagram](../uml/sequence_booking.md)
- [Cancellation Sequence Diagram](../uml/sequence_cancellation.md)
- [Flight Management Sequence Diagram](../uml/sequence_flight_management.md)
- [System Management Sequence Diagram](../uml/sequence_system_management.md)
- [Booking State Diagram](../uml/state_booking.md)
- [Entity Relationship Diagram](../uml/erd.md)
