# Demonstration Guide - Flight Booking System (Group 17)

This guide lists the steps that show all functions of v1.0.0 in less than 5 minutes. It is used for the demonstration video and the final presentation.

## 1. Preparation

Use a new database, so that the flights and the seats are the same every time:

1. Install the requirements with `pip install -r requirements.txt`.
2. Rename or move an old `flight_booking.db` file.
3. Run `python -m src.setup_manager` and enter the name, email, and password of the System Manager.
4. Run `python -m src.load_sample_data`.
5. Run `uvicorn --factory src.main:create_app` and open http://127.0.0.1:8000.

The steps also work on the [online version](https://flightbookinggp17.alwaysdata.net), where the accounts and the sample flights are already created. Start then at 0:30, and show at the end how the System Manager creates an administrator. Users and bookings of earlier visits stay in its database, so sign up with new email addresses. If it is not available, use the [second copy](https://flight-booking-gp17.onrender.com) and open it a few minutes earlier, because its first visit can take one minute. See the [deployment guide](deployment_guide.md).

Use test names and passwords only. The sample flights leave a number of days after the import, so import them on the day of the demonstration.

## 2. Steps

| Time | Role | Step | Requirements |
|---|---|---|---|
| 0:00 | System Manager | Log in, create an administrator account, and log out. | FR-02, FR-03, NFR-01 |
| 0:30 | Administrator | Log in and show the airports and aircraft. Add one airport, edit it, and delete it. | FR-03, FR-16, NFR-04 |
| 1:00 | Administrator | Import the airline flights. Six are imported and two are rejected with a reason. Edit the price of one flight, and log out. | FR-15 |
| 1:30 | Customer | Sign up and log in. | FR-01, FR-03 |
| 1:50 | Customer | Show the list of all flights. Search from Amman to Aqaba, 20 days from today. Set a maximum price and sort the results. | FR-04, FR-05, NFR-02 |
| 2:15 | Customer | View the seats, select one, and book it. Show the 10-minute countdown. | FR-06, FR-07, FR-08 |
| 2:35 | Customer | Select **Simulate a failed payment**. The booking is cancelled and the seat is released. | FR-09 |
| 2:50 | Customer | Book the seat again and select **Pay**. Show the e-ticket. | FR-09, FR-10 |
| 3:10 | Second customer | In another browser, sign up and open the same flight. The seat is shown as booked. | FR-08 |
| 3:30 | Customer | Open My Bookings and show the status and the booking confirmation. | FR-11, FR-14 |
| 3:50 | Customer | Cancel the booking. The flight leaves in 20 days, so the refund is 50%. | FR-12, FR-13 |
| 4:05 | System Manager | Log in, open Users and Bookings, and show the new customer and the cancelled booking. Point out that no password is displayed. | FR-17 |
| 4:20 | Customer | Show the search and the seat map at a width of 360 px with the device toolbar of the browser. | NFR-03 |
| 4:35 | Team | Show the result of `python -m pytest`. | All |

To show a refund of zero, book the flight from Amman to Dubai, 7 days from today, and cancel it.

## 3. Before Recording

- Practice the steps once with a timer. The video must be shorter than 5 minutes.
- Run the tests before recording, because the complete test run takes about two minutes. Show the finished result.
- Do not show personal email addresses, passwords, or other browser tabs.
