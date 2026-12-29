# Deployment Guide - Flight Booking System (Group 17)

The application is online at two addresses. Ahmad deployed both of them.

- https://flightbookinggp17.alwaysdata.net on [alwaysdata](https://www.alwaysdata.com). See section 7.
- https://flight-booking-gp17.onrender.com on the free plan of [Render](https://render.com), deployed on 27 December 2026. See sections 1 to 5.

## 1. How It Works

Render downloads the `main` branch of this public repository, installs the requirements, and starts the application. Render provides the public address and HTTPS. The FastAPI backend serves both the web pages and the API, so one web service is enough. Docker is not used on Render. See the [deployment diagram](../uml/deployment_diagram.md).

## 2. Settings of the Web Service

| Setting | Value |
|---|---|
| Source | Public Git repository, branch `main` |
| Language | Python 3 |
| Region | Frankfurt (EU Central) |
| Build command | `pip install -r requirements.txt` |
| Start command | `python -m src.prepare_server && uvicorn --factory src.main:create_app --host 0.0.0.0 --port $PORT` |
| Plan | Free |

| Environment variable | Value |
|---|---|
| `SECURE_COOKIES` | `1`, because the pages are served over HTTPS |
| `MANAGER_PASSWORD` | Password of `manager@example.com`, with 8 to 128 characters |
| `ADMIN_PASSWORD` | Password of `admin@example.com`, with 8 to 128 characters |

The passwords are entered only in the settings of Render. They are never written in the repository. `src/prepare_server.py` creates the two accounts, the sample airports and aircraft, and the sample flights. The first deployment used a longer start command with the same steps, because this file did not exist yet.

## 3. Update the Online Version

A new commit does not change the online version automatically, because the service uses the public address of the repository.

1. Merge the change into `main`.
2. Open the service in the Render dashboard.
3. Select **Manual Deploy**, and then **Deploy latest commit**.
4. Wait until the status is **Live**, and open the application.

## 4. Limits of the Free Plan

| Limit | Effect | What to do |
|---|---|---|
| The service stops after 15 minutes without visitors. | The first visit then takes about one minute. | Open the application a few minutes before a demonstration. |
| The database file is deleted when the service stops, restarts, or is updated. | New customers and bookings are lost. The two accounts and the sample flights are created again. | Keep the application open during a demonstration. |
| The files of the server cannot be opened. | The database cannot be viewed with an SQLite program. | Log in as the System Manager and open **Users** or **Bookings** (FR-17). |

These limits are acceptable for a demonstration. A real system needs a persistent disk or a separate database server.

## 5. Problems and Solutions

| Problem | Solution |
|---|---|
| The page loads for about one minute. | The service was stopped and is starting. Wait and do not close the page. |
| The deployment fails with `Set ADMIN_PASSWORD to a password with 8 to 128 characters.` | Correct the variable in the settings, and deploy again. The same message exists for `MANAGER_PASSWORD`. |
| An account that existed yesterday cannot log in. | The database was deleted when the service stopped. Sign up again. |
| The new pages are not displayed. | Deploy the latest commit manually, and reload the page. |
| Render is not available. | Run the application on a computer. See [src/README.md](../src/README.md). |

## 6. Other Ways to Run the Application

| Way | Address | Data |
|---|---|---|
| Python on a computer | http://127.0.0.1:8000 | Kept in `flight_booking.db` |
| Docker Compose on a computer | http://localhost:8080 | Kept in the volume `database` |
| Render | https://flight-booking-gp17.onrender.com | Deleted when the service stops |
| alwaysdata | https://flightbookinggp17.alwaysdata.net | Kept in a file in the folder of the account |

## 7. Online Version on alwaysdata

The site has the type **User program**. alwaysdata starts the command below, provides the public address and HTTPS, and forwards the requests to the application. The backend serves both the web pages and the API, as on Render.

| Setting | Value |
|---|---|
| Type | User program |
| Command | `bash -c 'venv/bin/python -m src.prepare_server && exec venv/bin/uvicorn --factory src.main:create_app --host "$IP" --port "$PORT"'` |
| Working directory | `/home/flightbookinggp17/flight-booking` |

- alwaysdata sets `IP` and `PORT`. The requirements are installed in the virtual environment `venv` in the working directory.
- The environment variables have the same names as in section 2. The passwords are entered only in the settings of the site. `SECURE_COOKIES` must be `1`.
- The site starts with the first request. By default, alwaysdata stops it after 30 minutes without requests and starts it again with the next request ([alwaysdata documentation](https://help.alwaysdata.com/en/docs/web-hosting/sites/misc/)).
- The database is a file in the folder of the account, so it is not a part of the program that is stopped. `src/prepare_server.py` keeps the records that already exist.
- A new commit does not change this version automatically. Update the files in the working directory, and then select **Restart** in **Web > Sites**.
