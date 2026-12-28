# Sequence Diagram - Manage Flights (UC-15)

## 1. Overview

This sequence diagram shows how an airline administrator adds a flight and imports flights from the simulated airline system (FR-15, NFR-04). The participants are the components of the [Component Diagram](component_diagram.md).

## 2. Sequence Diagram

```mermaid
sequenceDiagram
    actor A as Airline Administrator
    participant UI as Flight Administration Interface
    participant API as API Routes
    participant AC as Role-Based Access Control
    participant FM as Flight Management
    participant IM as Airline Data Import
    participant AS as Airline Flight Data System (simulated)
    participant D as SQLite Database

    Note over A,D: Add a flight
    A->>UI: Enter the flight details and save
    UI->>API: POST /flights
    API->>AC: Check the session and the role
    AC->>D: Read the user of the session
    D-->>AC: User

    alt The user is an airline administrator
        AC-->>API: Allowed
        API->>FM: Create flight
        FM->>FM: Check the route and the times
        FM->>D: Begin transaction, save the flight, and create one seat for each place in the aircraft
        alt The details are valid
            D-->>FM: Flight and seats saved, commit
            FM-->>API: Flight
            API-->>UI: 201 and the flight
            UI-->>A: Display the flight in the list
        else Invalid route or times, or the flight already exists
            FM->>D: Undo all changes
            FM-->>API: Reason
            API-->>UI: Reason
            UI-->>A: Display the reason
        end
    else No session or another role
        AC-->>API: 401 or 403
        API-->>UI: Refused
        UI-->>A: Display the login page or a message
    end

    Note over A,D: Import flights from the airline
    A->>UI: Select Import from airline
    UI->>API: POST /flights/import
    API->>AC: Check the session and the role
    AC-->>API: Allowed
    API->>IM: Import flights
    IM->>AS: Request flight schedules and prices
    AS-->>IM: Schedules
    IM->>FM: Read the known airports and aircraft
    FM-->>IM: Airports and aircraft
    loop Each schedule
        alt The airports and the aircraft are known, and the values are valid
            IM->>FM: Create flight
            FM->>D: Save the flight and its seats
        else Unknown record, invalid value, or existing flight
            IM->>IM: Add the flight to the rejected list with its reason
        end
    end
    IM-->>API: Number of imported flights and the rejected flights
    API-->>UI: Result
    UI-->>A: Display the result and the reasons
```

Rendered image: [sequence_flight_management.png](rendered/sequence_flight_management.png)

## 3. Main Process Description

| Step | Description |
|---|---|
| 1. Check Access | Every request is checked again in the backend. Only an airline administrator can manage flights. |
| 2. Validate | The origin and the destination must be different, and the arrival must be after the departure. The same flight number and departure time cannot be used twice. |
| 3. Create Seats | The flight and its seats are saved in one transaction, so a flight without seats cannot exist. |
| 4. Import | The import uses the same rules as a manually added flight. One rejected flight does not stop the others. |
| 5. Report | The page shows how many flights were imported, and the reason for each rejected flight. |
