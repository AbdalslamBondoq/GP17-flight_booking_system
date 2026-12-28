"use strict";

// Flight search page (FR-04, FR-05). The shared functions are in app.js, and STATUS is in admin.js.

let lastSearch = null;
let requestNumber = 0;
const foundFlights = new Map();

async function openSearch() {
  requestNumber++;
  const airports = await api("GET", "/search/airports");
  const form = $("search-form");
  form.reset();
  for (const name of ["origin_id", "destination_id"]) {
    form.elements[name].replaceChildren(new Option("Select an airport", ""),
      ...airports.map((airport) => new Option(`${airport.city} (${airport.code})`, airport.id)));
  }
  form.elements.travel_date.min = new Date().toISOString().slice(0, 10);
  $("results").hidden = true;
}

function element(tag, text, className = "") {
  const created = document.createElement(tag);
  created.textContent = text;
  created.className = className;
  return created;
}

function block(className, ...content) {
  const created = element("div", "", className);
  created.append(...content);
  return created;
}

function stop(time, code, city) {
  return block("", element("small", code, "code"), element("b", time.slice(11, 16)), element("small", city),
    element("small", shownTime(time).split(",")[0]));
}

function durationText(flight) {
  return `${Math.floor(flight.duration_minutes / 60)} h ${flight.duration_minutes % 60} min`;
}

function flightCard(flight) {
  foundFlights.set(flight.id, flight);
  const card = element("li", "", "flight");
  const seats = flight.available_seats;
  card.append(
    block("tile", icon("plane")),
    block("route", stop(flight.departure_time, flight.origin, flight.origin_city),
      block("path", element("small", durationText(flight)), icon("plane"), element("small", "Non-stop")),
      stop(flight.arrival_time, flight.destination, flight.destination_city)),
    block("", element("b", flight.flight_number), element("small", flight.aircraft_model),
      pill(STATUS[flight.status], flight.status === "SCHEDULED" ? "on" : "off")),
    block("price", element("b", `JOD ${flight.price}`),
      element("small", seats ? `${seats} ${seats === 1 ? "seat" : "seats"} left` : "Full", seats ? "" : "off"),
      button("View seats", () => showSeats(flight.id))),
  );
  return card;
}

function setSlider(highest) {
  const slider = $("price-slider");
  slider.disabled = highest === 0;
  slider.max = highest || 1;
  slider.value = slider.max;
}

async function showResults() {
  const filters = Object.fromEntries([...new FormData($("filter-form"))].filter(([, value]) => value));
  const number = ++requestNumber;
  const { flights, message } = await api("GET", "/search/flights?" + new URLSearchParams({ ...lastSearch, ...filters }));
  // A slower answer to an earlier search must not replace the newest one.
  if (number !== requestNumber) return;
  // The slider ends at the highest price of the route, which is known when no price limit is set.
  if (!filters.max_price) setSlider(Math.max(0, ...flights.map((flight) => Math.ceil(flight.price))));
  showMessage("");
  $("result-text").textContent = message ?? `${flights.length} ${flights.length === 1 ? "flight" : "flights"} found`;
  $("found").replaceChildren(...flights.map(flightCard));
  $("results").hidden = false;
}

$("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  lastSearch = Object.fromEntries(new FormData(event.target));
  $("results").hidden = true;
  $("filter-form").reset();
  attempt(async () => {
    await showResults();
    $("results").scrollIntoView();
  });
});

$("swap").onclick = () => {
  const { origin_id: origin, destination_id: destination } = $("search-form").elements;
  [origin.value, destination.value] = [destination.value, origin.value];
};

$("explore").onclick = () => {
  $("hero").scrollIntoView();
  $("search-form").elements.origin_id.focus({ preventScroll: true });
};

function applyFilters() {
  if (!$("filter-form").reportValidity()) return;
  attempt(showResults, (text) => {
    $("result-text").textContent = text;
    $("found").replaceChildren();
  });
}

// The slider and the field show the same limit. The end of the slider means any price.
$("price-slider").oninput = ({ target }) => {
  $("max-price").value = target.value === target.max ? "" : Math.max(Number(target.value), 0.001);
};
$("max-price").addEventListener("input", ({ target }) => {
  $("price-slider").value = target.value || $("price-slider").max;
});
$("filter-form").addEventListener("change", applyFilters);
$("filter-form").addEventListener("submit", (event) => {
  event.preventDefault();
  applyFilters();
});
$("clear-filters").onclick = () => {
  $("filter-form").reset();
  applyFilters();
};
