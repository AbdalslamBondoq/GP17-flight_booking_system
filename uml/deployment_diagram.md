# Deployment Diagram - Flight Booking System

## 1. Overview

This document describes the physical deployment architecture of the Flight Booking System, including the hardware nodes, software components, and communication between them.

The system is deployed on two nodes: the client device and the application server, which also stores the SQLite database file. The backend also reads flight schedules from the external Airline Flight Data System, which is simulated in this project.

## 2. Deployment Diagram

```mermaid
flowchart TB
    subgraph Client["Client Device"]
        Browser["Web Browser"]
        UI["Flight Booking Web Interface<br/>HTML, CSS, JavaScript"]
        Browser --> UI
    end

    subgraph Server["Application Server"]
        FastAPI["FastAPI Backend Application<br/>API Routes"]

        Auth["Authentication"]
        Access["Role-Based Access Control"]
        Accounts["Admin Account Management"]
        Records["User and Booking Records"]
        Search["Flight Search"]
        FlightAdmin["Flight Management"]
        Import["Airline Data Import"]
        Booking["Booking Management"]
        Seats["Seat Availability and Holding"]
        Expiry["Seat Hold Expiry<br/>(background task)"]
        Cancellation["Cancellation and Refund Calculation"]
        Payment["Simulated Payment Processing"]
        Ticket["E-ticket Generation"]
        Notification["Simulated Booking Confirmation"]

        FastAPI --> Auth
        FastAPI --> Access
        FastAPI --> Search
        Access --> Accounts
        Access --> Records
        Access --> FlightAdmin
        Access --> Booking
        FlightAdmin --> Import
        Expiry --> Booking
        Booking --> Seats
        Booking --> Payment
        Booking --> Ticket
        Booking --> Notification
        Booking --> Cancellation
        Cancellation --> Payment
        Cancellation --> Seats

        DB[("SQLite database file<br/>flight_booking.db")]
    end

    Airline["«External System»<br/>Airline Flight Data System<br/>(simulated by a JSON file)"]

    UI <-->|HTTPS Requests and Responses| FastAPI
    FastAPI <-->|SQL queries through the Python SQLite driver| DB
    Import -->|Requests flight schedules and prices| Airline
```

Rendered image: [deployment_diagram.png](rendered/deployment_diagram.png)

### Deployment with Docker

The application server can also run the system in two containers. The web pages and the backend are then separate, and the browser reaches only the frontend container. The backend components are the same as in the diagram above.

```mermaid
flowchart LR
    subgraph Client["Client Device"]
        Browser["Web Browser"]
    end

    subgraph Server["Application Server with Docker"]
        subgraph Front["Frontend Container"]
            Nginx["nginx<br/>Web pages: HTML, CSS, JavaScript"]
        end
        subgraph Back["Backend Container"]
            API["FastAPI Backend Application"]
            Airline["Simulated airline data<br/>(JSON file)"]
        end
        Volume[("Volume: database<br/>flight_booking.db")]
    end

    Browser <-->|"HTTP or HTTPS, port 8080"| Nginx
    Nginx <-->|"/api requests, internal network, port 8000"| API
    API -->|"Reads flight schedules"| Airline
    API <-->|"SQL queries"| Volume
```

Rendered image: [deployment_docker.png](rendered/deployment_docker.png)

The files are `compose.yaml` and the folder `docker/`. The commands are in [src/README.md](../src/README.md).

### Online Deployment on Render

The online version uses one web service. Render provides HTTPS and forwards the requests to the backend, which also serves the web pages.

```mermaid
flowchart LR
    subgraph Client["Client Device"]
        Browser["Web Browser"]
    end

    GitHub["GitHub Repository<br/>branch main"]

    subgraph Render["Render, free plan (Frankfurt)"]
        Proxy["HTTPS address<br/>flight-booking-gp17.onrender.com"]
        subgraph Service["Web Service"]
            Prepare["prepare_server.py<br/>accounts and sample flights"]
            API["FastAPI Backend Application<br/>and web pages"]
            DB[("SQLite file<br/>deleted at every restart")]
        end
    end

    Browser <-->|HTTPS| Proxy
    Proxy <-->|HTTP| API
    GitHub -->|"Manual deploy"| Service
    Prepare -->|"Runs before the backend starts"| DB
    API <-->|"SQL queries"| DB
```

Rendered image: [deployment_render.png](rendered/deployment_render.png)

The settings and the limits are in the [deployment guide](../docs/deployment_guide.md).

### Online Deployment on alwaysdata

This is the main online version. It also uses one web service, and the database file is kept in the folder of the account.

```mermaid
flowchart LR
    subgraph Client["Client Device"]
        Browser["Web Browser"]
    end

    subgraph Host["alwaysdata"]
        Proxy["HTTPS address<br/>flightbookinggp17.alwaysdata.net"]
        subgraph Site["Site of the type User program"]
            Prepare["prepare_server.py<br/>accounts and sample flights"]
            API["FastAPI Backend Application<br/>and web pages"]
        end
        DB[("SQLite file<br/>in the folder of the account")]
    end

    Browser <-->|HTTPS| Proxy
    Proxy <-->|HTTP| API
    Prepare -->|"Runs before the backend starts"| DB
    API <-->|"SQL queries"| DB
```

Rendered image: [deployment_alwaysdata.png](rendered/deployment_alwaysdata.png)

## 3. Deployment Nodes

| Node | Description |
|---|---|
| Client Device | The user's computer or mobile device used to access the system. |
| Web Browser | Runs the web application interface. |
| Web Interface | Built using HTML, CSS, and JavaScript. |
| Application Server | Hosts and runs the Python FastAPI backend. |
| FastAPI Backend | Handles requests, business logic, authentication, and communication with the database. |
| Airline Flight Data System | An external system of the airline companies. In this project it is simulated by the file `data/airline_schedules.json` on the application server, so it does not need its own node. |
| SQLite database file | A single database file stored on the application server and accessed by the backend. Stores users, airports, aircraft, flights, seats, bookings, payments, tickets, and notifications. |

## 4. Software Components

The modules below are the components of the [Component Diagram](component_diagram.md), all deployed inside the FastAPI backend on the application server.

- **Authentication:** Registers customers, hashes passwords, validates login credentials, and ends user sessions on logout.
- **Role-Based Access Control:** Checks the authenticated user's role before allowing a protected operation.
- **Admin Account Management:** Allows the System Manager to create and configure administrator accounts.
- **User and Booking Records:** Shows the System Manager read-only lists of all users and bookings.
- **Flight Search:** Finds flights by origin, destination, and date, and supports filtering and sorting by price and time.
- **Flight Management:** Allows airline administrators to manage flights, schedules, airports, and aircraft.
- **Airline Data Import:** Reads flight schedules and prices from the simulated Airline Flight Data System and passes them to Flight Management.
- **Booking Management:** Creates pending bookings, retrieves the customer's own bookings, and coordinates payment, confirmation, ticket issuance, and cancellation.
- **Seat Availability and Holding:** Displays seat availability, manages 10-minute holds, and releases seats when a hold expires or a booking is cancelled.
- **Seat Hold Expiry:** Runs in the background and expires overdue holds every 30 seconds.
- **Cancellation and Refund Calculation:** Checks booking ownership and cancellation eligibility, calculates the refund, and coordinates seat release.
- **Simulated Payment Processing:** Produces a simulated payment result, records the transaction, and processes eligible simulated refunds.
- **E-ticket Generation:** Generates a unique e-ticket for a confirmed booking and stores it in the database.
- **Simulated Booking Confirmation:** Records a confirmation message after the booking is confirmed.

## 5. Communication Between Nodes

1. The customer accesses the system through a web browser.
2. The web interface sends requests to the FastAPI backend through HTTPS.
3. The backend processes requests and applies the required business rules.
4. The backend communicates with the SQLite database to retrieve or update information.
5. The Simulated Payment Processing component processes payment requests internally.
6. The Simulated Booking Confirmation component records the booking confirmation.
7. When an airline administrator starts an import, the Airline Data Import component requests flight schedules from the simulated Airline Flight Data System.
8. The backend returns the appropriate response to the web interface.

## 6. Deployment Considerations

- The system uses a layered (three-tier) logical architecture deployed on two nodes.
- The frontend communicates with the backend through HTTPS in the deployment environment.
- HTTP may be used during local development.
- The frontend does not access the database directly.
- The backend is responsible for all business logic and database access.
- SQLite stores the system's persistent data in a single file on the application server. SQLite is an embedded database, so it does not run on a separate database server.
- Passwords must be stored as secure hashes.
- Seat reservations expire automatically after 10 minutes if payment is not completed.
- Payment and notification services are simulated internal modules.
- The airline system is simulated. A real airline service would run outside the application server and would be reached through HTTPS.
- No real external payment gateway or email service is required.

## 7. Related Documents

- `architecture.md`
- `project_description.md`
- `requirements.md`
- `component_diagram.md`
- `sequence_booking.md`
- `class_diagram.md`
- `erd.md`
