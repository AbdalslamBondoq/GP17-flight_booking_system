"use strict";

// Seat selection, booking, payment, and e-ticket page (FR-06 to FR-10). The shared functions are in app.js and search.js.

let seatFlight = null;
let selectedSeat = null;
let holdTimer = null;
let heldBooking = null;
let goBack = null;

const ENDED = {
  CANCELLED: { label: "Cancelled", title: "The payment failed" },
  EXPIRED: { label: "Expired", title: "Your hold has ended" },
};

function backTo(name, action) {
  goBack = action;
  $("back-to-results").textContent = `Back to ${name}`;
}

function backToResults() {
  closeSeats();
  $("customer").hidden = false;
  // The number of available seats may have changed.
  return showResults();
}

function closeSeats() {
  clearInterval(holdTimer);
  $("booking").hidden = true;
  backTo("results", backToResults);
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
  $("ticket").hidden = true;
  $("seat-choice").hidden = false;
  $("customer").hidden = true;
  $("booking").hidden = false;
}

function detail(name, value) {
  return [element("dt", name), element("dd", value)];
}

function endText(booking, paymentStatus) {
  if (booking.status === "CANCELLED") return `The booking was cancelled and seat ${booking.seat_number} was released.`;
  const text = `The booking expired and seat ${booking.seat_number} was released.`;
  return paymentStatus === "REFUNDED" ? `${text} Your payment arrived too late and was refunded.` : text;
}

function showBooking(booking, paymentStatus) {
  const pending = booking.status === "PENDING";
  clearInterval(holdTimer);
  heldBooking = booking;
  $("booking-title").textContent = "Your booking";
  $("booking-hint").textContent = "";
  $("held-title").textContent = pending ? `Seat ${booking.seat_number} is held for you` : ENDED[booking.status].title;
  $("held-text").textContent = pending
    ? "Pay before the time ends to confirm your booking." : endText(booking, paymentStatus);
  $("held-details").replaceChildren(
    ...detail("Flight", booking.flight_number),
    ...detail("Route", `${booking.origin} to ${booking.destination}`),
    ...detail("Departure (UTC)", shownTime(booking.departure_time)),
    ...detail("Seat", booking.seat_number),
    ...detail("Amount", `JOD ${booking.total}`),
    ...detail("Status", pending ? "Pending" : ENDED[booking.status].label),
  );
  $("time-left").hidden = !pending;
  $("payment-form").hidden = !pending;
  $("payment-form").reset();
  $("payment-error").textContent = "";
  $("pay").textContent = `Pay JOD ${booking.total}`;
  $("seat-choice").hidden = true;
  $("held").hidden = false;
  if (pending) countDown(booking);
}

function showTicket(ticket) {
  clearInterval(holdTimer);
  $("booking-title").textContent = "Your booking is confirmed";
  $("booking-hint").textContent = `Your payment of JOD ${ticket.amount_paid} was successful.`;
  $("ticket-number").textContent = ticket.ticket_number;
  $("ticket-details").replaceChildren(
    ...detail("Passenger", ticket.passenger_name),
    ...detail("Flight", ticket.flight_number),
    ...detail("Route", `${ticket.origin} to ${ticket.destination}`),
    ...detail("Departure (UTC)", shownTime(ticket.departure_time)),
    ...detail("Arrival (UTC)", shownTime(ticket.arrival_time)),
    ...detail("Seat", ticket.seat_number),
    ...detail("Amount paid", `JOD ${ticket.amount_paid}`),
    ...detail("Issued (UTC)", shownTime(ticket.issued_at)),
  );
  $("seat-choice").hidden = true;
  $("held").hidden = true;
  $("ticket").hidden = false;
}

// Shows the state that the server has now, for example after the hold ended or an answer was lost.
async function refreshBooking() {
  const booking = await api("GET", `/bookings/${heldBooking.id}`);
  if (booking.status === "CONFIRMED") showTicket(await api("GET", `/bookings/${booking.id}/ticket`));
  else showBooking(booking);
}

async function pay() {
  $("pay").disabled = true;
  try {
    const result = new FormData($("payment-form")).get("result");
    const payment = await api("POST", "/payments", { booking_id: heldBooking.id, result });
    if (payment.ticket) showTicket(payment.ticket);
    else showBooking(payment.booking, payment.status);
  } catch (error) {
    await refreshBooking();
    throw error;
  } finally {
    $("pay").disabled = false;
  }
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
    attempt(refreshBooking);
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

$("payment-form").onsubmit = (event) => {
  event.preventDefault();
  attempt(pay, (text) => { $("payment-error").textContent = text; });
};

$("another-seat").onclick = () => attempt(() => showSeats(heldBooking.flight_id));

$("back-to-results").onclick = () => attempt(goBack);
