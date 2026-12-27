# Demonstration Guide - Flight Booking System (Group 17)

This guide lists the steps that show all functions of v1.0.0 in less than 5 minutes. It is used for the demonstration video and the final presentation.

## 1. Preparation

Use a new database, so that the flights and the seats are the same every time:

1. Install the requirements with `pip install -r requirements.txt`.
2. Rename or move an old `flight_booking.db` file.
3. Run `python -m src.setup_manager` and enter the name, email, and password of the System Manager.
4. Run `python -m src.load_sample_data`.
5. Run `uvicorn --factory src.main:create_app` and open http://127.0.0.1:8000.

Use test names and passwords only. The sample flights leave a number of days after the import, so import them on the day of the demonstration.
