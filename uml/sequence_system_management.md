# Sequence Diagram - System Management (UC-18, UC-20)

## 1. Overview

This sequence diagram shows how the System Manager creates an administrator account and views the users and bookings (FR-02, FR-17, NFR-01). The participants are the components of the [Component Diagram](component_diagram.md).

## 2. Sequence Diagram

```mermaid
sequenceDiagram
    actor M as System Manager
    participant UI as System Management Interface
    participant API as API Routes
    participant AC as Role-Based Access Control
    participant AM as Admin Account Management
    participant RE as User and Booking Records
    participant D as SQLite Database

    Note over M,D: Create an administrator account
    M->>UI: Enter the name, email, and password
    UI->>API: POST /admins
    API->>AC: Check the session and the role
    AC->>D: Read the user of the session
    D-->>AC: User

    alt The user is the System Manager
        AC-->>API: Allowed
        API->>AM: Create administrator
        AM->>AM: Hash the password
        AM->>D: Save the account with the role ADMIN
        alt The email is new
            D-->>AM: Account saved
            AM-->>API: Account
            API-->>UI: 201 and the account without the password
            UI-->>M: Display the administrator in the list
        else The email is already registered
            D-->>AM: Refused, the email must be unique
            AM-->>API: Email already used
            API-->>UI: 409 and the reason
            UI-->>M: Display the reason
        end
    else No session or another role
        AC-->>API: 401 or 403
        API-->>UI: Refused
        UI-->>M: Display the login page or a message
    end

    Note over M,D: View users and bookings
    M->>UI: Open Users
    UI->>API: GET /records/users
    API->>AC: Check the session and the role
    AC-->>API: Allowed
    API->>RE: List users
    RE->>D: Read all users without the password hashes
    D-->>RE: Users
    RE-->>API: Users, the newest first
    API-->>UI: Users
    UI-->>M: Display the users

    M->>UI: Open Bookings
    UI->>API: GET /records/bookings
    API->>AC: Check the session and the role
    AC-->>API: Allowed
    API->>RE: List bookings
    RE->>D: Expire ended holds and complete the bookings of departed flights
    RE->>D: Read all bookings
    D-->>RE: Bookings
    RE-->>API: Bookings, the newest first
    API-->>UI: Bookings
    UI-->>M: Display the bookings
```

Rendered image: [sequence_system_management.png](rendered/sequence_system_management.png)

## 3. Main Process Description

| Step | Description |
|---|---|
| 1. Check Access | Every request is checked again in the backend. Only the System Manager can create administrators and open the lists. |
| 2. Hash the Password | Only the hash of the password is saved. The answer never contains the password or its hash. |
| 3. Save the Account | The role is fixed to administrator in the backend. The database refuses an email that already exists. |
| 4. View Users and Bookings | The lists are read-only. The statuses of the bookings are updated before they are displayed. |
