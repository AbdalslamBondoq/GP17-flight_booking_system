"use strict";

// My Bookings page (FR-11 to FR-14). The shared functions are in app.js, admin.js, search.js, and booking.js.

const BOOKING_STATUS = {
  PENDING: { label: "Waiting for payment", className: "waiting" },
  CONFIRMED: { label: "Confirmed", className: "on" },
  COMPLETED: { label: "Completed", className: "" },
  CANCELLED: { label: "Cancelled", className: "off" },
  EXPIRED: { label: "Expired", className: "off" },
};
let cancelledBooking = null;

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

function bookingCard(booking) {
  const card = element("li", "", "booking");
  const status = BOOKING_STATUS[booking.status];
  const facts = element("dl", "", "facts");
  facts.append(
    ...detail("Departure (UTC)", shownTime(booking.departure_time)),
    ...detail("Arrival (UTC)", shownTime(booking.arrival_time)),
    ...detail("Seat", booking.seat_number),
    ...detail("Amount", `JOD ${booking.total}`),
  );
  if (booking.refund !== null) facts.append(...detail("Refund", `JOD ${booking.refund}`));
  card.append(
    block("title", element("h2", `${booking.flight_number}: ${booking.origin} to ${booking.destination}`),
      element("b", status.label, status.className)),
    facts,
  );
  if (booking.flight_status === "CANCELLED") card.append(element("p", "The airline cancelled this flight.", "off"));
  card.append(block("actions", ...bookingActions(booking)));
  return card;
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
  $("no-bookings").hidden = bookings.length > 0;
  $("my-bookings-list").replaceChildren(...bookings.map(bookingCard));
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
  showTicket(ticket);
  $("booking-title").textContent = "Your e-ticket";
  $("booking-hint").textContent = "";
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
document.querySelector('[data-page="bookings"]').onclick = () => attempt(showMyBookings);
