# Source Code

This folder contains the application source code. The code is produced and maintained through the Agentic AI workflow described in `docs/ai_development_log.md`, and each module is linked to its requirements in `docs/traceability_matrix.md`.

Modules (see `docs/incremental_development_plan.md`):

| Module | Increment | Responsibility |
|---|---|---|
| `auth` | v0.1.0 (implemented) | Registration, login/logout, password hashing, roles, administrator accounts |
| `flights` | v0.2.0 (implemented) | Flight, airport, and aircraft administration, seat creation, and the airline data import |
| `search` | v0.3.0 (implemented) | Flight search, filtering, and sorting |
| `booking` | v0.4.0 (implemented) | Seat availability, pending bookings, 10-minute seat holds, and the background task that ends them |
| `payment` | v0.5.0 (implemented) | Simulated payment, booking confirmation, and e-tickets |
| `bookings_mgmt` | v0.6.0 (implemented) | My Bookings, completed bookings, cancellation, and refunds |
| `notifications` | v0.6.0 (implemented) | Simulated booking confirmations |
| `records` | v1.0.0 (implemented) | Read-only lists of users and bookings for the System Manager |

Shared files: `main.py` starts the application, `database.py` holds the SQLite schema, `setup_manager.py` creates the System Manager account, `load_sample_data.py` adds the demo airports and aircraft, `prepare_server.py` prepares the database of an online server (see the [deployment guide](../docs/deployment_guide.md)), and `web/` holds the pages, which work from 360 px (mobile) to 1920 px (desktop).

## Run the application

Python 3.10 or newer is required. Run these commands from the repository root:

```
pip install -r requirements.txt
python -m src.setup_manager
python -m src.load_sample_data
uvicorn --factory src.main:create_app
```

`python -m src.setup_manager` is needed once and asks for the name, email, and password of the System Manager. `python -m src.load_sample_data` is optional. It adds the airports and aircraft that the sample airline flights use. Then open http://127.0.0.1:8000.

To manage flights, log in as the System Manager, create an administrator account, and log in with that account.

To search for flights, sign up as a customer and log in.

To book a seat, select **View seats** on a flight in the search results, choose an available seat, and select **Book seat**. The seat is held for 10 minutes. To confirm the booking, select **Pay**. To test a failed payment, select **Simulate a failed payment**. A successful payment displays the e-ticket.

To view, pay for, or cancel your bookings, select **My Bookings**. The page also shows the booking confirmations.

| Environment variable | Purpose |
|---|---|
| `FLIGHT_DB` | Path of the database file. The default is `flight_booking.db` in the repository root. |
| `AIRLINE_DATA` | Path of the simulated airline data. The default is `data/airline_schedules.json`. |
| `SECURE_COOKIES` | Set to `1` when the application is served over HTTPS. |
| `MANAGER_PASSWORD`, `ADMIN_PASSWORD` | Passwords of the two accounts that `prepare_server.py` creates on an online server. |

## Run the application with Docker

Docker is optional. It runs the application in two containers on one machine, so Python is not needed. Run these commands from the repository root:

```
docker compose up --build -d
docker compose exec backend python -m src.setup_manager
docker compose exec backend python -m src.load_sample_data
```

Then open http://localhost:8080. The second command is needed once, and the third command is optional.

| Container | Contents |
|---|---|
| `frontend` | nginx with the web pages. It passes the requests under `/api` to the backend. Only this container can be opened from outside. |
| `backend` | The FastAPI application and the SQLite database file, which is in the volume `database`. |

`docker compose down` stops the application and keeps the data. `docker compose down -v` also deletes the data. Set `WEB_PORT` to use another port than 8080, and `SECURE_COOKIES=1` when the application is served over HTTPS.
