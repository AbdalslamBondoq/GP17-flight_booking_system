# Flight Booking System - Group 17

## 1. Group Information

| Item | Details |
|---|---|
| Group number | 17 |
| Case study | Flight Booking System |
| Course | Software Engineering (CS13477), Fall 2026 |
| Instructor | Dr. Samer El Kababji |

| Student name | Student ID | GitHub account |
|---|---|---|
| Abdullah Jaber | 20230748 | [@abdjaber](https://github.com/abdjaber) |
| Ahmad Ababneh | 20230161 | [@ahmadababneh8256-ux](https://github.com/ahmadababneh8256-ux) |
| Abdusalam Bondoq | 20230948 | [@AbdalslamBondoq](https://github.com/AbdalslamBondoq) |

## 2. Project Overview

**System purpose.** A web application in which customers search for flights, select seats, pay through a simulated payment service, and manage or cancel their bookings. Airline administrators manage flights, airports, and aircraft. A System Manager creates administrator accounts. A 10-minute seat hold prevents two customers from booking the same seat.

**Expected final outcome.** A functional web application with flight search, seat selection and booking, simulated payment, e-ticket and booking confirmation, booking management and cancellation with refunds, and flight administration.

**Online version.** https://flightbookinggp17.alwaysdata.net, and a second copy at https://flight-booking-gp17.onrender.com. The first visit to the second copy can take about one minute. See the [deployment guide](docs/deployment_guide.md).

**Main technology and tools.** Python with FastAPI (backend), HTML/CSS/JavaScript (frontend), SQLite (database), pytest (testing), Mermaid (diagrams), Claude Code (Agentic AI implementation), GitHub (version control and pull requests).

## 3. Architecture and Diagrams

| Diagram | Description |
|---|---|
| [C4 System Context](uml/c4_context.md) | The system as a black box with the Customer, Airline Administrator, System Manager, and the external Airline Flight Data System (simulated). |
| [C4 Container](uml/c4_container.md) | Web application, Backend API, and SQLite database and how they communicate. |
| [Component Diagram](uml/component_diagram.md) | Components inside the web application and the Backend API. |
| [Deployment Diagram](uml/deployment_diagram.md) | Client device and application server on which the system runs, and the external Airline Flight Data System (simulated). |
| [Use Case Diagram](uml/use_case_diagram.md) | Actors, use cases, and include/extend relationships. |
| [Use Case Descriptions](uml/use_case_description.md) | Preconditions, main flows, and alternative flows of each use case. |
| [Class Diagram](uml/class_diagram.md) | Main domain classes, attributes, operations, and relationships. |
| [Booking Sequence Diagram](uml/sequence_booking.md) | Seat hold, simulated payment, confirmation, and hold expiry. |
| [Cancellation Sequence Diagram](uml/sequence_cancellation.md) | Viewing bookings, cancellation, and refund calculation. |
| [Flight Management Sequence Diagram](uml/sequence_flight_management.md) | How the airline administrator adds and imports flights. |
| [System Management Sequence Diagram](uml/sequence_system_management.md) | How the System Manager creates administrators and views the users and bookings. |
| [Booking Activity Diagram](uml/activity_booking.md) | Customer booking workflow and alternative payment outcomes. |
| [Booking State Diagram](uml/state_booking.md) | Booking lifecycle: Pending, Confirmed, Cancelled, Expired, Completed. |
| [Entity Relationship Diagram](uml/erd.md) | Database tables, keys, and relationships. |

The architecture is explained in [docs/architecture.md](docs/architecture.md).

## 4. Repository Structure

| Folder | Contents |
|---|---|
| `docs/` | Project description, requirements, incremental plan, architecture, AI development log, traceability matrix, and testing |
| `uml/` | Editable Mermaid diagram sources; `uml/rendered/` holds exported images |
| `src/` | Application source code produced through the Agentic AI workflow. [src/README.md](src/README.md) explains how to run it. |
| `tests/` | Unit, integration, and system tests |
| `prompts/` | Markdown records of the tasks and prompts given to the coding agent |
| `data/` | Small sample or seed data |
| `config/` | Configuration files |
| `docker/` | Files of the two containers. `compose.yaml` runs them together (optional). |

## 5. Incremental Development

| Version | Capability introduced | Status |
|---|---|---|
| v0.1.0-design / v0.1.0 | User accounts, authentication, administrator account creation | Implemented, tested, and reviewed |
| v0.2.0-design / v0.2.0 | Flight, airport, and aircraft administration | Implemented, tested, and reviewed |
| v0.3.0-design / v0.3.0 | Flight search, filtering, and sorting | Implemented, tested, and reviewed |
| v0.4.0-design / v0.4.0 | Seat availability, pending bookings, and 10-minute seat holds | Implemented, tested, and reviewed |
| v0.5.0-design / v0.5.0 | Simulated payment, booking confirmation, and e-tickets | Implemented, tested, and reviewed |
| v0.6.0-design / v0.6.0 | My Bookings, cancellation, refunds, and confirmation notifications | Implemented, tested, and reviewed |
| v1.0.0 | Final integrated release, responsive pages, and complete workflow tests | Implemented, tested, and reviewed |
| v1.0.1 | Documentation update of the prompt records. The application code does not change. | Released |
| v1.0.2 | README update: version table and commit counts. The application code does not change. | Released |

Details are in [docs/incremental_development_plan.md](docs/incremental_development_plan.md).

## 6. Contributions

| Team member | Main responsibility | Commits |
|---|---|---|
| Abdullah Jaber | Project description, requirement IDs, component and deployment diagrams, traceability matrix, use case descriptions; user accounts (v0.1.0), seat booking (v0.4.0), and the final release (v1.0.0) | 238 |
| Ahmad Ababneh | State, class, ER, activity, and sequence diagrams; design consistency reviews; flight administration (v0.2.0), payment (v0.5.0), deployment with Docker, and the lists of users and bookings (v1.0.0) | 226 |
| Abdusalam Bondoq | Repository setup, initial requirements, C4 diagrams, incremental plan; flight search (v0.3.0) and booking management (v0.6.0), online deployment, and the check of the page design (v1.0.0) | 237 |

Commit counts are the commits on the `main` branch, including merge commits, as of 31 December 2026, including the pull requests of v1.0.0, v1.0.1, and v1.0.2. They are taken from `git shortlog -sne main`, with each member's GitHub account and local Git names added together, and are updated at each tagged release. Commit count alone does not measure the quality of a contribution.
