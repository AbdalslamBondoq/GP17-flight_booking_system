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

// The selected button disappears with each step, so the keyboard and the screen reader continue at the new title.
function showStep(title) {
  $("booking-title").textContent = title;
  $("booking").hidden = false;
  $("booking-title").focus({ preventScroll: true });
}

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
  for (const other of $("seats").querySelectorAll(".seat")) other.setAttribute("aria-pressed", other === choice);
  showPrice(seat.seat_number);
  $("seat-text").textContent = `Seat ${seat.seat_number}, JOD ${seatFlight.price}`;
  $("seat-error").textContent = "";
  $("book-seat").textContent = "Book seat";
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

// The number of the row is in the aisle, after the third seat, or after the last seat of a short row.
function seatRows(seats) {
  return seats.flatMap((seat, index) => {
    const place = index % 6;
    const ends = place === 2 || (place < 2 && index === seats.length - 1);
    return ends ? [seatButton(seat), element("span", Math.floor(index / 6) + 1, "row-number")] : [seatButton(seat)];
  });
}

function showPrice(seatNumber) {
  $("price-facts").replaceChildren(
    ...detail("Flight price", `JOD ${seatFlight.price}`),
    ...detail("Seat", seatNumber ?? "Not selected"),
    ...detail("Total price", `JOD ${seatFlight.price}`),
  );
}

function timeRange(departure, arrival) {
  if (!arrival) return shownTime(departure);
  const sameDay = departure.slice(0, 10) === arrival.slice(0, 10);
  return `${shownTime(departure)} – ${sameDay ? arrival.slice(11, 16) : shownTime(arrival)}`;
}

function showFlightFacts() {
  // The search result has more details than the seat map. It is missing when the page was opened from My Bookings.
  const flight = foundFlights.get(seatFlight.flight_id);
  const free = seatFlight.seats.filter((seat) => seat.status === "AVAILABLE").length;
  const route = flight ? `${flight.origin_city} (${flight.origin}) → ${flight.destination_city} (${flight.destination})`
    : `${seatFlight.origin} → ${seatFlight.destination}`;
  const name = block("name", element("b", seatFlight.flight_number));
  if (flight) name.append(pill(STATUS[flight.status], flight.status === "SCHEDULED" ? "on" : "off"));
  const facts = [flight && durationText(flight), flight && "Non-stop", flight?.aircraft_model, `${free} seats available`];
  $("flight-facts").replaceChildren(element("h3", route), name,
    element("p", `${timeRange(seatFlight.departure_time, flight?.arrival_time)} UTC`),
    element("p", facts.filter(Boolean).join(" • ")));
}

async function showSeats(flightId) {
  seatFlight = await api("GET", `/flights/${flightId}/seats`);
  clearInterval(holdTimer);
  selectedSeat = null;
  showMessage("");
  showFlightFacts();
  showPrice();
  $("seats").replaceChildren(...seatRows(seatFlight.seats));
  const full = !seatFlight.seats.some((seat) => seat.status === "AVAILABLE");
  $("seat-text").textContent = full ? "This flight has no available seats." : "Select an available seat.";
  $("book-seat").textContent = full ? "No seats available" : "Select a seat first";
  $("seat-error").textContent = "";
  $("book-seat").disabled = true;
  $("held").hidden = true;
  $("ticket").hidden = true;
  $("seat-choice").hidden = false;
  $("customer").hidden = true;
  showStep(`Choose a seat on ${seatFlight.flight_number}`);
  window.scrollTo(0, 0);
}

function detail(name, value) {
  return [element("dt", name), element("dd", value)];
}

function place(code, text) {
  return block("", element("b", code), element("small", text));
}

function journey(record) {
  return [place(record.origin, shownTime(record.departure_time)), icon("plane"), place(record.destination, record.flight_number)];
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
  $("held").classList.toggle("ended", !pending);
  $("held-title").textContent = pending ? `Seat ${booking.seat_number} is held for you` : ENDED[booking.status].title;
  $("held-text").textContent = pending
    ? "Pay before the time ends to confirm your booking." : endText(booking, paymentStatus);
  $("held-details").replaceChildren(
    ...detail("Passenger", $("who").textContent),
    ...detail("Seat", booking.seat_number),
    ...detail("Amount", `JOD ${booking.total}`),
    ...detail("Status", pending ? "Pending" : ENDED[booking.status].label),
  );
  $("held-journey").replaceChildren(...journey(booking));
  $("pay-title").hidden = !pending;
  $("payment-form").hidden = !pending;
  $("payment-error").textContent = "";
  $("pay-total").textContent = `JOD ${booking.total}`;
  $("pay").replaceChildren(icon("lock"), `Pay JOD ${booking.total}`);
  $("seat-choice").hidden = true;
  $("held").hidden = false;
  // The cards have their own visible titles.
  showStep("Your booking");
  if (pending) countDown(booking);
}

function showTicket(ticket, isNew = true) {
  clearInterval(holdTimer);
  $("ticket-title").textContent = isNew ? "Booking confirmed!" : "E-ticket";
  $("ticket-text").textContent = isNew
    ? `Your payment of JOD ${ticket.amount_paid} was successful. The confirmation is in My Bookings.` : "";
  $("ticket-check").toggleAttribute("hidden", !isNew);
  $("ticket-journey").replaceChildren(block("tile", icon("plane")), ...journey(ticket));
  $("ticket-paid").textContent = `Paid JOD ${ticket.amount_paid}`;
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
  showStep(isNew ? "Your booking is confirmed" : "Your e-ticket");
}

// Shows the state that the server has now, for example after the hold ended or an answer was lost.
async function refreshBooking() {
  const booking = await api("GET", `/bookings/${heldBooking.id}`);
  if (booking.status === "CONFIRMED") showTicket(await api("GET", `/bookings/${booking.id}/ticket`));
  else showBooking(booking);
}

async function pay(result) {
  $("pay").disabled = $("fail").disabled = true;
  try {
    const payment = await api("POST", "/payments", { booking_id: heldBooking.id, result });
    if (payment.ticket) showTicket(payment.ticket);
    else showBooking(payment.booking, payment.status);
  } catch (error) {
    await refreshBooking();
    throw error;
  } finally {
    $("pay").disabled = $("fail").disabled = false;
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
  // The button that was used says which result is simulated.
  attempt(() => pay(event.submitter.value), (text) => { $("payment-error").textContent = text; });
};

$("another-seat").onclick = () => attempt(() => showSeats(heldBooking.flight_id));

$("print-ticket").onclick = () => window.print();
$("ticket-bookings").onclick = () => attempt(showMyBookings);
$("back-to-results").onclick = () => attempt(goBack);
