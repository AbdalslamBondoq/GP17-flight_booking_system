"use strict";

// Lists of users and bookings for the System Manager (FR-17). The shared functions are in app.js, admin.js, and my_bookings.js.

const RECORDS = { users: { page: 1, all: [], row: userRow }, bookings: { page: 1, all: [], row: bookingRecordRow } };

function userRow(user) {
  const row = document.createElement("tr");
  row.append(
    labelled("Name", user.name),
    labelled("Email", user.email),
    labelled("Role", ROLES[user.role].label),
    labelled("Status", user.is_active ? pill("Active", "on") : pill("Inactive", "off")),
    labelled("Created (UTC)", shownTime(user.created_at)),
  );
  return row;
}

function bookingRecordRow(booking) {
  const row = document.createElement("tr");
  const status = BOOKING_STATUS[booking.status];
  const customer = labelled("Customer", element("b", booking.customer));
  customer.append(element("small", booking.email));
  row.append(
    labelled("Booking", booking.id),
    customer,
    labelled("Flight", `${booking.flight_number}, ${booking.origin} → ${booking.destination}`),
    labelled("Departure (UTC)", shownTime(booking.departure_time)),
    labelled("Seat", booking.seat_number),
    labelled("Amount", `JOD ${booking.total}`),
    labelled("Status", pill(status.label, status.className)),
  );
  return row;
}

function showRecordRows(name) {
  const records = RECORDS[name];
  const { text, choice } = filterValues(name);
  const part = text.trim().toLowerCase();
  const found = records.all.filter((record) => (!choice || choice === (record.role ?? record.status))
    && (!part || [record.name ?? record.customer, record.email].some((value) => value.toLowerCase().includes(part))));
  const pages = Math.max(1, Math.ceil(found.length / PAGE_SIZE));
  records.page = Math.min(records.page, pages);
  showPages(name + "-pages", pages, records.page, (page) => {
    records.page = page;
    showRecordRows(name);
  });
  showRows(name, found.slice((records.page - 1) * PAGE_SIZE, records.page * PAGE_SIZE).map(records.row));
}

async function showManagerPage(name) {
  for (const id of ["admins", "users", "bookings"]) $(id + "-section").hidden = id !== name;
  for (const link of document.querySelectorAll("#manager-nav button")) {
    link.toggleAttribute("aria-current", link.dataset.record === name);
  }
  if (name === "admins") return showAdmins();
  RECORDS[name].all = await api("GET", "/records/" + name);
  showRecordRows(name);
}

for (const name of Object.keys(RECORDS)) {
  const form = document.querySelector(`[data-filter="${name}"]`);
  form.oninput = () => {
    RECORDS[name].page = 1;
    showRecordRows(name);
  };
  form.onsubmit = (event) => event.preventDefault();
}

for (const link of document.querySelectorAll("#manager-nav button")) {
  link.onclick = () => attempt(async () => {
    showMessage("");
    await showManagerPage(link.dataset.record);
  });
}
for (const refresh of document.querySelectorAll("[data-refresh]")) {
  refresh.onclick = () => attempt(() => showManagerPage(refresh.dataset.refresh));
}
