"use strict";

const $ = (id) => document.getElementById(id);
const ROLES = {
  CUSTOMER: { panel: "customer", label: "Customer" },
  ADMIN: { panel: "admin", label: "Airline Administrator" },
  SYSTEM_MANAGER: { panel: "manager", label: "System Manager" },
};
const ICONS = {
  lock: "M7 11V8a5 5 0 0 1 10 0v3 M5 11h14v9H5z",
  edit: "M4 20l1-4L16 5l3 3L8 19z M14 7l3 3",
  delete: "M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13M10 11v5M14 11v5",
  plane: "M21 15v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V8l-8 5v2l8-2.5V18l-2 1.5V21l3.5-1 3.5 1v-1.5L13 18v-5.5z",
};
let editedAdmin = null;

async function api(method, path, body) {
  const response = await fetch("/api" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = response.status === 204 ? null : await response.json();
  if (!response.ok) {
    // Validation errors arrive as a list; other errors arrive as one sentence.
    const text = Array.isArray(data.detail)
      ? "Check these fields: " + data.detail.map((problem) => problem.loc.at(-1)).join(", ")
      : data.detail;
    throw Object.assign(new Error(text), { status: response.status });
  }
  return data;
}

function showMessage(text, isError = false) {
  $("message").textContent = text;
  $("message").className = isError ? "error" : "";
}

function showForm(id) {
  $("login").hidden = id !== "login";
  $("register").hidden = id !== "register";
}

async function showUser(user) {
  $("guest-nav").hidden = Boolean(user);
  $("account").hidden = !user;
  $("who").textContent = user ? user.name : "";
  $("role").textContent = user ? ROLES[user.role].label : "";
  for (const [role, { panel }] of Object.entries(ROLES)) $(panel).hidden = user?.role !== role;
  $("customer-nav").hidden = user?.role !== "CUSTOMER";
  $("admin-nav").hidden = user?.role !== "ADMIN";
  $("manager-nav").hidden = user?.role !== "SYSTEM_MANAGER";
  $("my-bookings").hidden = true;
  closeSeats();
  showForm(user ? null : "login");
  if (user?.role === "SYSTEM_MANAGER") await showManagerPage("admins");
  if (user?.role === "CUSTOMER") {
    showCustomerPage("search");
    await openSearch();
  }
  if (user?.role === "ADMIN") await showSection("flights");
}

function icon(name) {
  const drawing = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  drawing.setAttribute("viewBox", "0 0 24 24");
  drawing.setAttribute("aria-hidden", "true");
  drawing.setAttribute("class", name === "plane" ? "icon solid" : "icon");
  path.setAttribute("d", ICONS[name]);
  drawing.append(path);
  return drawing;
}

// The name stays in the page as text, so a screen reader can read it.
function iconButton(name, text, action) {
  const element = button("", action);
  const label = document.createElement("span");
  label.className = "unseen";
  label.textContent = text;
  element.classList.add("icon-button", name);
  element.title = text;
  element.append(icon(name), label);
  return element;
}

// Shows the buttons that open the pages of a long list.
function showPages(id, pages, current, open) {
  const pageButton = (text, page, disabled = false) => {
    const element = button(text, () => open(page));
    element.disabled = disabled;
    element.toggleAttribute("aria-current", text === String(current));
    return element;
  };
  // Only the pages next to the current one are listed, so a long list does not make a long row of buttons.
  const near = Array.from({ length: pages }, (_, index) => index + 1).filter((page) => Math.abs(page - current) <= 2);
  $(id).hidden = pages <= 1;
  $(id).replaceChildren(pageButton("Previous", current - 1, current === 1),
    ...near.map((page) => pageButton(String(page), page)), pageButton("Next", current + 1, current === pages));
}

function pill(text, className) {
  const element = document.createElement("span");
  element.className = `pill ${className}`;
  element.textContent = text;
  return element;
}

function button(text, action) {
  const element = document.createElement("button");
  element.type = "button";
  element.className = "secondary";
  element.textContent = text;
  element.onclick = () => attempt(action);
  return element;
}

function cell(...content) {
  const element = document.createElement("td");
  // Strings are added as plain text, never as HTML.
  element.append(...content);
  return element;
}

function openEdit(admin) {
  editedAdmin = admin;
  openDialog("edit-dialog");
  $("edit-form").elements.name.value = admin.name;
}

function adminRow(admin) {
  const row = document.createElement("tr");
  const status = admin.is_active ? pill("Active", "on") : pill("Inactive", "off");
  const actions = document.createElement("div");
  actions.className = "actions";
  actions.append(
    button("Edit", () => openEdit(admin)),
    button(admin.is_active ? "Deactivate" : "Activate", async () => {
      await api("PATCH", `/admins/${admin.id}`, { is_active: !admin.is_active });
      await showAdmins();
      showMessage(admin.is_active ? "Account deactivated." : "Account activated.");
    }),
  );
  row.append(cell(admin.name), cell(admin.email), cell(status), cell(actions));
  return row;
}

async function showAdmins() {
  const rows = (await api("GET", "/admins")).map(adminRow);
  if (!rows.length) {
    const row = document.createElement("tr");
    const empty = cell("No administrator accounts yet.");
    empty.colSpan = 4;
    row.append(empty);
    rows.push(row);
  }
  $("admins").replaceChildren(...rows);
}

function openDialog(id) {
  const dialog = $(id);
  dialog.querySelector("form").reset();
  dialog.querySelector(".error").textContent = "";
  dialog.showModal();
}

async function endSession() {
  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
  await showUser(null);
  showMessage("Your session has ended. Please log in again.", true);
}

async function attempt(action, showError = (text) => showMessage(text, true)) {
  try {
    await action();
  } catch (error) {
    // The session ended while the user was working, for example because the account was deactivated.
    if (error.status === 401 && !$("account").hidden) await endSession();
    else showError(error.message);
  }
}

function onSubmit(id, action) {
  const form = $(id);
  const dialog = form.closest("dialog");
  // The page is behind an open dialog, so its errors are shown inside it.
  const showError = dialog ? (text) => { dialog.querySelector(".error").textContent = text; } : undefined;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    attempt(async () => {
      await action(Object.fromEntries(new FormData(form)));
      form.reset();
      dialog?.close();
    }, showError);
  });
}

onSubmit("login", async (data) => {
  const user = await api("POST", "/login", data);
  showMessage("");
  await showUser(user);
});

onSubmit("register", async (data) => {
  await api("POST", "/register", data);
  showForm("login");
  showMessage("Account created. You can log in now.");
});

onSubmit("add-form", async (data) => {
  await api("POST", "/admins", data);
  await showAdmins();
  showMessage("Administrator account created.");
});

onSubmit("edit-form", async ({ name, password }) => {
  await api("PATCH", `/admins/${editedAdmin.id}`, password ? { name, password } : { name });
  await showAdmins();
  showMessage("Administrator account updated.");
});

for (const id of ["login", "register"]) {
  $("show-" + id).onclick = () => { showMessage(""); showForm(id); };
}
for (const link of document.querySelectorAll("[data-form]")) {
  link.onclick = (event) => {
    event.preventDefault();
    showMessage("");
    showForm(link.dataset.form);
  };
}
$("add-admin").onclick = () => openDialog("add-dialog");
for (const form of document.querySelectorAll("dialog form")) {
  const cross = document.createElement("button");
  cross.type = "button";
  cross.className = "close cross";
  cross.setAttribute("aria-label", "Close");
  cross.textContent = "×";
  form.append(cross);
}
for (const close of document.querySelectorAll("dialog .close")) {
  close.onclick = () => close.closest("dialog").close();
}

$("logout").onclick = () => attempt(async () => {
  await api("POST", "/logout");
  await showUser(null);
  showMessage("You are logged out.");
});

// Wait for the load event, so that the other scripts are ready before a page is shown.
window.addEventListener("load", () => {
  // The font is optional. Without an internet connection the page uses the font of the system.
  document.head.append(Object.assign(document.createElement("link"), {
    rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap",
  }));
  api("GET", "/me").then(showUser, async (error) => {
    await showUser(null);
    if (error.status !== 401) showMessage(error.message, true);
  }).catch((error) => showMessage(error.message, true));
});
