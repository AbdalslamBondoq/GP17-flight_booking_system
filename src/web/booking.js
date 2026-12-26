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

$("back-to-results").onclick = () => {
  closeSeats();
  $("customer").hidden = false;
  // The number of available seats may have changed.
  attempt(showResults);
};
