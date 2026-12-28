"use strict";

// My Bookings page (FR-11 to FR-14). The shared functions are in app.js, admin.js, search.js, and booking.js.

const BOOKING_STATUS = {
  PENDING: { label: "Waiting for payment", className: "waiting" },
  CONFIRMED: { label: "Confirmed", className: "on" },
  COMPLETED: { label: "Completed", className: "done" },
  CANCELLED: { label: "Cancelled", className: "off" },
  EXPIRED: { label: "Expired", className: "off" },
};
let cancelledBooking = null;
let allBookings = [];

function showCustomerPage(name) {
  closeSeats();
  $("customer").hidden = name !== "search";
  $("my-bookings").hidden = name !== "bookings";
  for (const link of document.querySelectorAll("#customer-nav button")) {
    link.toggleAttribute("aria-current", link.dataset.page === name);
  }
}

function bookingActions(booking) {
  const actions = [];
  if (booking.status === "PENDING") {
    actions.push(button("Pay", () => openBooking(booking.id)));
  }
  if (["CONFIRMED", "COMPLETED"].includes(booking.status)) {
    actions.push(button("View e-ticket", () => openBooking(booking.id)));
  }
  if (booking.refund_now !== null) {
    actions.push(button("Cancel booking", () => askToCancel(booking)));
  }
  return actions;
}

function bookingRow(booking) {
  const row = element("tr", "", "booking");
  const status = BOOKING_STATUS[booking.status];
  const flight = labelled("Flight", element("b", booking.flight_number));
  if (booking.flight_status === "CANCELLED") flight.append(element("small", "The airline cancelled this flight.", "off"));
  row.append(
    flight,
    labelled("Route", `${booking.origin} → ${booking.destination}`),
    labelled("Departure", shownTime(booking.departure_time)),
    labelled("Arrival", shownTime(booking.arrival_time)),
    labelled("Seat", booking.seat_number),
    labelled("Amount", `JOD ${booking.total}`),
    labelled("Refund", booking.refund === null ? "-" : `JOD ${booking.refund}`),
    labelled("Status", pill(status.label, status.className)),
    cell(block("actions", ...bookingActions(booking))),
  );
  return row;
}

function showBookingRows() {
  const status = $("booking-filter").value;
  const rows = allBookings.filter((booking) => !status || booking.status === status).map(bookingRow);
  $("no-bookings").textContent = allBookings.length ? "No bookings have this status." : "You have no bookings yet.";
  $("no-bookings").hidden = rows.length > 0;
  $("bookings-table").hidden = !rows.length;
  $("my-bookings-list").replaceChildren(...rows);
}

function notificationItem(notification) {
  const item = element("li", notification.message);
  item.append(element("small", `${shownTime(notification.created_at)} UTC`));
  return item;
}

async function showMyBookings() {
  const [bookings, notifications] = await Promise.all([api("GET", "/bookings"), api("GET", "/notifications")]);
  showMessage("");
  showCustomerPage("bookings");
  allBookings = bookings;
  showBookingRows();
  $("notifications").hidden = !notifications.length;
  $("notification-list").replaceChildren(...notifications.map(notificationItem));
}

async function openBooking(id) {
  const booking = await api("GET", `/bookings/${id}`);
  const paid = ["CONFIRMED", "COMPLETED"].includes(booking.status);
  const ticket = paid ? await api("GET", `/bookings/${id}/ticket`) : null;
  showMessage("");
  $("my-bookings").hidden = true;
  $("booking").hidden = false;
  backTo("My Bookings", showMyBookings);
  if (!ticket) {
    $("ticket").hidden = true;
    showBooking(booking);
    return;
  }
  showTicket(ticket, false);
}

function askToCancel(booking) {
  cancelledBooking = booking;
  openDialog("cancel-dialog");
  $("cancel-text").textContent = `Flight ${booking.flight_number}, seat ${booking.seat_number}. `
    + `You paid JOD ${booking.total}. Your refund is JOD ${booking.refund_now}.`;
}

$("cancel-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const dialog = $("cancel-dialog");
  attempt(async () => {
    const { id, refund_now } = cancelledBooking;
    try {
      const { refund } = await api("POST", `/bookings/${id}/cancellation`, { refund: refund_now });
      dialog.close();
      await showMyBookings();
      showMessage(`The booking is cancelled. Refund: JOD ${refund}.`);
    } catch (error) {
      if (error.status !== 409) throw error;
      // The booking or its refund changed after the page was loaded, so the list on the page is old.
      dialog.close();
      await showMyBookings();
      throw error;
    }
  }, (text) => {
    if (dialog.open) dialog.querySelector(".error").textContent = text;
    else showMessage(text, true);
  });
});

document.querySelector('[data-page="search"]').onclick = () => {
  showMessage("");
  showCustomerPage("search");
  // The number of available seats may have changed.
  if (lastSearch && !$("results").hidden) attempt(showResults);
};
document.querySelector('[data-page="bookings"]').onclick = () => {
  $("booking-filter").value = "";
  attempt(showMyBookings);
};
$("booking-filter").onchange = showBookingRows;
