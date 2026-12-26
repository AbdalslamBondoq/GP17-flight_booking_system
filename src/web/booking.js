"use strict";

// Seat selection and booking page (FR-06, FR-07, FR-08). The shared functions are in app.js and search.js.

let seatFlight = null;
let selectedSeat = null;
let holdTimer = null;

function closeSeats() {
  clearInterval(holdTimer);
  $("booking").hidden = true;
}

function selectSeat(seat, choice) {
  selectedSeat = seat;
  for (const other of $("seats").children) other.setAttribute("aria-pressed", other === choice);
  $("seat-text").textContent = `Seat ${seat.seat_number}, JOD ${seatFlight.price}`;
  $("seat-error").textContent = "";
  $("book-seat").disabled = false;
}

function seatButton(seat) {
  const status = seat.status.toLowerCase();
  const choice = element("button", seat.seat_number, `seat ${status}`);
  choice.type = "button";
  choice.disabled = seat.status !== "AVAILABLE";
  choice.setAttribute("aria-label", `Seat ${seat.seat_number}, ${status}`);
  choice.setAttribute("aria-pressed", "false");
  choice.onclick = () => selectSeat(seat, choice);
  return choice;
}

async function showSeats(flightId) {
  seatFlight = await api("GET", `/flights/${flightId}/seats`);
  clearInterval(holdTimer);
  selectedSeat = null;
  showMessage("");
  $("booking-title").textContent = `Choose a seat on ${seatFlight.flight_number}`;
  $("booking-hint").textContent = `${seatFlight.origin} to ${seatFlight.destination}, `
    + `departs ${shownTime(seatFlight.departure_time)} UTC. JOD ${seatFlight.price} for each seat.`;
  $("seats").replaceChildren(...seatFlight.seats.map(seatButton));
  $("seat-text").textContent = seatFlight.seats.some((seat) => seat.status === "AVAILABLE")
    ? "Select an available seat." : "This flight has no available seats.";
  $("seat-error").textContent = "";
  $("book-seat").disabled = true;
  $("held").hidden = true;
  $("seat-choice").hidden = false;
  $("customer").hidden = true;
  $("booking").hidden = false;
}

function detail(name, value) {
  return [element("dt", name), element("dd", value)];
}

function showBooking(booking) {
  const pending = booking.status === "PENDING";
  clearInterval(holdTimer);
  $("booking-title").textContent = "Your booking";
  $("booking-hint").textContent = "";
  $("held-title").textContent = pending ? `Seat ${booking.seat_number} is held for you` : "Your hold has ended";
  $("held-text").textContent = pending
    ? "Payment will be added in the next version. The seat is released when the time ends."
    : `The booking expired and seat ${booking.seat_number} was released.`;
  $("held-details").replaceChildren(
    ...detail("Flight", booking.flight_number),
    ...detail("Route", `${booking.origin} to ${booking.destination}`),
    ...detail("Departure (UTC)", shownTime(booking.departure_time)),
    ...detail("Seat", booking.seat_number),
    ...detail("Amount", `JOD ${booking.total}`),
    ...detail("Status", pending ? "Pending" : "Expired"),
  );
  $("time-left").hidden = !pending;
  $("seat-choice").hidden = true;
  $("held").hidden = false;
  if (pending) countDown(booking);
}

function countDown(booking) {
  // The server sends the seconds left, so a wrong clock on the customer's device has no effect.
  const end = Date.now() + Math.max(booking.seconds_left, 1) * 1000;
  const tick = () => {
    const left = Math.max(0, Math.ceil((end - Date.now()) / 1000));
    $("time-left").textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
    if (left) return;
    clearInterval(holdTimer);
    // The server decides whether the hold has ended.
    attempt(async () => showBooking(await api("GET", `/bookings/${booking.id}`)));
  };
  holdTimer = setInterval(tick, 1000);
  tick();
}

async function bookSeat() {
  $("book-seat").disabled = true;
  try {
    const body = { flight_id: seatFlight.flight_id, seat_id: selectedSeat.id };
    showBooking(await api("POST", "/bookings", body));
  } catch (error) {
    // The seat was taken or the flight was closed, so the map on the page is old.
    if (error.status === 409) await showSeats(seatFlight.flight_id);
    throw error;
  } finally {
    $("book-seat").disabled = selectedSeat === null;
  }
}

$("book-seat").onclick = () => attempt(bookSeat, (text) => { $("seat-error").textContent = text; });

$("another-seat").onclick = () => attempt(() => showSeats(seatFlight.flight_id));

$("back-to-results").onclick = () => {
  closeSeats();
  $("customer").hidden = false;
  // The number of available seats may have changed.
  attempt(showResults);
};
