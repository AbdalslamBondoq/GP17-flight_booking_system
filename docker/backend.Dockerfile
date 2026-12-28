# Backend container: the FastAPI application and its SQLite database file.
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY data ./data

# The application does not run as root. Its database is in a volume, so it is kept when the container is replaced.
RUN useradd --system app && mkdir /database && chown app /database
USER app
ENV FLIGHT_DB=/database/flight_booking.db PYTHONUNBUFFERED=1
VOLUME /database

EXPOSE 8000
CMD ["uvicorn", "--factory", "src.main:create_app", "--host", "0.0.0.0", "--port", "8000"]
