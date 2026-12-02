"use strict";

const API_BASE = "http://localhost:8000/api/v1";

// --- Session (JWT lives in sessionStorage only, never localStorage/cookies) ---

const SESSION_KEY = "session";

function loadSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function saveSession(session) {
  try {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  } catch {
    /* storage blocked: the session then lasts until reload */
  }
}

function clearSession() {
  try {
    sessionStorage.removeItem(SESSION_KEY);
  } catch {
    /* ignore */
  }
}

const getToken = () => loadSession()?.access_token ?? null;

// --- HTTP client ---------------------------------------------------------------

class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Calls the backend with the Bearer token; a 401 on a token-bearing call logs out. */
async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  // The login call itself never carries a (possibly stale) token.
  const token = path === "/auth/tokens" ? null : getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Kan ikke nå serveren. Prøv igen.");
  }

  if (res.status === 204) return null;
  const body = await res.json().catch(() => null);
  if (res.ok) return body;

  const err = body?.error;
  if (res.status === 401 && token) {
    logout("Din session er udløbet. Log ind igen.");
  }
  throw new ApiError(res.status, err?.code ?? "ERROR", err?.message ?? `Fejl ${res.status}`);
}

// --- Views ---------------------------------------------------------------------

const el = (id) => document.getElementById(id);

function showLogin(notice) {
  el("main-nav").hidden = true;
  el("session").hidden = true;
  el("app").hidden = true;
  el("login-view").hidden = false;
  setLoginError(notice || "");
  el("login-password").value = "";
  el("login-email").focus();
}

function showApp() {
  const session = loadSession();
  el("login-view").hidden = true;
  el("main-nav").hidden = false;
  el("session").hidden = false;
  el("app").hidden = false;
  // textContent only: server-provided values are never injected as HTML
  el("session-user").textContent = `${session.user.name} (${session.user.role})`;
  showView("stream");
}

function showView(name) {
  el("view-stream").hidden = name !== "stream";
  el("view-lager").hidden = name !== "lager";
  if (name === "stream") loadOrders();
  if (name === "lager") loadShipments();
}

// --- Orders (US1) ------------------------------------------------------------------

function setBanner(message) {
  const box = el("sync-banner");
  box.textContent = message;
  box.hidden = !message;
}

function setSyncStatus(message) {
  const box = el("sync-status");
  box.textContent = message;
  box.hidden = !message;
}

function describeOrderError(e) {
  return e.status === 502
    ? "Ordrekilden (Shopify) er utilgængelig. Der er ikke importeret noget – prøv igen om lidt."
    : e.message;
}

function renderOrders(orders) {
  const body = el("orders-body");
  body.replaceChildren(
    ...orders.map((order) => {
      const row = document.createElement("tr");
      const customer = order.customer.twitch_name
        ? `${order.customer.name} (${order.customer.twitch_name})`
        : order.customer.name;
      // textContent only: server values are never injected as HTML
      for (const text of [`#${order.shopify_order_number}`, customer, String(order.pack_count), order.set_code ?? "—"]) {
        const cell = document.createElement("td");
        cell.textContent = text;
        row.append(cell);
      }

      const bagsCell = document.createElement("td");
      for (const bagId of order.bag_ids ?? []) {
        const link = document.createElement("button");
        link.type = "button";
        link.className = "link bag-link";
        link.textContent = `#${bagId}`;
        link.title = "Vis og print label";
        link.addEventListener("click", () => openLabel(bagId));
        bagsCell.append(link);
      }
      const actionCell = document.createElement("td");
      const create = document.createElement("button");
      create.type = "button";
      create.className = "create-bag";
      create.textContent = "Opret pose";
      create.addEventListener("click", () => createBag(order.order_id, create));
      actionCell.append(create);

      row.append(bagsCell, actionCell);
      return row;
    }),
  );
  el("orders-empty").hidden = orders.length > 0;
  el("orders-table").hidden = orders.length === 0;
}

async function loadOrders() {
  try {
    renderOrders(await api("/orders"));
  } catch (e) {
    if (e.status !== 401) setBanner(describeOrderError(e)); // 401 already logged us out
  }
}

async function syncOrders() {
  const button = el("sync-button");
  button.disabled = true;
  setBanner("");
  setSyncStatus("Synkroniserer…");
  try {
    const result = await api("/orders/sync", { method: "POST" });
    setSyncStatus(`${result.synced_orders} nye ordrer importeret, ${result.skipped_existing} fandtes allerede.`);
    renderOrders(await api("/orders"));
  } catch (e) {
    setSyncStatus("");
    if (e.status !== 401) setBanner(describeOrderError(e));
  } finally {
    button.disabled = false;
  }
}

el("sync-button").addEventListener("click", syncOrders);

// --- Bags and printable Zebra label (US2) ----------------------------------------

async function createBag(orderId, button) {
  button.disabled = true;
  setBanner("");
  try {
    const bag = await api("/bags", { method: "POST", body: JSON.stringify({ order_id: orderId }) });
    await loadOrders(); // shows the new bag id on its order
    await openLabel(bag.inventar_id);
  } catch (e) {
    if (e.status !== 401) setBanner(e.message);
  } finally {
    button.disabled = false;
  }
}

async function openLabel(inventarId) {
  try {
    const label = await api(`/bags/${inventarId}/label`);
    // The QR is shown through <img>, so it can never run script, whatever it contains.
    el("label-qr").src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(label.qr_svg);
    el("label-id").textContent = `#${label.inventar_id}`;
    el("label-order").textContent = `Ordre #${label.shopify_order_number}`;
    el("label-modal").hidden = false;
    el("label-print").focus();
  } catch (e) {
    if (e.status !== 401) setBanner(e.message);
  }
}

function closeLabel() {
  el("label-modal").hidden = true;
}

el("label-print").addEventListener("click", () => window.print());
el("label-close").addEventListener("click", closeLabel);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !el("label-modal").hidden) closeLabel();
});

function setLoginError(message) {
  const box = el("login-error");
  box.textContent = message;
  box.hidden = !message;
}

// --- Auth actions ----------------------------------------------------------------

async function login(email, password) {
  const result = await api("/auth/tokens", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  saveSession({ access_token: result.access_token, user: result.user });
}

function logout(notice) {
  clearSession();
  el("label-modal").hidden = true;
  el("picklist-panel").hidden = true;
  showLogin(notice);
}

el("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const email = el("login-email").value.trim();
  const password = el("login-password").value;
  if (!email || !password) {
    setLoginError("Udfyld e-mail og adgangskode.");
    return;
  }
  const submit = el("login-submit");
  submit.disabled = true;
  setLoginError("");
  try {
    await login(email, password);
    showApp();
  } catch (e) {
    setLoginError(
      e.status === 401
        ? "Forkert e-mail eller adgangskode."
        : e.status === 422
          ? "Ugyldig e-mail eller adgangskode."
          : e.message,
    );
    el("login-password").value = "";
  } finally {
    submit.disabled = false;
  }
});

el("logout-button").addEventListener("click", () => logout());

document.querySelectorAll("nav [data-view]").forEach((btn) => {
  btn.addEventListener("click", () => showView(btn.dataset.view));
});

// --- Boot ------------------------------------------------------------------------

// The server is the authority: a stored token is only trusted until the first 401.
if (getToken()) {
  showApp();
} else {
  showLogin();
}


// --- Fulfilment: requests, shipments, picklist (US6) --------------------------------

const STATUS_LABELS = {
  REQUESTED: "Anmodet",
  PICKING: "Plukkes",
  SHIPPED: "Afsendt",
  CANCELLED: "Annulleret",
};

function setFulfilBanner(message) {
  const box = el("fulfil-banner");
  box.textContent = message;
  box.hidden = !message;
}

function setFulfilStatus(message) {
  const box = el("fulfil-status");
  box.textContent = message;
  box.hidden = !message;
}

/** Runs a fulfilment call; shows server errors in the banner (a 401 already logged us out). */
async function fulfil(action) {
  setFulfilBanner("");
  try {
    return await action();
  } catch (e) {
    if (e.status !== 401) setFulfilBanner(e.message);
    return undefined;
  }
}

function parseCardIds(text) {
  return text.split(/[\s,;]+/).map((t) => t.trim()).filter(Boolean);
}

function button(label, onClick, className = "") {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = label;
  if (className) b.className = className;
  b.addEventListener("click", onClick);
  return b;
}

function renderShipments(shipments) {
  const body = el("shipments-body");
  body.replaceChildren(
    ...shipments.map((shipment) => {
      const row = document.createElement("tr");
      for (const text of [
        `#${shipment.shipment_id}`,
        String(shipment.user_id),
        STATUS_LABELS[shipment.status] ?? shipment.status,
        String(shipment.item_count),
        shipment.tracking_nr ?? "—",
      ]) {
        const cell = document.createElement("td");
        cell.textContent = text; // never HTML
        row.append(cell);
      }
      const actions = document.createElement("td");
      actions.className = "actions";
      actions.append(button("Plukliste", () => openPicklist(shipment.shipment_id), "secondary"));
      if (shipment.status === "REQUESTED" || shipment.status === "PICKING") {
        actions.append(button("Annullér", () => cancelShipment(shipment.shipment_id), "secondary"));
      }
      row.append(actions);
      return row;
    }),
  );
  el("shipments-table").hidden = shipments.length === 0;
  el("shipments-empty").hidden = shipments.length > 0;
}

async function loadShipments() {
  const shipments = await fulfil(() => api("/shipments"));
  if (shipments) renderShipments(shipments);
}

async function submitRequest(event) {
  event.preventDefault();
  const userId = Number(el("req-user").value);
  const bag = el("req-bag").value.trim();
  const cards = parseCardIds(el("req-cards").value);
  if (!userId) return setFulfilBanner("Angiv kunde-ID.");
  if ((bag ? 1 : 0) + (cards.length ? 1 : 0) !== 1) {
    return setFulfilBanner("Angiv enten en hel pose (InventarID) eller udvalgte kort – ikke begge dele.");
  }
  const body = { type: el("req-type").value, user_id: userId };
  if (bag) body.inventar_id = Number(bag);
  else body.unik_kort_ids = cards;

  const submit = el("req-submit");
  submit.disabled = true;
  const result = await fulfil(() => api("/requests", { method: "POST", body: JSON.stringify(body) }));
  submit.disabled = false;
  if (!result) return;

  setFulfilStatus(
    result.type === "DONATION"
      ? `${result.affected_cards} kort doneret.`
      : `Forsendelse #${result.shipment_id} oprettet med ${result.affected_cards} kort.`,
  );
  el("req-cards").value = "";
  el("req-bag").value = "";
  loadShipments();
}

async function releaseCards(event) {
  event.preventDefault();
  const cards = parseCardIds(el("release-cards").value);
  if (!cards.length) return setFulfilBanner("Angiv mindst ét kort-ID.");
  const result = await fulfil(() =>
    api("/requests/cancel", { method: "POST", body: JSON.stringify({ unik_kort_ids: cards }) }),
  );
  if (!result) return;
  setFulfilStatus(`${result.released_cards} kort frigivet til lager.`);
  el("release-cards").value = "";
  loadShipments();
}

async function cancelShipment(shipmentId) {
  if (!window.confirm(`Annullér forsendelse #${shipmentId}? Kortene frigives tilbage til lageret.`)) return;
  const result = await fulfil(() =>
    api("/requests/cancel", { method: "POST", body: JSON.stringify({ shipment_id: shipmentId }) }),
  );
  if (!result) return;
  setFulfilStatus(`Forsendelse #${shipmentId} annulleret – ${result.released_cards} kort frigivet.`);
  el("picklist-panel").hidden = true;
  loadShipments();
}

function safeImageUrl(url) {
  return typeof url === "string" && /^https?:\/\//i.test(url) ? url : null;
}

function renderPicklistCard(item) {
  const li = document.createElement("li");
  li.className = "pick-card";
  const imageUrl = safeImageUrl(item.card.image_url);
  if (imageUrl) {
    const img = document.createElement("img");
    img.src = imageUrl;
    img.alt = item.card.name;
    img.className = "pick-img";
    img.loading = "lazy";
    li.append(img);
  }
  const text = document.createElement("span");
  text.textContent =
    `${item.card.name} · ${item.card.set_code} #${item.card.card_number} · ${item.card.variant}` +
    ` · ${item.owner.name}`;
  li.append(text);
  return li;
}

async function openPicklist(shipmentId) {
  const list = await fulfil(() => api(`/shipments/${shipmentId}/picklist`));
  if (!list) return;
  el("picklist-title").textContent = `Plukliste – forsendelse #${list.shipment_id} (${STATUS_LABELS[list.status] ?? list.status})`;

  el("picklist-groups").replaceChildren(
    ...list.groups.map((group) => {
      const box = document.createElement("div");
      box.className = "pick-group";
      const heading = document.createElement("h4");
      heading.textContent = group.instruction; // "Tag hele pose #ID" or "Tag N kort fra pose #ID"
      box.append(heading);
      if (!group.take_whole_bag) {
        const ul = document.createElement("ul");
        ul.className = "pick-list";
        ul.append(...group.cards.map(renderPicklistCard));
        box.append(ul);
      }
      return box;
    }),
  );

  const actions = el("picklist-actions");
  actions.replaceChildren();
  if (list.status === "REQUESTED") {
    actions.append(button("Start plukning", () => updateShipment(shipmentId, "PICKING")));
  }
  if (list.status === "PICKING") {
    const tracking = document.createElement("input");
    tracking.type = "text";
    tracking.id = "tracking-input";
    tracking.placeholder = "Track & trace (valgfri)";
    tracking.maxLength = 100;
    actions.append(
      tracking,
      button("Bekræft afsendt", () => updateShipment(shipmentId, "SHIPPED", tracking.value.trim())),
    );
  }
  el("picklist-panel").hidden = false;
}

async function updateShipment(shipmentId, status, trackingNr) {
  const body = { status };
  if (trackingNr) body.tracking_nr = trackingNr;
  const result = await fulfil(() =>
    api(`/shipments/${shipmentId}`, { method: "PATCH", body: JSON.stringify(body) }),
  );
  if (!result) return;
  if (status === "SHIPPED") {
    const emptied = result.emptied_bag_ids.length
      ? ` Poser tømt: ${result.emptied_bag_ids.map((id) => `#${id}`).join(", ")}.`
      : "";
    setFulfilStatus(`Forsendelse #${shipmentId} afsendt.${emptied}`);
    el("picklist-panel").hidden = true;
  } else {
    setFulfilStatus(`Forsendelse #${shipmentId}: ${STATUS_LABELS[status] ?? status}.`);
    await openPicklist(shipmentId);
  }
  loadShipments();
}

el("request-form").addEventListener("submit", submitRequest);
el("release-form").addEventListener("submit", releaseCards);
el("shipments-refresh").addEventListener("click", loadShipments);
el("picklist-close").addEventListener("click", () => { el("picklist-panel").hidden = true; });
