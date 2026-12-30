# Testing - Flight Booking System (Group 17)

This document describes how the system is tested and records the test results for each working version. The tests are generated, run, and maintained through the Agentic AI workflow. The team reviews each test, classifies it, and links it to its requirements in the [Traceability Matrix](traceability_matrix.md).

## 1. Test Levels

| Level | What it verifies | Location |
|---|---|---|
| Unit | One function or class in isolation, such as refund calculation or password hashing | `tests/unit/` |
| Component | One module through its public interface, such as the seat hold component | `tests/component/` |
| Integration | API endpoints working with the database, such as creating a pending booking | `tests/integration/` |
| System / end-to-end | A complete user workflow through the running application | `tests/system/` |

## 2. Tools

- `pytest` runs all automated tests.
- FastAPI's test client sends requests to the Backend API in integration tests.
- Each test run uses a fresh SQLite test database with synthetic seed data.
- Playwright opens the application in Google Chrome for system tests. These tests are skipped when Playwright or Chrome is not installed.

## 3. Key Test Scenarios

| Scenario | Requirements | Level | Version |
|---|---|---|---|
| Register a customer; reject a duplicate email | FR-01 | Integration | v0.1.0 |
| Only the System Manager can create administrator accounts | FR-02, NFR-04 | Integration | v0.1.0 |
| Log in with valid and invalid credentials; log out | FR-03 | Integration | v0.1.0 |
| Stored passwords are hashes, not plain text | NFR-01 | Unit | v0.1.0 |
| Admin adds, edits, and deletes flights, airports, and aircraft; other roles are rejected | FR-15, FR-16, NFR-04 | Integration | v0.2.0 |
| Adding a flight creates one available seat for each place in the aircraft capacity | FR-15 | Component | v0.2.0 |
| Reject deleting an airport or aircraft that a flight uses | FR-16 | Integration | v0.2.0 |
| Import flights from the simulated airline system; reject unknown airports or aircraft, invalid details, and flights that already exist | FR-15 | Integration | v0.2.0 |
| Search by origin, destination, and date; show a message when no flight matches | FR-04 | Integration | v0.3.0 |
| Leave out cancelled and departed flights; count only available seats | FR-04 | Component | v0.3.0 |
| Reject the same origin and destination, and a date in the past | FR-04 | Integration | v0.3.0 |
| Filter by maximum price and departure time; sort by time and price | FR-05 | Integration | v0.3.0 |
| Search responds within 3 seconds on the documented test data | NFR-02 | System | v0.3.0 |
| Show every seat of a flight with its current status | FR-06 | Integration | v0.4.0 |
| Book an available seat: the booking is PENDING, the seat is HELD, and the hold ends 10 minutes later | FR-07, FR-08 | Integration | v0.4.0 |
| Reject a held or booked seat, a seat of another flight, and a cancelled or departed flight | FR-07 | Component | v0.4.0 |
| Reject a fifth pending booking by the same customer on one flight | FR-07 | Component | v0.4.0 |
| Only a logged-in customer can view seats and create a booking | FR-06, FR-07 | Integration | v0.4.0 |
| Reject deleting a flight that has a booking, or changing its aircraft | FR-15 | Component | v0.4.0 |
| Two simultaneous requests for the same seat: only one obtains the hold | FR-07, FR-08 | Integration | v0.4.0 |
| An expired 10-minute hold releases the seat and expires the booking | FR-08 | Component | v0.4.0 |
| Successful payment confirms the booking, books the seat, and issues an e-ticket with a unique number | FR-09, FR-10 | Integration | v0.5.0 |
| Failed payment cancels the booking, releases the seat, and issues no e-ticket | FR-09, FR-10 | Integration | v0.5.0 |
| A hold that ends before or during payment expires the booking; a late successful payment is refunded and issues no e-ticket | FR-09, FR-10 | Component | v0.5.0 |
| Reject a payment for a cancelled or departed flight | FR-09 | Component | v0.5.0 |
| Reject a second payment for the same booking, including two simultaneous requests | FR-09 | Integration | v0.5.0 |
| A customer cannot pay for or view the e-ticket of another customer's booking | FR-09, FR-10 | Integration | v0.5.0 |
| Refund is 50% at 14 or more days before departure and zero otherwise, including exactly 14 days | FR-13 | Unit | v0.6.0 |
| A customer sees only their own bookings, the newest first, and can cancel an eligible one | FR-11, FR-12 | Integration | v0.6.0 |
| Cancelling a confirmed booking releases the seat, records the refund, and hides the e-ticket | FR-12, FR-13 | Component | v0.6.0 |
| Reject cancelling a pending, cancelled, expired, or completed booking, and a booking of another customer | FR-12 | Component | v0.6.0 |
| A confirmed booking becomes COMPLETED after departure, but not when the airline cancelled the flight | FR-11 | Component | v0.6.0 |
| Two simultaneous cancellations of the same booking: only one is accepted | FR-12, FR-13 | Integration | v0.6.0 |
| A confirmed booking has one notification; a failed payment and an expired booking have none | FR-14 | Component | v0.6.0 |
| An error while recording the notification does not change the confirmed booking | FR-14 | Component | v0.6.0 |
| Sign up, search, book, pay, view the e-ticket, and cancel on a phone and on a desktop | NFR-03 | System | v1.0.0 |
| Every page and dialog fits the window at 360, 768, 1101, and 1920 px, with long names and cities | NFR-03 | System | v1.0.0 |
| The three roles use a new installation together, from the first administrator account to a booked seat | FR-01 to FR-10, FR-15, FR-16 | System | v1.0.0 |
| List all flights in pages of six, and search without a route or a date | FR-04 | Component, integration, system | v1.0.0 |
| The price slider, the status filters, and the pages of flights show the correct records | FR-05, FR-11, FR-15 | System | v1.0.0 |
| An ended session returns the user to the login page | FR-03 | System | v1.0.0 |
| Every endpoint needs a login, except registration, login, and logout, and belongs to one role | FR-03, NFR-04 | Integration | v1.0.0 |
| The System Manager sees all users and bookings, without password hashes; other roles are rejected | FR-17 | Integration | v1.0.0 |
| The setup creates one System Manager, names invalid answers, and can load the sample data again | FR-02, FR-16, NFR-01 | Component | v1.0.0 |
| An online server creates its accounts and flights at the start, and stops when a password is missing | FR-02, FR-15 | Component | v1.0.0 |
| The files of the containers open only the frontend to the outside | Deployment | Unit | v1.0.0 |
| A customer books and pays with the keyboard only | FR-07, FR-09, FR-10 | System | v1.0.0 |
| All text of the printed e-ticket can be read on white paper | FR-10 | System | v1.0.0 |
| The System Manager refreshes, filters, and opens the next page of the users and bookings | FR-17 | System | v1.0.0 |
| An unknown address shows a page with a link to the first page, also in the nginx container | Usability | Unit, system | v1.0.0 |
| A failed check of the seat holds does not stop the background task | FR-08 | Component | v1.0.0 |

## 4. Results by Version

| Version | Tests run | Passed | Failed | Notes |
|---|---|---|---|---|
| v0.1.0 | 22 | 22 | 0 | 4 unit, 4 component, 14 integration. The pages were also checked in Chrome at 1920 px and 360 px. |
| v0.2.0 | 52 | 52 | 0 | 4 unit, 10 component, 38 integration, including the 22 tests of v0.1.0. The administration pages were also checked in Chrome at widths from 360 px to 1920 px. |
| v0.3.0 | 75 | 75 | 0 | 4 unit, 20 component, 50 integration, 1 system, including the 52 tests of v0.2.0. In the system test, 1,000 flights with 150 seats each, all on one route and date, were displayed in Chrome 0.3 seconds after submitting the search (NFR-02). The search page was also checked at widths from 360 px to 1920 px. |
| v0.4.0 | 97 | 97 | 0 | 4 unit, 33 component, 58 integration, 2 system, including the 75 tests of v0.3.0. One integration test sends two simultaneous requests for the same seat four times, and only one request obtains the hold each time. The seat map and booking pages were also checked in Chrome at 360 px and 1280 px. |
| v0.5.0 | 125 | 125 | 0 | 5 unit, 47 component, 68 integration, 5 system, including the 97 tests of v0.4.0. One integration test sends two simultaneous payments for the same booking four times, and only one is accepted each time. The payment and e-ticket pages were also checked in Chrome at 360 px and 1280 px. |
| v0.6.0 | 168 | 168 | 0 | 11 unit, 67 component, 80 integration, 10 system, including the 125 tests of v0.5.0. The refund is tested exactly 14 days before departure and one second on each side. One integration test sends two simultaneous cancellations for the same booking four times, and only one is accepted each time. The My Bookings page was also checked in Chrome at 360 px and 1280 px. |
| v1.0.0 | 232 | 232 | 0 | 16 unit, 78 component, 89 integration, 49 system, including the 168 tests of v0.6.0. The first check of all pages with long names and cities found search results and a flights table wider than the window, and broken button texts in the administrators table. These problems were corrected. The new system tests fail with the earlier pages and pass with the corrected ones. All tests were run again after the new page design, the change of the search, and the lists of users and bookings. The new lists were also checked in Chrome at widths from 360 px to 1920 px. A later check of the new design found two problems: the printed e-ticket had pale text on white paper, and the keyboard position was lost when a booking step opened. Both were corrected and have their own system tests. The new page design was tested after each of its three parts. The first run found buttons 1.5 px higher than one line of text, because the new font has a larger line height. The line height of the buttons was set, and the test was not changed. |

GitHub runs all tests for every pull request (`.github/workflows/tests.yml`).

For each working version, record the `pytest` summary, explain any failure and how it was fixed, and link the pull request.
