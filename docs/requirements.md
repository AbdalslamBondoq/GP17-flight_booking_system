
# Requirements - Flight Booking System (Group 17)

The system scope and users are described in [`project_description.md`](project_description.md).

## 1. Functional Requirements

| ID | Requirement | Description | Actor | Priority |
|---|---|---|---|---|
| FR&#8209;01 | Register | The system shall allow a customer to register a new account. | Customer | Essential |
| FR&#8209;02 | Admin Account Creation | The system shall allow only the System Manager to create and configure administrator accounts. Public administrator registration is not allowed. | System Manager | Essential |
| FR&#8209;03 | Login and Logout | The system shall allow customers, administrators, and the System Manager to log in and log out using their accounts. | Customer, Admin, System Manager | Essential |
| FR&#8209;04 | Search Flights | The system shall allow a customer to search for flights by origin, destination, and date. Each of them is optional, and all available flights are listed when none is given. | Customer | Essential |
| FR&#8209;05 | Filter Results | The system shall allow a customer to filter and sort search results by price and time. | Customer | Recommended |
| FR&#8209;06 | View Seats | The system shall show a customer the available seats of a flight. | Customer | Essential |
| FR&#8209;07 | Book Seat | The system shall allow a logged-in customer to select an available seat on a flight and create a PENDING booking. | Customer | Essential |
| FR&#8209;08 | Prevent Double Booking | When a pending booking is created, the system shall hold the seat for 10 minutes. Only one booking can hold or reserve the same seat on the same flight at a time. If the hold expires before confirmation, the system marks the pending booking as EXPIRED and releases the seat. | System | Essential |
| FR&#8209;09 | Pay | The system shall allow a customer to make a simulated payment for a pending booking. If payment succeeds while the seat hold is active, the system marks the booking as CONFIRMED and the seat as BOOKED. If payment fails while the hold is active, the system marks the booking as CANCELLED and releases the seat. | Customer | Essential |
| FR&#8209;10 | E-ticket | The system shall issue an e-ticket only after successful payment and booking confirmation. | System | Essential |
| FR&#8209;11 | View Bookings | The system shall allow a customer to view their own bookings and the current status of each booking. | Customer | Essential |
| FR&#8209;12 | Cancel Booking | The system shall allow a customer to cancel their own confirmed booking before departure. The system marks the booking as CANCELLED and releases the seat. | Customer | Essential |
| FR&#8209;13 | Refund | The system shall record a refund of 50% of the amount paid for a customer cancellation at least 14 days before departure. For a cancellation less than 14 days before departure, the refund is zero. | System | Essential |
| FR&#8209;14 | Confirmation | After confirming a booking, the system shall record a simulated confirmation notification that the customer can view. | System | Recommended |
| FR&#8209;15 | Manage Flights | The system shall allow an admin to add, edit, and delete flights, and to import flight schedules from the simulated Airline Flight Data System. When a flight is added or imported, the system creates its seats based on the aircraft capacity. | Admin | Essential |
| FR&#8209;16 | Manage Airports and Aircraft | The system shall allow an admin to manage airport and aircraft information. | Admin | Essential |
| FR&#8209;17 | View Users and Bookings | The system shall allow the System Manager to view all user accounts and all bookings. The lists are read-only and never show passwords or password hashes. | System Manager | Recommended |

An **Essential** requirement is needed for the main workflows of the customer or the administrators. A **Recommended** requirement improves the system. All of them are implemented.

## 2. Non-Functional Requirements

| ID | Requirement | Description | Verified by |
|---|---|---|---|
| NFR&#8209;01 | Password Hashing | Passwords must be stored using secure hashing, not as plain text. | Unit and component tests of the stored hashes |
| NFR&#8209;02 | Search Speed | Search results should appear within 3 seconds, measured from submitting the search until the results are displayed, with up to 1,000 flights in the database. | System test that measures the time in the browser |
| NFR&#8209;03 | Responsive UI | All pages are usable at screen widths from 360 px (mobile) to 1920 px (desktop) without horizontal scrolling, and a customer can complete a booking on both a mobile and a desktop browser. | System tests at widths from 360 px to 1920 px |
| NFR&#8209;04 | Admin-only Access | Only authorized administrators can access flight, airport, and aircraft management pages. | Integration tests of the access rules |

## 3. Assumptions

- Flight information is maintained by airline administrators, who enter it or import it from the Airline Flight Data System.
- The Airline Flight Data System is an external system owned by the airline companies. It is simulated with sample data.
- Customers use the application to search for and reserve flights.
- Each flight has defined seats available for reservation.
- Customer accounts are created through the registration process.
- Administrator accounts are created and configured in advance by the System Manager. Public administrator registration is not allowed.
- The System Manager account is created when the system is set up. It cannot be created through public registration.
- Payment is simulated, with no real payment gateway.
- Notifications are simulated and may be printed or saved, not sent as real emails.
- A booking cancelled 14 or more days before departure receives a 50% refund.
- A booking cancelled less than 14 days before departure receives no refund.
- A selected seat is held for 10 minutes. If payment is not completed within that time, the hold expires and the seat is released.

## 4. Constraints

- The application will be developed as a web application.
- The interface must support desktop and mobile browsers.
- Search results should appear within 3 seconds.
- Passwords must be stored using hashing rather than plain text.
- Only authorized airline administrators can manage flights, airports, and aircraft. Only the System Manager can create and configure administrator accounts.
- External payment and notification services will not be integrated. The external airline system is simulated, and no real airline API is called.
- Development will follow the required incremental development approach.
- The project will use an Agentic AI development workflow.

## 5. Platform Requirements

| Part | Required | Recommended |
|---|---|---|
| Client | A current web browser with JavaScript, and a screen width of at least 360 px | Google Chrome, which the system tests use |
| Server | Python 3.10 or newer, and the packages in `requirements.txt` | Docker with Compose, to run the frontend and the backend in separate containers |
| Database | SQLite, which is included in Python | A persistent disk, so that the data is kept after a restart |
| External services | None. The airline system, the payments, and the notifications are simulated. | HTTPS with `SECURE_COOKIES=1` for an online version |

## 6. Requirement ID Convention

- `FR` identifies a Functional Requirement.
- `NFR` identifies a Non-Functional Requirement.
- Each requirement has a unique and stable ID.
- These IDs are used in the architecture, incremental development plan, traceability matrix, and testing documentation.
