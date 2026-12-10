"use strict";

const API_BASE = "http://localhost:8000/api/v1";
const STREAM_POLL_MS = 3000;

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

// --- Client state --------------------------------------------------------------

let currentView = "stream";
let streamState = { active_bag_id: null, active_set_code: "ALL", active_bag: null };
let activeBags = [];
let catalogSets = [];
let discoveredSetCodes = new Set();
let catalogSuggestions = new Map();
let editingCardId = null;
let streamPollTimer = null;
let streamPollInFlight = false;
let catalogSearchDebounce = null;
let catalogBootstrapped = false;
// Phase 13: order queue, "Start stream" workflow, card grid & camera preview
const ENERGY_SET = "ENERGY";
let ordersCache = [];
let allBags = [];
let selectedOrderId = null;
let catalogBySet = new Map();
let energyCards = null;
let gridSearchCards = [];
let gridSearchDebounce = null;
let gridLoading = false;
let streamAutoTabDone = false;

// --- Helpers -------------------------------------------------------------------

const el = (id) => document.getElementById(id);

function formatDkk(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "Ukendt pris";
  }
  return `${Number(value).toFixed(2).replace(".", ",")} kr.`;
}

function describeStreamError(e) {
  if (e.status === 409) return `Konflikt (409): ${e.message}`;
  if (e.status === 404) return `Ikke fundet (404): ${e.message}`;
  if (e.status === 422) return `Valideringsfejl (422): ${e.message}`;
  if (e.status === 400) return `Ugyldig forespørgsel (400): ${e.message}`;
  if (e.status === 403) return "Ingen adgang (403): Handlingen kræver ADMIN-rolle.";
  return e.message;
}

function setStreamError(message) {
  const box = el("stream-error");
  box.textContent = message;
  box.hidden = !message;
}

function setStreamStatus(message) {
  const box = el("stream-status");
  box.textContent = message;
  box.hidden = !message;
}

function recordCatalogSuggestions(items) {
  for (const item of items) {
    if (item?.univ_kort_id) catalogSuggestions.set(item.univ_kort_id, item);
    if (item?.set_code) discoveredSetCodes.add(item.set_code);
  }
  const datalist = el("catalog-id-suggestions");
  datalist.replaceChildren(
    ...Array.from(catalogSuggestions.values()).map((item) => {
      const opt = document.createElement("option");
      opt.value = item.univ_kort_id;
      opt.label = `${item.name} (${item.set_code} #${item.card_number}, ${item.variant})`;
      return opt;
    }),
  );
}

// --- Modals (label, picklist, ownership history, confirmation) ------------------

const modalStack = [];
let confirmResolve = null;

function openModal(id, focusTarget = null) {
  const modal = el(id);
  if (!modal.hidden) return;
  modalStack.push({ id, returnFocus: document.activeElement });
  modal.hidden = false;
  (focusTarget ?? modal.querySelector("button"))?.focus();
}

function closeModal(id) {
  const modal = el(id);
  if (modal.hidden) return;
  modal.hidden = true;
  for (let i = modalStack.length - 1; i >= 0; i -= 1) {
    if (modalStack[i].id === id) {
      const [entry] = modalStack.splice(i, 1);
      if (entry.returnFocus && document.contains(entry.returnFocus)) entry.returnFocus.focus();
      break;
    }
  }
}

function closeAllModals() {
  if (confirmResolve) settleConfirm(false);
  for (const modal of document.querySelectorAll(".modal")) modal.hidden = true;
  modalStack.length = 0;
}

/** Promise-based replacement for window.confirm (resolves true on OK). */
function confirmDialog({ title = "Bekræft", text, okLabel = "OK", danger = false }) {
  if (confirmResolve) settleConfirm(false);
  el("confirm-title").textContent = title;
  el("confirm-text").textContent = text;
  const ok = el("confirm-ok");
  ok.textContent = okLabel;
  ok.className = danger ? "danger" : "";
  openModal("confirm-modal", ok);
  return new Promise((resolve) => {
    confirmResolve = resolve;
  });
}

function settleConfirm(value) {
  const resolve = confirmResolve;
  confirmResolve = null;
  closeModal("confirm-modal");
  if (resolve) resolve(value);
}

el("confirm-ok").addEventListener("click", () => settleConfirm(true));
el("confirm-cancel").addEventListener("click", () => settleConfirm(false));

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || modalStack.length === 0) return;
  const top = modalStack[modalStack.length - 1].id;
  if (top === "confirm-modal") settleConfirm(false);
  else closeModal(top);
});

// Clicking the dark backdrop (outside the card) closes a modal too.
for (const modal of document.querySelectorAll(".modal")) {
  modal.addEventListener("click", (event) => {
    if (event.target !== modal) return;
    if (modal.id === "confirm-modal") settleConfirm(false);
    else closeModal(modal.id);
  });
}

// --- Views & OBS Sub-tabs ------------------------------------------------------

function setStreamTab(mode) {
  const next = mode === "live" ? "live" : "queue";
  el("stream-workspace").dataset.mode = next;
  document.querySelectorAll("[data-stream-tab]").forEach((btn) => {
    btn.setAttribute("aria-selected", String(btn.dataset.streamTab === next));
  });
  if (next === "live") {
    renderLiveOrders();
    renderCardGrid();
    renderEnergyBar();
    startCameraPreview();
  } else {
    stopCameraPreview();
  }
}

const streamMode = () => el("stream-workspace").dataset.mode;

function showLogin(notice) {
  stopStreamPolling();
  stopCameraPreview();
  editingCardId = null;
  el("main-nav").hidden = true;
  el("session").hidden = true;
  el("topbar-live-pill").hidden = true;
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
  el("topbar-live-pill").hidden = false;
  el("app").hidden = false;
  // textContent only: server-provided values are never injected as HTML
  el("session-user").textContent = `${session.user.name} (${session.user.role})`;
  streamAutoTabDone = false;
  setStreamTab("queue");
  showView("stream");
}

function showView(name) {
  currentView = name;
  el("view-stream").hidden = name !== "stream";
  el("view-lager").hidden = name !== "lager";
  document.querySelectorAll("nav [data-view]").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(btn.dataset.view === name));
  });
  if (name === "stream") {
    loadOrders();
    loadStreamPanel();
    if (streamMode() === "live") startCameraPreview();
  } else {
    stopStreamPolling();
    stopCameraPreview();
  }
  if (name === "lager") {
    loadUsersCache().then(() => loadShipments());
    loadBrowse();
    loadCatalogSets();
    loadSettings().then(() => loadVaultOverview());
  }
}

// --- Orders (US1) --------------------------------------------------------------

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

function setLabel(code) {
  if (!code) return "Mystery / alle sæt";
  if (code === "ALL") return "Alle sæt";
  const match = catalogSets.find((entry) => entry.set_code === code);
  return match ? `${match.set_code} · ${match.name}` : code;
}

/** Pack lines of an order; orders imported before Phase 13 get one line from the order itself. */
function orderLines(order) {
  const items = order.items ?? [];
  if (items.length > 0) return items.map((item) => ({ ...item, legacy: false }));
  return [{
    order_item_id: null,
    product_title: order.line_summary,
    set_code: order.set_code ?? null,
    pack_count: order.pack_count,
    legacy: true,
  }];
}

function bagsOfOrder(order) {
  return allBags.filter((bag) => bag.original_order_id === order.order_id);
}

/** Opened bags per order line, custom bags, and the packs still unopened. */
function orderProgress(order) {
  const bags = bagsOfOrder(order);
  const lines = orderLines(order);
  const legacy = lines[0].legacy;
  const perLine = lines.map((line) => {
    const opened = legacy ? bags : bags.filter((bag) => bag.order_item_id === line.order_item_id);
    return { line, opened, remaining: Math.max(0, line.pack_count - opened.length) };
  });
  const custom = legacy
    ? []
    : bags.filter((bag) => !lines.some((line) => line.order_item_id === bag.order_item_id));
  const opened = Math.max(bags.length, (order.bag_ids ?? []).length);
  return {
    perLine,
    custom,
    opened,
    remaining: perLine.reduce((sum, entry) => sum + entry.remaining, 0),
  };
}

function progressCell(order, progress) {
  const cell = document.createElement("td");
  const wrap = document.createElement("div");
  wrap.className = "pack-progress";
  const text = document.createElement("span");
  text.textContent = `${progress.opened}/${order.pack_count} åbnet`;
  const bar = document.createElement("span");
  bar.className = "progress-bar";
  const fill = document.createElement("span");
  fill.style.width = `${Math.min(100, Math.round((progress.opened / order.pack_count) * 100))}%`;
  if (progress.remaining === 0) fill.classList.add("is-done");
  bar.append(fill);
  wrap.append(text, bar);
  cell.append(wrap);
  return cell;
}

function linesCell(order) {
  const cell = document.createElement("td");
  const wrap = document.createElement("div");
  wrap.className = "line-chips";
  for (const line of orderLines(order)) {
    const chip = document.createElement("span");
    chip.className = `pill ${line.set_code ? "pill-set" : "pill-muted"}`;
    chip.textContent = `${line.pack_count}× ${line.set_code ?? "Mystery"}`;
    chip.title = line.product_title;
    wrap.append(chip);
  }
  cell.append(wrap);
  return cell;
}

const STREAM_DATE_FMT = new Intl.DateTimeFormat("da-DK", {
  weekday: "long",
  day: "numeric",
  month: "short",
  year: "numeric",
});

/** Latest bag creation timestamp (ms) for an order — represents the stream date packs were opened. */
function orderLastOpenedMs(order) {
  const bags = bagsOfOrder(order);
  let latest = 0;
  for (const bag of bags) {
    const ms = Date.parse(bag.created_at ?? "");
    if (Number.isFinite(ms) && ms > latest) latest = ms;
  }
  if (latest > 0) return latest;
  const fallback = Date.parse(order.created_at ?? "");
  return Number.isFinite(fallback) ? fallback : 0;
}

function localDateKey(ms) {
  if (!ms) return "0000-00-00";
  const d = new Date(ms);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function formatStreamDateHeading(dateKey, sampleMs) {
  if (!sampleMs || dateKey === "0000-00-00") return "Ukendt åbningsdato";
  const formatted = STREAM_DATE_FMT.format(new Date(sampleMs));
  const capitalized = formatted.charAt(0).toUpperCase() + formatted.slice(1);
  return `Stream · ${capitalized} (${dateKey})`;
}

function buildOrderRow(order, progress) {
  const row = document.createElement("tr");
  if (progress.remaining === 0) row.className = "is-complete";
  // textContent only: server values are never injected as HTML
  row.append(
    textCell(`#${order.shopify_order_number}`),
    textCell(ownerLabel(order.customer)),
    progressCell(order, progress),
    linesCell(order),
  );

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
  actionCell.className = "actions";
  const stream = document.createElement("button");
  stream.type = "button";
  stream.className = "compact-btn";
  stream.textContent = "▶ Åbn";
  stream.title = "Åbn ordren";
  stream.addEventListener("click", () => {
    selectedOrderId = order.order_id;
    setStreamTab("live");
  });
  const create = document.createElement("button");
  create.type = "button";
  create.className = "create-bag secondary compact-btn";
  create.textContent = "+ Pose";
  create.title = "Opret pose uden pakketype (custom/mystery)";
  create.addEventListener("click", () => createBag(order.order_id, create));
  actionCell.append(stream, create);

  row.append(bagsCell, actionCell);
  return row;
}

function createOrdersTableElement(rows) {
  const wrap = document.createElement("div");
  wrap.className = "table-wrap";
  const table = document.createElement("table");
  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  for (const col of ["Ordre #", "Kunde", "Pakker", "Sæt pr. ordrelinje", "Poser", ""]) {
    const th = document.createElement("th");
    th.textContent = col;
    headRow.append(th);
  }
  thead.append(headRow);
  const tbody = document.createElement("tbody");
  tbody.append(...rows);
  table.append(thead, tbody);
  wrap.append(table);
  return wrap;
}

function renderOrders(orders = ordersCache) {
  const list = Array.isArray(orders) ? orders : [];
  ordersCache = list;
  for (const order of list) {
    if (order.set_code) discoveredSetCodes.add(order.set_code);
    for (const line of order.items ?? []) {
      if (line.set_code) discoveredSetCodes.add(line.set_code);
    }
  }
  renderSetOptions();

  const queueEntries = [];
  const completedEntries = [];
  for (const order of list) {
    const progress = orderProgress(order);
    if (progress.remaining > 0) {
      queueEntries.push({ order, progress });
    } else {
      const openedMs = orderLastOpenedMs(order);
      completedEntries.push({
        order,
        progress,
        openedMs,
        dateKey: localDateKey(openedMs),
      });
    }
  }

  // 1) Active Ordrekø (unopened packs remaining)
  const body = el("orders-body");
  body.replaceChildren(
    ...queueEntries.map(({ order, progress }) => buildOrderRow(order, progress)),
  );
  const emptyQueueEl = el("orders-empty");
  if (orders.length === 0) {
    emptyQueueEl.textContent = "Ingen ordrer endnu. Tryk på “Synkronisér ordrer”.";
  } else if (queueEntries.length === 0) {
    emptyQueueEl.textContent =
      "Alle importerede ordrer er færdigåbnede og flyttet til Ordrehistorik nedenfor.";
  }
  emptyQueueEl.hidden = queueEntries.length > 0;
  el("orders-table").hidden = queueEntries.length === 0;

  // 2) Ordrehistorik: newest opened first, grouped by local stream date when packs were opened
  completedEntries.sort(
    (a, b) =>
      b.openedMs - a.openedMs ||
      b.order.shopify_order_number - a.order.shopify_order_number,
  );

  const byDate = new Map();
  for (const entry of completedEntries) {
    if (!byDate.has(entry.dateKey)) byDate.set(entry.dateKey, []);
    byDate.get(entry.dateKey).push(entry);
  }
  const sortedDateKeys = Array.from(byDate.keys()).sort((a, b) => b.localeCompare(a));

  const historyGroups = el("order-history-groups");
  historyGroups.replaceChildren(
    ...sortedDateKeys.map((dateKey) => {
      const entries = byDate.get(dateKey);
      const section = document.createElement("div");
      section.className = "history-date-group";

      const head = document.createElement("div");
      head.className = "history-date-head";
      const h3 = document.createElement("h3");
      h3.textContent = formatStreamDateHeading(dateKey, entries[0].openedMs);
      const countBadge = document.createElement("span");
      countBadge.className = "pill pill-muted";
      countBadge.textContent = `${entries.length} ${entries.length === 1 ? "ordre" : "ordrer"}`;
      head.append(h3, countBadge);

      const tableWrap = createOrdersTableElement(
        entries.map(({ order, progress }) => buildOrderRow(order, progress)),
      );
      section.append(head, tableWrap);
      return section;
    }),
  );

  el("order-history-count").textContent =
    `${completedEntries.length} ${completedEntries.length === 1 ? "ordre" : "ordrer"}`;
  el("order-history-empty").hidden = completedEntries.length > 0;
  historyGroups.hidden = completedEntries.length === 0;

  renderLiveOrders();
}

async function loadOrders() {
  try {
    const [orders, bags] = await Promise.all([api("/orders"), api("/bags")]);
    setAllBags(bags);
    renderOrders(orders);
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
    await loadOrders();
  } catch (e) {
    setSyncStatus("");
    if (e.status !== 401) setBanner(describeOrderError(e));
  } finally {
    button.disabled = false;
  }
}

el("sync-button").addEventListener("click", syncOrders);

// --- Bags and printable Zebra label (US2) --------------------------------------

/**
 * Creates a bag on an order, optionally from one order line (Phase 13).
 * D1: when the order already has as many bags as packs, the operator must
 * confirm an extra "custom" bag; the server itself always allows it.
 * With ``activate`` the new bag becomes the live stream bag at once.
 */
async function createBag(orderId, button, { orderItemId = null, activate = false } = {}) {
  const order = ordersCache.find((o) => o.order_id === orderId);
  if (order) {
    const opened = orderProgress(order).opened;
    if (opened >= order.pack_count) {
      const ok = await confirmDialog({
        title: "Ekstra custom-pose?",
        text:
          `Ordre #${order.shopify_order_number} har allerede ${opened} af ${order.pack_count} poser. ` +
          "Vil du oprette en ekstra custom-pose (fx til en ekstra eller byttet pakke)?",
        okLabel: "Opret custom-pose",
      });
      if (!ok) return null;
    }
  }
  if (button) button.disabled = true;
  setBanner("");
  setStreamError("");
  try {
    const body = { order_id: orderId };
    if (orderItemId !== null) body.order_item_id = orderItemId;
    const bag = await api("/bags", { method: "POST", body: JSON.stringify(body) });
    if (activate) {
      await activateStreamBag(bag.inventar_id); // shows its own error, e.g. 409
      await loadOrders();
      if (streamState.active_bag_id !== bag.inventar_id) return bag;
      setStreamStatus(
        `Pose #${bag.inventar_id} oprettet og aktiveret · sætlås ${streamState.active_set_code}. ` +
        "Tryk “🏷 Print label” og læg pakkens kort i posen.",
      );
    } else {
      await Promise.all([loadOrders(), loadActiveBags()]); // updates order list and stream bag selector
      await openLabel(bag.inventar_id);
    }
    return bag;
  } catch (e) {
    if (e.status !== 401) {
      if (activate) setStreamError(describeStreamError(e));
      else setBanner(e.message);
    }
    return null;
  } finally {
    if (button) button.disabled = false;
  }
}

async function openLabel(inventarId, { print = false } = {}) {
  try {
    const label = await api(`/bags/${inventarId}/label`);
    // The QR is shown through <img>, so it can never run script, whatever it contains.
    const qr = el("label-qr");
    qr.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(label.qr_svg);
    el("label-id").textContent = `#${label.inventar_id}`;
    el("label-order").textContent = `Ordre #${label.shopify_order_number}`;
    openModal("label-modal", el("label-print"));
    if (print) {
      // 1-click label: print as soon as the QR image is decoded
      await qr.decode().catch(() => {});
      window.print();
    }
  } catch (e) {
    if (e.status !== 401) {
      if (currentView === "stream" && streamMode() === "live") setStreamError(e.message);
      else setBanner(e.message);
    }
  }
}

function closeLabel() {
  closeModal("label-modal");
}

el("label-print").addEventListener("click", () => window.print());
el("label-close").addEventListener("click", closeLabel);

// --- Stream: Active Bag, Set Lock, Catalog, Manual Fallback & Live Feed (US3) --

function stopStreamPolling() {
  if (streamPollTimer !== null) {
    clearInterval(streamPollTimer);
    streamPollTimer = null;
  }
  el("stream-poll-indicator").hidden = true;
}

function syncStreamPolling() {
  const shouldPoll =
    Boolean(getToken()) &&
    currentView === "stream" &&
    streamState.active_bag_id !== null;

  if (!shouldPoll) {
    stopStreamPolling();
    return;
  }

  el("stream-poll-indicator").hidden = false;
  if (streamPollTimer === null) {
    streamPollTimer = setInterval(() => {
      if (document.hidden || editingCardId !== null || streamPollInFlight) return;
      pollStreamState();
    }, STREAM_POLL_MS);
  }
}

async function pollStreamState() {
  streamPollInFlight = true;
  try {
    await loadStreamState({ silent: true });
  } finally {
    streamPollInFlight = false;
  }
}

function renderActiveBagSelectors() {
  const streamSelect = el("stream-bag-select");
  const prevStreamVal = streamSelect.value;

  if (activeBags.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "Ingen ACTIVE poser endnu (opret på en ordre)";
    streamSelect.replaceChildren(opt);
    el("activate-bag-btn").disabled = true;
  } else {
    el("activate-bag-btn").disabled = false;
    streamSelect.replaceChildren(
      ...activeBags.map((bag) => {
        const opt = document.createElement("option");
        opt.value = String(bag.inventar_id);
        const bagSet = bag.set_code ?? bag.order_set_code;
        const setTag = bagSet ? ` (${bagSet})` : " (blandet/intet sæt)";
        const liveMark = bag.inventar_id === streamState.active_bag_id ? " ★ AKTIV" : "";
        opt.textContent = `Pose #${bag.inventar_id} · Ordre #${bag.shopify_order_number}${setTag}${liveMark}`;
        return opt;
      }),
    );
    if (prevStreamVal && activeBags.some((b) => String(b.inventar_id) === prevStreamVal)) {
      streamSelect.value = prevStreamVal;
    } else if (streamState.active_bag_id !== null) {
      streamSelect.value = String(streamState.active_bag_id);
    }
  }

  // Manual fallback target selector: supports both /stream/cards and /bags/{inventar_id}/cards
  const manualSelect = el("manual-target-bag");
  const prevManualVal = manualSelect.value;
  const manualOptions = [];

  const activeOpt = document.createElement("option");
  activeOpt.value = "active";
  activeOpt.textContent =
    streamState.active_bag_id !== null
      ? `Aktiv stream-pose (#${streamState.active_bag_id})`
      : "Aktiv stream-pose (ingen valgt)";
  manualOptions.push(activeOpt);

  for (const bag of activeBags) {
    const opt = document.createElement("option");
    opt.value = `bag:${bag.inventar_id}`;
    const bagSet = bag.set_code ?? bag.order_set_code;
    const setTag = bagSet ? ` · ${bagSet}` : "";
    opt.textContent = `Eksplicit pose #${bag.inventar_id} (Ordre #${bag.shopify_order_number}${setTag})`;
    manualOptions.push(opt);
  }
  manualSelect.replaceChildren(...manualOptions);

  if (prevManualVal && manualOptions.some((o) => o.value === prevManualVal)) {
    manualSelect.value = prevManualVal;
  } else if (streamState.active_bag_id !== null) {
    manualSelect.value = "active";
  } else if (activeBags.length > 0) {
    manualSelect.value = `bag:${activeBags[0].inventar_id}`;
    el("manual-enforce-set-lock").checked = false;
  }
}

function renderSetOptions() {
  const select = el("stream-set-select");
  const currentSet = streamState.active_set_code || "ALL";
  const labelMap = new Map(catalogSets.map((s) => [s.set_code, `${s.set_code} · ${s.name}`]));
  const orderedCodes = [];
  const seen = new Set(["ALL"]);

  for (const entry of catalogSets) {
    if (entry.is_active !== false && !seen.has(entry.set_code)) {
      seen.add(entry.set_code);
      orderedCodes.push(entry.set_code);
    }
  }

  const extraCodes = new Set();
  if (currentSet && currentSet !== "ALL") extraCodes.add(currentSet);
  if (streamState.active_bag?.order_set_code) extraCodes.add(streamState.active_bag.order_set_code);
  if (streamState.active_bag?.set_code && streamState.active_bag.set_code !== "ALL") {
    extraCodes.add(streamState.active_bag.set_code);
  }

  for (const code of Array.from(extraCodes).sort()) {
    if (!seen.has(code)) {
      seen.add(code);
      orderedCodes.push(code);
    }
  }

  const options = [];
  const allOpt = document.createElement("option");
  allOpt.value = "ALL";
  allOpt.textContent = "All Sets / Auto (ALL)";
  options.push(allOpt);

  for (const code of orderedCodes) {
    const opt = document.createElement("option");
    opt.value = code;
    opt.textContent = labelMap.get(code) ?? code;
    options.push(opt);
  }

  select.replaceChildren(...options);
  select.value = currentSet;
}

function renderStreamState() {
  const bag = streamState.active_bag;
  const activeBagId = streamState.active_bag_id;
  const activeSet = streamState.active_set_code || "ALL";
  const cards = bag?.cards ?? [];
  const hitCount = cards.filter((c) => c.is_hit).length;
  const bulkCount = cards.length - hitCount;

  // Topbar live pill & panel state badge
  const topPill = el("topbar-live-pill");
  const stateBadge = el("stream-state-badge");
  if (activeBagId !== null) {
    topPill.textContent = `LIVE · Pose #${activeBagId} · ${activeSet}`;
    topPill.className = "pill pill-live";
    stateBadge.textContent = `LIVE · Pose #${activeBagId}`;
    stateBadge.className = "pill pill-live";
  } else {
    topPill.textContent = "Ingen aktiv pose";
    topPill.className = "pill pill-idle";
    stateBadge.textContent = "Inaktiv";
    stateBadge.className = "pill pill-idle";
  }

  // Active bag details bar
  const bagBar = el("active-bag-bar");
  const bagSummary = el("active-bag-summary");
  const bagHint = el("stream-bag-hint");
  if (activeBagId !== null && bag) {
    bagBar.hidden = false;
    el("active-bag-id-label").textContent = `Pose #${bag.inventar_id}`;
    el("active-bag-order-label").textContent =
      `Ordre #${bag.shopify_order_number}` +
      (bag.original_owner ? ` · ${ownerLabel(bag.original_owner)}` : "") +
      ` · Posens sæt: ${setLabel(bag.set_code ?? bag.order_set_code)}`;
    el("active-bag-counts").textContent = `${cards.length} kort (${hitCount} HIT · ${bulkCount} BULK)`;
    bagSummary.textContent = `Status: ${bag.status}`;
    bagHint.textContent = "Luk den aktive pose før en anden pose aktiveres (serveren afviser ellers med 409).";
    bagHint.hidden = false;
  } else {
    bagBar.hidden = true;
    bagSummary.textContent = "Ingen pose valgt";
    bagHint.textContent = "Vælg en ordre og klik på en uåbnet pakke (trin 1) for at starte en pose.";
    bagHint.hidden = false;
  }

  // Set lock badges & select
  const setBadge = el("active-set-badge");
  const setSource = el("active-set-source");
  if (activeSet === "ALL") {
    setBadge.textContent = "ALL · All Sets / Auto";
    setBadge.className = "pill pill-set-all";
    const bagSet = bag?.set_code ?? bag?.order_set_code ?? null;
    setSource.textContent =
      bag && bagSet && bagSet !== "ALL" ? "Manuelt overstyret" : bag ? "Custom/mystery-pose" : "Åben for alle sæt";
  } else {
    setBadge.textContent = activeSet;
    setBadge.className = "pill pill-set";
    if (bag?.set_code && bag.set_code === activeSet) {
      setSource.textContent = "Auto fra pose";
    } else if (!bag?.set_code && bag?.order_set_code === activeSet) {
      setSource.textContent = "Auto fra ordre";
    } else if (activeBagId !== null) {
      setSource.textContent = "Manuelt låst";
    } else {
      setSource.textContent = "Låst";
    }
  }

  // Catalog filter badge
  const catalogFilterBadge = el("catalog-filter-badge");
  if (activeSet === "ALL") {
    catalogFilterBadge.textContent = "Filter: Alle sæt";
    catalogFilterBadge.className = "pill pill-muted";
  } else {
    catalogFilterBadge.textContent = `Filter: ${activeSet}`;
    catalogFilterBadge.className = "pill pill-set";
  }

  // Pre-fill manual card set field if empty
  const manualSetInput = el("manual-card-set");
  if (!manualSetInput.value && activeSet !== "ALL") {
    manualSetInput.value = activeSet;
  }

  renderSetOptions();
  renderActiveBagSelectors();
  renderLiveFeed();
  renderLiveOrders();
  renderCardGrid();
  renderEnergyBar();
  syncStreamPolling();
}

function renderLiveFeed() {
  const list = el("live-feed-list");
  const empty = el("live-feed-empty");
  const stats = el("live-feed-stats");
  const bag = streamState.active_bag;

  if (!bag) {
    list.replaceChildren();
    stats.textContent = "0 kort";
    empty.textContent = "Vælg en aktiv pose for at se live-registrerede kort.";
    empty.hidden = false;
    return;
  }

  const cards = [...(bag.cards ?? [])].sort((a, b) => {
    const tb = Date.parse(b.created_at || "") || 0;
    const ta = Date.parse(a.created_at || "") || 0;
    return tb - ta;
  });

  const hitCount = cards.filter((c) => c.is_hit).length;
  const bulkCount = cards.length - hitCount;
  stats.textContent = `${cards.length} kort · ${hitCount} HIT · ${bulkCount} BULK`;

  if (cards.length === 0) {
    list.replaceChildren();
    empty.textContent = `Ingen kort registreret i pose #${bag.inventar_id} endnu. Scan eller søg i kataloget ovenfor.`;
    empty.hidden = false;
    return;
  }

  empty.hidden = true;
  if (editingCardId && !cards.some((c) => c.unik_kort_id === editingCardId)) {
    editingCardId = null;
  }

  list.replaceChildren(...cards.map((item) => buildFeedCardElement(item, bag.inventar_id)));
}

function buildFeedCardElement(item, bagInventarId) {
  const cardEl = document.createElement("article");
  cardEl.className = `feed-card ${item.is_hit ? "is-hit" : "is-bulk"}`;
  cardEl.dataset.cardId = item.unik_kort_id;

  const top = document.createElement("div");
  top.className = "feed-card-top";

  const info = document.createElement("div");
  info.className = "feed-card-info";

  const titleRow = document.createElement("div");
  titleRow.className = "feed-card-title-row";

  const hitBadge = document.createElement("span");
  hitBadge.className = `pill ${item.is_hit ? "badge-hit" : "badge-bulk"}`;
  hitBadge.textContent = item.is_hit ? "HIT" : "BULK";

  const nameSpan = document.createElement("span");
  nameSpan.className = "feed-card-name";
  nameSpan.textContent = item.card.name;

  const statusBadge = document.createElement("span");
  statusBadge.className = "pill badge-status";
  statusBadge.textContent = item.status;

  titleRow.append(hitBadge, nameSpan, statusBadge);

  const metaPrimary = document.createElement("div");
  metaPrimary.className = "feed-card-meta";

  const setNum = document.createElement("span");
  setNum.className = "mono";
  setNum.textContent = `${item.card.set_code} #${item.card.card_number}`;

  const variantSpan = document.createElement("span");
  variantSpan.textContent = item.card.variant;

  const priceSpan = document.createElement("span");
  priceSpan.className = "mono";
  priceSpan.textContent = formatDkk(item.card.cached_price);

  const bagSpan = document.createElement("span");
  bagSpan.className = "mono";
  bagSpan.textContent = `Pose #${bagInventarId}`;

  metaPrimary.append(setNum, variantSpan, priceSpan, bagSpan);

  const metaIds = document.createElement("div");
  metaIds.className = "feed-card-meta";

  const univSpan = document.createElement("span");
  univSpan.className = "mono";
  univSpan.textContent = item.univ_kort_id;

  const uuidSpan = document.createElement("span");
  uuidSpan.className = "mono";
  uuidSpan.textContent = `UUID: ${item.unik_kort_id.slice(0, 8)}…`;
  uuidSpan.title = item.unik_kort_id;

  const ownerSpan = document.createElement("span");
  const ownerLabel = item.owner?.twitch_name
    ? `${item.owner.name} (${item.owner.twitch_name})`
    : item.owner?.name ?? "";
  ownerSpan.textContent = ownerLabel ? `Ejer: ${ownerLabel}` : "";

  metaIds.append(univSpan, uuidSpan);
  if (ownerLabel) metaIds.append(ownerSpan);

  info.append(titleRow, metaPrimary, metaIds);

  const actions = document.createElement("div");
  actions.className = "feed-card-actions";

  const isEditing = editingCardId === item.unik_kort_id;
  if (item.status === "IN_VAULT") {
    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "secondary compact-btn";
    editBtn.textContent = isEditing ? "Luk" : "Ret";
    editBtn.setAttribute("aria-expanded", String(isEditing));
    editBtn.addEventListener("click", () => {
      editingCardId = isEditing ? null : item.unik_kort_id;
      renderLiveFeed();
    });
    actions.append(editBtn);
  }

  top.append(info, actions);
  cardEl.append(top);

  if (isEditing && item.status === "IN_VAULT") {
    cardEl.append(buildInlineCorrectionForm(item, bagInventarId));
  }

  return cardEl;
}

function buildInlineCorrectionForm(item, currentBagId) {
  const form = document.createElement("form");
  form.className = "edit-form";
  form.noValidate = true;

  const grid = document.createElement("div");
  grid.className = "form-grid";

  // 1) univ_kort_id
  const univField = document.createElement("div");
  univField.className = "field";
  const univId = `edit-univ-${item.unik_kort_id}`;
  const univLabel = document.createElement("label");
  univLabel.htmlFor = univId;
  univLabel.textContent = "Katalog-ID (univ_kort_id)";
  const univInput = document.createElement("input");
  univInput.id = univId;
  univInput.type = "text";
  univInput.value = item.univ_kort_id;
  univInput.setAttribute("list", "catalog-id-suggestions");
  univInput.autocomplete = "off";
  univField.append(univLabel, univInput);

  // 2) inventar_id (ACTIVE bags)
  const bagField = document.createElement("div");
  bagField.className = "field";
  const bagFieldId = `edit-bag-${item.unik_kort_id}`;
  const bagLabel = document.createElement("label");
  bagLabel.htmlFor = bagFieldId;
  bagLabel.textContent = "Flyt til ACTIVE pose";
  const bagSelect = document.createElement("select");
  bagSelect.id = bagFieldId;

  const bagList = activeBags.some((b) => b.inventar_id === currentBagId)
    ? activeBags
    : [{ inventar_id: currentBagId, shopify_order_number: streamState.active_bag?.shopify_order_number ?? "?" }, ...activeBags];

  for (const bag of bagList) {
    const opt = document.createElement("option");
    opt.value = String(bag.inventar_id);
    opt.textContent =
      bag.inventar_id === currentBagId
        ? `Pose #${bag.inventar_id} (nuværende · Ordre #${bag.shopify_order_number})`
        : `Pose #${bag.inventar_id} · Ordre #${bag.shopify_order_number}`;
    bagSelect.append(opt);
  }
  bagSelect.value = String(currentBagId);
  bagField.append(bagLabel, bagSelect);

  // 3) is_hit
  const hitField = document.createElement("div");
  hitField.className = "field";
  const hitFieldId = `edit-hit-${item.unik_kort_id}`;
  const hitLabel = document.createElement("label");
  hitLabel.htmlFor = hitFieldId;
  hitLabel.textContent = "Klassificering (is_hit)";
  const hitSelect = document.createElement("select");
  hitSelect.id = hitFieldId;
  for (const [val, text] of [
    ["keep", `Behold (${item.is_hit ? "HIT" : "BULK"}) / genberegn ved nyt kort`],
    ["true", "HIT (true)"],
    ["false", "BULK (false)"],
  ]) {
    const opt = document.createElement("option");
    opt.value = val;
    opt.textContent = text;
    hitSelect.append(opt);
  }
  hitField.append(hitLabel, hitSelect);

  grid.append(univField, bagField, hitField);

  const errMsg = document.createElement("p");
  errMsg.className = "error";
  errMsg.setAttribute("role", "alert");
  errMsg.hidden = true;

  const actions = document.createElement("div");
  actions.className = "edit-actions";

  const note = document.createElement("span");
  note.className = "hint";
  note.textContent =
    "FR-010: Retter uden ekstra log · Slet fjerner fejlscanning helt, mens posen er aktiv.";

  const buttons = document.createElement("div");
  buttons.className = "edit-buttons";

  const saveBtn = document.createElement("button");
  saveBtn.type = "submit";
  saveBtn.className = "compact-btn";
  saveBtn.textContent = "Gem rettelse";

  const deleteBtn = document.createElement("button");
  deleteBtn.type = "button";
  deleteBtn.className = "danger compact-btn";
  deleteBtn.textContent = "Slet kort";
  deleteBtn.addEventListener("click", async () => {
    const cardLabel = item.card?.name
      ? `${item.card.name} (${item.univ_kort_id})`
      : item.univ_kort_id;
    const confirmed = await confirmDialog({
      title: "Slet fejlscannet kort?",
      text:
        `Vil du slette ${cardLabel} helt fra den aktive pose #${currentBagId}? ` +
        "Kortet og dets INIT-log fjernes permanent (kan kun gøres før posen lukkes).",
      okLabel: "Slet kort",
      danger: true,
    });
    if (!confirmed) return;

    errMsg.hidden = true;
    errMsg.textContent = "";
    saveBtn.disabled = true;
    deleteBtn.disabled = true;
    setStreamError("");
    try {
      await api(`/cards/${encodeURIComponent(item.unik_kort_id)}`, {
        method: "DELETE",
      });
      editingCardId = null;
      setStreamStatus(`Fejlscannet kort (${cardLabel}) slettet fra pose #${currentBagId}.`);
      await Promise.all([loadStreamState({ silent: true }), loadActiveBags()]);
    } catch (e) {
      if (e.status !== 401) {
        errMsg.textContent = describeStreamError(e);
        errMsg.hidden = false;
      }
    } finally {
      saveBtn.disabled = false;
      deleteBtn.disabled = false;
    }
  });

  const cancelBtn = document.createElement("button");
  cancelBtn.type = "button";
  cancelBtn.className = "secondary compact-btn";
  cancelBtn.textContent = "Annullér";
  cancelBtn.addEventListener("click", () => {
    editingCardId = null;
    renderLiveFeed();
  });

  buttons.append(saveBtn, deleteBtn, cancelBtn);
  actions.append(note, buttons);

  form.append(grid, errMsg, actions);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errMsg.hidden = true;
    errMsg.textContent = "";

    const nextUniv = univInput.value.trim();
    const nextBagId = Number(bagSelect.value);
    const hitChoice = hitSelect.value;

    if (!nextUniv) {
      errMsg.textContent = "Udfyld et gyldigt katalog-ID (univ_kort_id).";
      errMsg.hidden = false;
      return;
    }

    const patch = {};
    if (nextUniv !== item.univ_kort_id) {
      patch.univ_kort_id = nextUniv;
    }
    if (Number.isInteger(nextBagId) && nextBagId > 0 && nextBagId !== currentBagId) {
      patch.inventar_id = nextBagId;
    }
    if (hitChoice === "true" && (item.is_hit !== true || Object.keys(patch).length > 0)) {
      patch.is_hit = true;
    } else if (hitChoice === "false" && (item.is_hit !== false || Object.keys(patch).length > 0)) {
      patch.is_hit = false;
    }

    if (Object.keys(patch).length === 0) {
      errMsg.textContent = "Ingen ændringer at gemme.";
      errMsg.hidden = false;
      return;
    }

    saveBtn.disabled = true;
    setStreamError("");
    try {
      const updated = await api(`/cards/${encodeURIComponent(item.unik_kort_id)}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      editingCardId = null;
      const movedNote =
        updated.inventar_id !== currentBagId ? ` og flyttet til pose #${updated.inventar_id}` : "";
      setStreamStatus(
        `Kort rettet til ${updated.card.name} (${updated.is_hit ? "HIT" : "BULK"})${movedNote}.`,
      );
      await loadStreamState({ silent: true });
    } catch (e) {
      if (e.status !== 401) {
        errMsg.textContent = describeStreamError(e);
        errMsg.hidden = false;
      }
    } finally {
      saveBtn.disabled = false;
    }
  });

  return form;
}

function setAllBags(bags) {
  allBags = bags;
  activeBags = bags.filter((bag) => bag.status === "ACTIVE");
  for (const bag of bags) {
    if (bag.order_set_code) discoveredSetCodes.add(bag.order_set_code);
    if (bag.set_code && bag.set_code !== "ALL") discoveredSetCodes.add(bag.set_code);
  }
}

async function loadActiveBags() {
  try {
    setAllBags(await api("/bags"));
    renderActiveBagSelectors();
    renderSetOptions();
    renderLiveOrders();
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
  }
}

async function loadStreamState({ silent = false, refreshCatalog = false } = {}) {
  const prevSet = streamState.active_set_code;
  try {
    streamState = await api("/stream/state");
    if (streamState.active_set_code && streamState.active_set_code !== "ALL") {
      discoveredSetCodes.add(streamState.active_set_code);
    }
    renderStreamState();
    if (refreshCatalog || prevSet !== streamState.active_set_code) {
      await Promise.all([loadGridCards(refreshCatalog), loadCatalogCards({ silent: true })]);
    }
  } catch (e) {
    if (!silent && e.status !== 401) setStreamError(describeStreamError(e));
  }
}

async function loadCatalogSets() {
  try {
    const sets = await api("/catalog/sets");
    catalogSets = Array.isArray(sets) ? sets : [];
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
  }
  renderSetOptions();
  if (ordersCache.length > 0) renderOrders(ordersCache);
  renderAssortmentSummary();
  if (!el("assortment-modal").hidden) renderAssortmentTable();
  return catalogSets;
}

async function loadStreamPanel() {
  await Promise.all([loadCatalogSets(), loadActiveBags(), loadStreamState()]);
  // A bag that is already live (e.g. after a reload) opens the Live Stream view once.
  if (!streamAutoTabDone) {
    streamAutoTabDone = true;
    if (streamState.active_bag_id !== null && streamMode() !== "live") setStreamTab("live");
  }
  // Load Energy cards once and fetch cards strictly for the active set / search (T092).
  if (!catalogBootstrapped) {
    catalogBootstrapped = true;
    await ensureEnergyCards(true);
    renderSetOptions();
  }
  await Promise.all([loadGridCards(false), loadCatalogCards({ silent: true })]);
}

async function activateStreamBag(inventarId) {
  const btn = el("activate-bag-btn");
  btn.disabled = true;
  setStreamError("");
  setStreamStatus("");
  try {
    streamState = await api("/stream/active-bag", {
      method: "PUT",
      body: JSON.stringify({ inventar_id: inventarId }),
    });
    editingCardId = null;
    renderStreamState();
    setStreamStatus(
      `Pose #${streamState.active_bag_id} aktiveret · Sætlås: ${streamState.active_set_code}.`,
    );
    await Promise.all([loadGridCards(false), loadCatalogCards({ silent: true })]);
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
  } finally {
    btn.disabled = activeBags.length === 0;
  }
}

async function closeStreamBag() {
  const btn = el("close-bag-btn");
  btn.disabled = true;
  setStreamError("");
  setStreamStatus("");
  try {
    const res = await api("/stream/active-bag", { method: "DELETE" });
    editingCardId = null;
    await Promise.all([loadStreamState({ refreshCatalog: true }), loadActiveBags()]);
    if (res?.closed_inventar_id != null) {
      setStreamStatus(
        `Pose #${res.closed_inventar_id} lukket fra stream (forbliver ACTIVE på lager).`,
      );
    } else {
      setStreamStatus("Ingen aktiv pose var åben.");
    }
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
  } finally {
    btn.disabled = false;
  }
}

async function updateActiveSet(setCode) {
  const cleaned = setCode.trim();
  if (!cleaned) {
    setStreamError("Indtast en gyldig sætkode (eller vælg All Sets / Auto).");
    return;
  }
  const select = el("stream-set-select");
  const btn = el("stream-set-custom-btn");
  select.disabled = true;
  btn.disabled = true;
  setStreamError("");
  setStreamStatus("");
  try {
    streamState = await api("/stream/active-set", {
      method: "PUT",
      body: JSON.stringify({ set_code: cleaned }),
    });
    if (streamState.active_set_code !== "ALL") {
      discoveredSetCodes.add(streamState.active_set_code);
    }
    el("stream-set-custom").value = "";
    renderStreamState();
    setStreamStatus(
      streamState.active_set_code === "ALL"
        ? "Sætlås sat til All Sets / Auto (ALL)."
        : `Aktiv sætlås sat til ${streamState.active_set_code}.`,
    );
    await Promise.all([loadGridCards(false), loadCatalogCards({ silent: true })]);
  } catch (e) {
    if (e.status !== 401) {
      setStreamError(describeStreamError(e));
      renderSetOptions(); // restore server value in dropdown
    }
  } finally {
    select.disabled = false;
    btn.disabled = false;
  }
}

// --- Catalog lookup & card registration (FR-007 / FR-008) ----------------------

function renderCatalogResults(items) {
  const container = el("catalog-results");
  const empty = el("catalog-empty");
  recordCatalogSuggestions(items);

  if (items.length === 0) {
    container.replaceChildren();
    const activeSet = streamState.active_set_code || "ALL";
    empty.textContent =
      activeSet === "ALL"
        ? "Ingen katalogkort matcher søgningen. Brug manuel fallback nedenfor for ukendte kort."
        : `Ingen katalogkort i sæt "${activeSet}" matcher søgningen. Skift til ALL eller brug manuel fallback.`;
    empty.hidden = false;
    return;
  }

  empty.hidden = true;
  container.replaceChildren(
    ...items.map((item) => {
      const row = document.createElement("div");
      row.className = "catalog-item";

      const main = document.createElement("div");
      main.className = "catalog-item-main";

      const title = document.createElement("div");
      title.className = "catalog-item-title";
      title.textContent = item.name;

      const meta = document.createElement("div");
      meta.className = "catalog-item-meta";
      for (const text of [
        item.univ_kort_id,
        `${item.set_code} #${item.card_number}`,
        item.variant,
      ]) {
        const span = document.createElement("span");
        span.className = "mono";
        span.textContent = text;
        meta.append(span);
      }

      main.append(title, meta);

      const actions = document.createElement("div");
      actions.className = "catalog-item-actions";

      const price = document.createElement("span");
      price.className = "price-tag";
      price.textContent = formatDkk(item.cached_price);

      const addBtn = document.createElement("button");
      addBtn.type = "button";
      addBtn.className = "compact-btn";
      addBtn.textContent = "+ Registrér";
      addBtn.addEventListener("click", () =>
        registerCard({ target: "active", payload: { univ_kort_id: item.univ_kort_id } }, addBtn),
      );

      actions.append(price, addBtn);
      row.append(main, actions);
      return row;
    }),
  );
}

async function loadCatalogCards({ silent = false } = {}) {
  const params = new URLSearchParams();
  const q = el("catalog-query").value.trim();
  const cardNumber = el("catalog-number").value.trim();
  const activeSet = streamState.active_set_code || "ALL";

  if (q) params.set("q", q);
  if (cardNumber) params.set("card_number", cardNumber);
  if (activeSet !== "ALL") params.set("set_code", activeSet);

  const query = params.toString();
  if (!query) {
    renderCatalogResults([]);
    return;
  }
  try {
    const items = await api(`/catalog/cards?${query}`);
    renderCatalogResults(items);
  } catch (e) {
    if (!silent && e.status !== 401) setStreamError(describeStreamError(e));
  }
}

/**
 * Registers a card via either POST /api/v1/stream/cards (target === "active")
 * or POST /api/v1/bags/{inventar_id}/cards (target === "bag:<id>").
 */
async function registerCard({ target, payload }, triggerButton) {
  if (triggerButton) triggerButton.disabled = true;
  setStreamError("");
  setStreamStatus("");

  let endpoint = "/stream/cards";
  if (target && target.startsWith("bag:")) {
    const bagId = Number(target.slice(4));
    if (!Number.isInteger(bagId) || bagId <= 0) {
      setStreamError("Vælg en gyldig pose.");
      if (triggerButton) triggerButton.disabled = false;
      return null;
    }
    endpoint = `/bags/${bagId}/cards`;
  }

  try {
    const registered = await api(endpoint, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const badge = registered.is_hit ? "HIT" : "BULK";
    const priceText =
      registered.cached_price !== null && registered.cached_price !== undefined
        ? formatDkk(registered.cached_price)
        : "ukendt pris";
    setStreamStatus(
      `Registreret: ${registered.card.name} (${badge} · ${priceText}) i pose #${registered.inventar_id}.`,
    );
    await loadStreamState({ silent: true });
    if (payload.manual_card) {
      recordCatalogSuggestions([registered.card]);
      catalogBySet.delete(registered.card.set_code);
      renderSetOptions();
      await Promise.all([loadCatalogCards({ silent: true }), loadGridCards(true)]);
    }
    return registered;
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
    return null;
  } finally {
    if (triggerButton) triggerButton.disabled = false;
  }
}

// --- Stream Event Listeners ----------------------------------------------------

document.querySelectorAll("[data-stream-tab]").forEach((btn) => {
  btn.addEventListener("click", () => setStreamTab(btn.dataset.streamTab));
});

el("stream-refresh-button").addEventListener("click", async () => {
  const btn = el("stream-refresh-button");
  btn.disabled = true;
  setStreamError("");
  try {
    await Promise.all([
      loadCatalogSets(),
      loadOrders(),
      loadStreamState({ refreshCatalog: true }),
      ensureEnergyCards(true),
    ]);
  } finally {
    btn.disabled = false;
  }
});

el("activate-bag-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const bagId = Number(el("stream-bag-select").value);
  if (!Number.isInteger(bagId) || bagId <= 0) {
    setStreamError("Vælg en gyldig ACTIVE pose først.");
    return;
  }
  await activateStreamBag(bagId);
});

el("active-bag-label-btn").addEventListener("click", () => {
  if (streamState.active_bag_id !== null) openLabel(streamState.active_bag_id, { print: true });
});

el("close-bag-btn").addEventListener("click", closeStreamBag);

el("stream-set-select").addEventListener("change", (event) => {
  updateActiveSet(event.target.value);
});

el("custom-set-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await updateActiveSet(el("stream-set-custom").value);
});

el("quick-register-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = el("quick-univ-id");
  const univKortId = input.value.trim();
  if (!univKortId) {
    setStreamError("Indtast et katalog-ID (univ_kort_id), fx sv3pt5-199.");
    return;
  }
  const res = await registerCard(
    { target: "active", payload: { univ_kort_id: univKortId, enforce_set_lock: true } },
    el("quick-register-btn"),
  );
  if (res) {
    input.value = "";
    input.focus();
  }
});

el("catalog-search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadCatalogCards();
});

for (const id of ["catalog-query", "catalog-number"]) {
  el(id).addEventListener("input", () => {
    clearTimeout(catalogSearchDebounce);
    catalogSearchDebounce = setTimeout(() => loadCatalogCards({ silent: true }), 200);
  });
}

el("manual-target-bag").addEventListener("change", (event) => {
  el("manual-enforce-set-lock").checked = event.target.value === "active";
});

el("manual-include-card-data").addEventListener("change", (event) => {
  const checked = event.target.checked;
  el("manual-card-fields").hidden = !checked;
  if (checked && !el("manual-card-set").value && streamState.active_set_code !== "ALL") {
    el("manual-card-set").value = streamState.active_set_code;
  }
});

el("manual-register-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const target = el("manual-target-bag").value || "active";
  const univKortId = el("manual-univ-id").value.trim();
  const hitOverride = el("manual-hit-override").value;
  const enforceSetLock = el("manual-enforce-set-lock").checked;
  const includeManual = el("manual-include-card-data").checked;

  if (!univKortId) {
    setStreamError("Udfyld Katalog-ID (univ_kort_id) i manuel registrering.");
    return;
  }

  const payload = {
    univ_kort_id: univKortId,
    enforce_set_lock: enforceSetLock,
  };

  if (hitOverride === "true") payload.is_hit_override = true;
  else if (hitOverride === "false") payload.is_hit_override = false;

  if (includeManual) {
    const name = el("manual-card-name").value.trim();
    const setCode = el("manual-card-set").value.trim();
    const cardNumber = el("manual-card-number").value.trim();
    const variant = el("manual-card-variant").value.trim() || "NORMAL";
    const imageUrl = el("manual-card-image").value.trim();

    if (!name || !setCode || !cardNumber) {
      setStreamError("Manuelle kortstamdata kræver kortnavn, sætkode og kortnummer.");
      return;
    }
    const manualCard = { name, set_code: setCode, card_number: cardNumber, variant };
    if (imageUrl) manualCard.image_url = imageUrl;
    payload.manual_card = manualCard;
  }

  const res = await registerCard({ target, payload }, el("manual-register-btn"));
  if (res) {
    el("manual-univ-id").value = "";
    el("manual-hit-override").value = "";
    if (includeManual) {
      el("manual-card-name").value = "";
      el("manual-card-number").value = "";
      el("manual-card-variant").value = "NORMAL";
      el("manual-card-image").value = "";
    }
  }
});

el("manual-reset-btn").addEventListener("click", () => {
  el("manual-register-form").reset();
  el("manual-card-fields").hidden = true;
  el("manual-card-variant").value = "NORMAL";
  renderActiveBagSelectors();
});

// --- "Start stream" workflow: order -> pack -> bag (US3 / T084) -----------------

/** Orders with unopened packs first, then by order number. */
function sortedQueue() {
  return [...ordersCache].sort((a, b) => {
    const doneA = orderProgress(a).remaining === 0 ? 1 : 0;
    const doneB = orderProgress(b).remaining === 0 ? 1 : 0;
    return doneA - doneB || a.shopify_order_number - b.shopify_order_number;
  });
}

function renderLiveOrders() {
  const select = el("live-order-select");
  const queue = sortedQueue();
  const activeOrderId = streamState.active_bag?.original_order_id ?? null;
  if (activeOrderId !== null) selectedOrderId = activeOrderId;
  if (!queue.some((order) => order.order_id === selectedOrderId)) {
    selectedOrderId = queue[0]?.order_id ?? null;
  }

  if (queue.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "Ingen ordrer – synkronisér i Ordrekø";
    select.replaceChildren(opt);
  } else {
    select.replaceChildren(
      ...queue.map((order) => {
        const progress = orderProgress(order);
        const opt = document.createElement("option");
        opt.value = String(order.order_id);
        opt.textContent =
          `${progress.remaining === 0 ? "✓ " : ""}#${order.shopify_order_number} · ` +
          `${order.customer.name} · ${progress.opened}/${order.pack_count} åbnet`;
        return opt;
      }),
    );
    select.value = String(selectedOrderId);
  }
  // While a bag is live the order is fixed: close the bag before switching.
  select.disabled = queue.length === 0 || activeOrderId !== null;
  renderLivePacks();
}

function renderLivePacks() {
  const container = el("live-packs");
  const info = el("live-order-info");
  const hint = el("live-orders-hint");
  const order = ordersCache.find((o) => o.order_id === selectedOrderId);
  const activeId = streamState.active_bag_id;

  if (!order) {
    container.replaceChildren();
    info.textContent = "";
    hint.textContent = "Synkronisér ordrer i Ordrekø for at komme i gang.";
    el("custom-bag-btn").disabled = true;
    el("next-order-btn").hidden = true;
    return;
  }

  const progress = orderProgress(order);
  info.textContent =
    `${ownerLabel(order.customer)} · ${progress.opened}/${order.pack_count} pakker åbnet`;
  const groups = progress.perLine.map(({ line, opened }) => buildPackGroup(order, line, opened));
  if (progress.custom.length > 0) {
    groups.push(
      buildPackGroup(
        order,
        { product_title: "Custom-poser", set_code: null, pack_count: progress.custom.length, custom: true },
        progress.custom,
      ),
    );
  }
  container.replaceChildren(...groups);

  el("custom-bag-btn").disabled = activeId !== null;
  const nextOrder = sortedQueue().find(
    (o) => o.order_id !== order.order_id && orderProgress(o).remaining > 0,
  );
  el("next-order-btn").hidden = !(progress.remaining === 0 && activeId === null && nextOrder);
  if (activeId !== null) {
    hint.textContent = `Pose #${activeId} er live. Registrér kortene, og tryk “Luk pose”, før næste pakke åbnes.`;
  } else if (progress.remaining > 0) {
    hint.textContent = "Klik på en uåbnet pakke: posen oprettes, aktiveres og låses til pakkens sæt.";
  } else if (nextOrder) {
    hint.textContent = "Alle pakker i ordren er åbnet. Gå videre til næste ordre.";
  } else {
    hint.textContent = "Alle pakker i køen er åbnet. 🎉";
  }
}

function buildPackGroup(order, line, openedBags) {
  const activeId = streamState.active_bag_id;
  const group = document.createElement("div");
  group.className = "pack-group";

  const head = document.createElement("div");
  head.className = "pack-group-head";
  const title = document.createElement("strong");
  title.textContent = line.product_title;
  const meta = document.createElement("span");
  meta.className = "pack-group-meta";
  meta.append(
    pill(line.custom ? "Custom" : line.set_code ?? "Mystery", line.set_code ? "pill-set" : "pill-muted"),
    document.createTextNode(` ${openedBags.length}/${line.pack_count}`),
  );
  head.append(title, meta);

  const tiles = document.createElement("div");
  tiles.className = "pack-tiles";
  for (const bag of openedBags) {
    const tile = document.createElement("button");
    tile.type = "button";
    const isLive = bag.inventar_id === activeId;
    tile.className = `pack-tile is-opened${isLive ? " is-live" : ""}${bag.status === "EMPTY" ? " is-empty" : ""}`;
    const name = document.createElement("strong");
    name.textContent = `Pose #${bag.inventar_id}`;
    const state = document.createElement("span");
    state.textContent = isLive ? "LIVE" : bag.status === "EMPTY" ? "Tom" : "Åbnet · aktivér";
    tile.append(name, state);
    tile.disabled = isLive || bag.status !== "ACTIVE" || activeId !== null;
    tile.title = isLive ? "Posen er live" : "Aktivér posen igen (fx for at tilføje glemte kort)";
    tile.addEventListener("click", () => activateStreamBag(bag.inventar_id));
    tiles.append(tile);
  }
  if (!line.custom) {
    const remaining = Math.max(0, line.pack_count - openedBags.length);
    for (let k = 0; k < remaining; k += 1) {
      const tile = document.createElement("button");
      tile.type = "button";
      tile.className = "pack-tile is-unopened";
      const name = document.createElement("strong");
      name.textContent = `Pakke ${openedBags.length + k + 1}`;
      const state = document.createElement("span");
      state.textContent = "Åbn & aktivér";
      tile.append(name, state);
      tile.disabled = activeId !== null;
      tile.addEventListener("click", () => openPack(order, line, tile));
      tiles.append(tile);
    }
  }
  group.append(head, tiles);
  return group;
}

async function openPack(order, line, tile) {
  if (streamState.active_bag_id !== null) {
    setStreamError(`Luk pose #${streamState.active_bag_id}, før næste pakke åbnes.`);
    return;
  }
  await createBag(order.order_id, tile, {
    orderItemId: line.legacy ? null : line.order_item_id,
    activate: true,
  });
}

el("live-order-select").addEventListener("change", (event) => {
  selectedOrderId = Number(event.target.value) || null;
  setStreamError("");
  renderLivePacks();
});

el("custom-bag-btn").addEventListener("click", (event) => {
  if (selectedOrderId === null) return;
  createBag(selectedOrderId, event.currentTarget, { activate: true });
});

el("next-order-btn").addEventListener("click", () => {
  const current = selectedOrderId;
  const next = sortedQueue().find((o) => o.order_id !== current && orderProgress(o).remaining > 0);
  if (next) {
    selectedOrderId = next.order_id;
    renderLiveOrders();
  }
});

el("start-stream-button").addEventListener("click", () => {
  const first = sortedQueue().find((o) => orderProgress(o).remaining > 0);
  if (first && streamState.active_bag_id === null) selectedOrderId = first.order_id;
  setStreamTab("live");
});

// --- Visual card grid + Energy bar (US3 / T084, D2, per-set queries T092) ----

async function ensureEnergyCards(force = false) {
  if (energyCards !== null && !force) return energyCards;
  try {
    const items = await api(`/catalog/cards?set_code=${encodeURIComponent(ENERGY_SET)}`);
    energyCards = Array.isArray(items) ? items : [];
    recordCatalogSuggestions(energyCards);
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
    energyCards = energyCards ?? [];
  }
  renderEnergyBar();
  return energyCards;
}

async function ensureSetCards(setCode, force = false) {
  if (!setCode || setCode === "ALL") return [];
  if (catalogBySet.has(setCode) && !force) return catalogBySet.get(setCode);
  gridLoading = true;
  renderCardGrid();
  try {
    const items = await api(`/catalog/cards?set_code=${encodeURIComponent(setCode)}`);
    const list = Array.isArray(items) ? items : [];
    catalogBySet.set(setCode, list);
    recordCatalogSuggestions(list);
    return list;
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
    return catalogBySet.get(setCode) ?? [];
  } finally {
    gridLoading = false;
    renderCardGrid();
  }
}

async function loadGridCards(force = false) {
  const activeSet = streamState.active_set_code || "ALL";
  if (activeSet !== "ALL") {
    await ensureSetCards(activeSet, force);
    return;
  }
  const term = el("grid-filter").value.trim();
  if (!term) {
    gridSearchCards = [];
    renderCardGrid();
    return;
  }
  gridLoading = true;
  renderCardGrid();
  try {
    const items = await api(`/catalog/cards?q=${encodeURIComponent(term)}`);
    gridSearchCards = Array.isArray(items) ? items : [];
    recordCatalogSuggestions(gridSearchCards);
  } catch (e) {
    if (e.status !== 401) setStreamError(describeStreamError(e));
    gridSearchCards = [];
  } finally {
    gridLoading = false;
    renderCardGrid();
  }
}

function countByUniv(cards) {
  const counts = new Map();
  for (const item of cards) counts.set(item.univ_kort_id, (counts.get(item.univ_kort_id) ?? 0) + 1);
  return counts;
}

function cardPlaceholder(card) {
  const box = document.createElement("span");
  box.className = "grid-card-placeholder";
  box.textContent = `${card.set_code} #${card.card_number}`;
  return box;
}

function buildGridTile(card, count, enabled, { energy = false } = {}) {
  const tile = document.createElement("button");
  tile.type = "button";
  tile.className = energy ? "grid-card energy-card" : "grid-card";
  tile.disabled = !enabled;
  tile.title =
    `${card.name} · ${card.set_code} #${card.card_number} · ${card.variant} · ${formatDkk(card.cached_price)}` +
    (enabled ? " – klik for at registrere" : "");

  const imageUrl = safeImageUrl(card.image_url);
  if (imageUrl) {
    const img = document.createElement("img");
    img.src = imageUrl;
    img.alt = "";
    img.loading = "lazy";
    img.addEventListener("error", () => img.replaceWith(cardPlaceholder(card)), { once: true });
    tile.append(img);
  } else {
    tile.append(cardPlaceholder(card));
  }

  const caption = document.createElement("span");
  caption.className = "grid-card-caption";
  const name = document.createElement("span");
  name.className = "grid-card-name";
  name.textContent = energy ? card.name.replace(/^Basic\s+/i, "").replace(/\s+Energy$/i, "") : card.name;
  caption.append(name);
  if (!energy) {
    const meta = document.createElement("span");
    meta.className = "grid-card-meta mono";
    meta.textContent = `#${card.card_number} · ${formatDkk(card.cached_price)}`;
    caption.append(meta);
  }
  tile.append(caption);

  if (count > 0) {
    const badge = document.createElement("span");
    badge.className = "grid-card-count";
    badge.textContent = `×${count}`;
    badge.title = `${count} i den aktive pose`;
    tile.append(badge);
  }
  tile.addEventListener("click", () =>
    registerCard(
      { target: "active", payload: { univ_kort_id: card.univ_kort_id, enforce_set_lock: true } },
      tile,
    ),
  );
  return tile;
}

function renderCardGrid() {
  const grid = el("card-grid");
  const empty = el("card-grid-empty");
  const activeSet = streamState.active_set_code || "ALL";
  const hasBag = streamState.active_bag_id !== null;
  const term = el("grid-filter").value.trim().toLowerCase();
  const counts = countByUniv(streamState.active_bag?.cards ?? []);

  const source = activeSet === "ALL" ? gridSearchCards : (catalogBySet.get(activeSet) ?? []);
  let cards = source.filter((card) => card.set_code !== ENERGY_SET);
  if (activeSet !== "ALL" && term) {
    cards = cards.filter((card) =>
      `${card.name} ${card.card_number} ${card.univ_kort_id}`.toLowerCase().includes(term),
    );
  }
  cards.sort(
    (a, b) =>
      a.set_code.localeCompare(b.set_code) ||
      a.card_number.localeCompare(b.card_number, undefined, { numeric: true }),
  );
  grid.classList.toggle("is-disabled", !hasBag);
  grid.replaceChildren(...cards.map((card) => buildGridTile(card, counts.get(card.univ_kort_id) ?? 0, hasBag)));

  let message = "";
  if (gridLoading) message = "Indlæser kort…";
  else if (!hasBag) message = "Åbn en pakke i trin 1 for at registrere kort.";
  else if (activeSet === "ALL" && !term) {
    message = "Vælg et aktivt sæt eller skriv i søgefeltet for at hente kort.";
  } else if (cards.length === 0) {
    message =
      activeSet === "ALL"
        ? "Ingen kort matcher søgningen."
        : `Ingen kort i sæt ${activeSet} matcher. Brug “Avanceret” → manuel fallback til ukendte kort.`;
  }
  empty.textContent = message;
  empty.hidden = !message;
}

function renderEnergyBar() {
  const bar = el("energy-bar");
  const hasBag = streamState.active_bag_id !== null;
  const counts = countByUniv(streamState.active_bag?.cards ?? []);
  const energy = (energyCards ?? [])
    .slice()
    .sort((a, b) => a.card_number.localeCompare(b.card_number, undefined, { numeric: true }));
  bar.replaceChildren(
    ...energy.map((card) =>
      buildGridTile(card, counts.get(card.univ_kort_id) ?? 0, hasBag, { energy: true }),
    ),
  );
}

el("grid-filter").addEventListener("input", () => {
  if ((streamState.active_set_code || "ALL") === "ALL") {
    clearTimeout(gridSearchDebounce);
    gridSearchDebounce = setTimeout(() => loadGridCards(false), 250);
  } else {
    renderCardGrid();
  }
});

// --- Local MJPEG camera preview from scanner_adapter (US3 / D3) -----------------

const PREVIEW_URL_KEY = "pmo-preview-url"; // a non-secret UI preference
const DEFAULT_PREVIEW_URL = "http://localhost:8090";
const LOCAL_PREVIEW_RE = /^http:\/\/(localhost|127\.0\.0\.1)(:\d{1,5})?$/;
const CAMERA_POLL_MS = 1500;

function loadPreviewUrl() {
  try {
    const stored = localStorage.getItem(PREVIEW_URL_KEY);
    return stored && LOCAL_PREVIEW_RE.test(stored) ? stored : DEFAULT_PREVIEW_URL;
  } catch {
    return DEFAULT_PREVIEW_URL;
  }
}

let previewUrl = loadPreviewUrl();
let cameraTimer = null;
let cameraOnline = false;
let cameraLastRegistered = null;

function startCameraPreview() {
  el("camera-url").value = previewUrl;
  if (cameraTimer === null) {
    pollCamera();
    cameraTimer = setInterval(pollCamera, CAMERA_POLL_MS);
  }
}

function stopCameraPreview() {
  if (cameraTimer !== null) {
    clearInterval(cameraTimer);
    cameraTimer = null;
  }
  setCameraOnline(false); // closes the MJPEG connection
}

async function pollCamera() {
  if (document.hidden || !getToken()) return;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 1200);
  try {
    const res = await fetch(`${previewUrl}/status`, { signal: controller.signal, cache: "no-store" });
    if (!res.ok) throw new Error(`status ${res.status}`);
    const status = await res.json();
    setCameraOnline(true, status);
    // A card registered by the scanner: refresh the bag right away instead of waiting for polling.
    if (status.last_registered && status.last_registered !== cameraLastRegistered) {
      const first = cameraLastRegistered === null;
      cameraLastRegistered = status.last_registered;
      if (!first) loadStreamState({ silent: true });
    }
  } catch {
    setCameraOnline(false);
  } finally {
    clearTimeout(timeout);
  }
}

function setCameraOnline(online, status = null) {
  const img = el("camera-img");
  const statePill = el("camera-state");
  if (online) {
    if (!cameraOnline || !img.getAttribute("src")) img.src = `${previewUrl}/stream.mjpg`;
    img.hidden = false;
    el("camera-offline").hidden = true;
    statePill.textContent = "LIVE";
    statePill.className = "pill pill-live";
    if (status) {
      const parts = [`${status.status} · ${status.streak}/${status.required_frames}`];
      if (status.candidate_univ_kort_id) parts.push(status.candidate_univ_kort_id);
      if (status.last_registered) parts.push(`sidst: ${status.last_registered}`);
      el("camera-status-line").textContent = parts.join(" · ");
    }
  } else {
    img.removeAttribute("src");
    img.hidden = true;
    el("camera-offline").hidden = false;
    statePill.textContent = "Offline";
    statePill.className = "pill pill-idle";
    el("camera-status-line").textContent = "";
  }
  cameraOnline = online;
}

el("camera-img").addEventListener("error", () => {
  if (el("camera-img").getAttribute("src")) setCameraOnline(false);
});
el("camera-retry").addEventListener("click", () => pollCamera());
el("camera-url-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const value = el("camera-url").value.trim().replace(/\/+$/, "");
  if (!LOCAL_PREVIEW_RE.test(value)) {
    setStreamError("Preview-URL skal være en lokal adresse, fx http://localhost:8090.");
    return;
  }
  previewUrl = value;
  try {
    localStorage.setItem(PREVIEW_URL_KEY, value);
  } catch {
    /* storage blocked: the URL then lasts until reload */
  }
  setStreamError("");
  setCameraOnline(false);
  pollCamera();
});

// --- Auth actions (US9) --------------------------------------------------------

function setLoginError(message) {
  const box = el("login-error");
  box.textContent = message;
  box.hidden = !message;
}

async function login(email, password) {
  const result = await api("/auth/tokens", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  saveSession({ access_token: result.access_token, user: result.user });
}

function logout(notice) {
  stopStreamPolling();
  stopCameraPreview();
  clearSession();
  editingCardId = null;
  catalogBootstrapped = false;
  streamState = { active_bag_id: null, active_set_code: "ALL", active_bag: null };
  activeBags = [];
  allBags = [];
  catalogSets = [];
  discoveredSetCodes = new Set();
  ordersCache = [];
  catalogBySet = new Map();
  energyCards = null;
  gridSearchCards = [];
  gridLoading = false;
  selectedOrderId = null;
  usersById = new Map();
  resetRequestForm();
  clearSearchCustomer();
  closeAllModals();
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
      const customer = usersById.get(shipment.user_id);
      for (const text of [
        `#${shipment.shipment_id}`,
        customer ? ownerLabel(customer) : `#${shipment.user_id}`,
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

async function cancelShipment(shipmentId) {
  const ok = await confirmDialog({
    title: `Annullér forsendelse #${shipmentId}?`,
    text: "Kortene frigives tilbage til lageret (IN_VAULT).",
    okLabel: "Annullér forsendelse",
    danger: true,
  });
  if (!ok) return;
  const result = await fulfil(() =>
    api("/requests/cancel", { method: "POST", body: JSON.stringify({ shipment_id: shipmentId }) }),
  );
  if (!result) return;
  setFulfilStatus(`Forsendelse #${shipmentId} annulleret – ${result.released_cards} kort frigivet.`);
  closeModal("picklist-modal");
  loadShipments();
  if (reqCustomer) loadReqCards();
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
  el("picklist-title").textContent =
    `Plukliste – forsendelse #${list.shipment_id} (${STATUS_LABELS[list.status] ?? list.status})`;
  const cardCount = list.groups.reduce((sum, group) => sum + group.cards.length, 0);
  const owner = list.groups[0]?.cards[0]?.owner;
  el("picklist-meta").textContent =
    `${owner ? `${ownerLabel(owner)} · ` : ""}${cardCount} kort fra ${list.groups.length} ` +
    `pose${list.groups.length === 1 ? "" : "r"} (sorteret efter InventarID)`;

  el("picklist-groups").replaceChildren(
    ...list.groups.map((group) => {
      const box = document.createElement("div");
      box.className = `pick-group${group.take_whole_bag ? " is-whole" : ""}`;
      const heading = document.createElement("h4");
      heading.textContent = group.instruction; // "Tag hele pose #ID" or "Tag N kort fra pose #ID"
      box.append(heading);
      if (group.take_whole_bag) {
        const note = document.createElement("p");
        note.className = "hint";
        note.textContent = `Hele posen (${group.cards.length} kort) sendes samlet – kortene skal ikke tælles ud.`;
        box.append(note);
      } else {
        // Shared bag: only these cards are the customer's, so they are listed with images.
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
    tracking.setAttribute("aria-label", "Track & trace");
    actions.append(
      tracking,
      button("Bekræft afsendt", () => updateShipment(shipmentId, "SHIPPED", tracking.value.trim())),
    );
  }
  if (list.status === "REQUESTED" || list.status === "PICKING") {
    actions.append(button("Annullér forsendelse", () => cancelShipment(shipmentId), "secondary"));
  }
  openModal("picklist-modal", el("picklist-close"));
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
    closeModal("picklist-modal");
    loadBrowse();
  } else {
    setFulfilStatus(`Forsendelse #${shipmentId}: ${STATUS_LABELS[status] ?? status}.`);
    closeModal("picklist-modal");
    await openPicklist(shipmentId);
  }
  loadShipments();
}

el("shipments-refresh").addEventListener("click", loadShipments);
el("picklist-close").addEventListener("click", () => closeModal("picklist-modal"));


// --- Warehouse Search: bag lookup by InventarID/QR and customer search (US4) --------

const CARD_STATUS_LABELS = {
  IN_VAULT: "På lager",
  LOCKED_IN_TRADE: "Låst i bytte",
  PENDING_SHIPMENT: "Afventer forsendelse",
  SHIPPED: "Afsendt",
};

const BAG_STATUS_LABELS = { ACTIVE: "Aktiv", EMPTY: "Tom" };

function setSearchBanner(message) {
  const box = el("search-banner");
  box.textContent = message;
  box.hidden = !message;
}

/** A USB QR scanner types the label's payload (the decimal InventarID) plus Enter. */
function parseInventarId(raw) {
  const match = /^#?\s*(\d{1,18})$/.exec(raw.trim());
  return match ? Number(match[1]) : null;
}

function queryString(params) {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== "" && value !== null && value !== undefined) qs.set(key, value);
  }
  const text = qs.toString();
  return text ? `?${text}` : "";
}

function textCell(text) {
  const cell = document.createElement("td");
  cell.textContent = text; // never HTML
  return cell;
}

function pill(text, className) {
  const span = document.createElement("span");
  span.className = `pill ${className}`;
  span.textContent = text;
  return span;
}

function ownerLabel(owner) {
  return owner.twitch_name ? `${owner.name} (${owner.twitch_name})` : owner.name;
}

function cardStatusCell(item) {
  const cell = document.createElement("td");
  const row = document.createElement("span");
  row.className = "status-badge-row";
  row.append(pill(CARD_STATUS_LABELS[item.status] ?? item.status, "badge-status"));
  if (item.owner.role === "SYSTEM_DONATION") row.append(pill("Doneret", "pill-muted"));
  cell.append(row);
  return cell;
}

function hitCell(isHit) {
  const cell = document.createElement("td");
  cell.append(pill(isHit ? "HIT" : "BULK", isHit ? "badge-hit" : "badge-bulk"));
  return cell;
}

function cardSetLabel(card) {
  return `${card.set_code} #${card.card_number}`;
}

/** Card name as a link that opens the ownership history popup. */
function cardNameCell(item, withVariant = false) {
  const cell = document.createElement("td");
  const text = withVariant ? `${item.card.name} · ${item.card.variant}` : item.card.name;
  const link = button(text, () => openCardHistory(item.unik_kort_id), "link");
  link.title = "Vis ejerskabshistorik";
  cell.append(link);
  return cell;
}

/** Runs a search call; shows server errors in the banner (a 401 already logged us out). */
async function searchCall(action) {
  setSearchBanner("");
  try {
    return await action();
  } catch (e) {
    if (e.status !== 401) setSearchBanner(e.message);
    return undefined;
  }
}

function renderBagResult(bag) {
  el("bag-result-title").textContent = `Pose #${bag.inventar_id}`;
  const status = el("bag-result-status");
  status.textContent = BAG_STATUS_LABELS[bag.status] ?? bag.status;
  status.className = `pill ${bag.status === "ACTIVE" ? "pill-live" : "pill-idle"}`;

  const owners = new Set(bag.cards.map((c) => c.owner.user_id));
  const created = bag.created_at ? new Date(bag.created_at).toLocaleDateString("da-DK") : "—";
  el("bag-result-owner").textContent = bag.original_owner
    ? `Original ejer: ${ownerLabel(bag.original_owner)} · Ordre #${bag.shopify_order_number}`
    : `Ordre #${bag.shopify_order_number}`;
  el("bag-result-meta").textContent =
    `Sæt: ${bag.set_code ?? bag.order_set_code ?? "—"} · ` +
    `Oprettet ${created} · ${bag.cards.length} kort · ${owners.size} nuværende ejer${owners.size === 1 ? "" : "e"}`;

  el("bag-result-body").replaceChildren(
    ...bag.cards.map((item) => {
      const row = document.createElement("tr");
      row.append(
        cardNameCell(item),
        textCell(cardSetLabel(item.card)),
        textCell(item.card.variant),
        textCell(ownerLabel(item.owner)),
        cardStatusCell(item),
        hitCell(item.is_hit),
      );
      return row;
    }),
  );
  el("bag-result-table").hidden = bag.cards.length === 0;
  el("bag-result-empty").hidden = bag.cards.length > 0;
  el("bag-result").hidden = false;
}

async function lookupBag(inventarId) {
  const qs = queryString({
    card_status: el("bag-search-card-status").value,
    donated: el("bag-search-donated").value,
  });
  setSearchBanner("");
  try {
    renderBagResult(await api(`/bags/${inventarId}${qs}`));
  } catch (e) {
    el("bag-result").hidden = true;
    if (e.status === 404) setSearchBanner(`Pose #${inventarId} blev ikke fundet.`);
    else if (e.status !== 401) setSearchBanner(e.message);
  }
}

async function submitBagSearch(event) {
  event.preventDefault();
  const input = el("bag-search-id");
  const inventarId = parseInventarId(input.value);
  if (inventarId === null) {
    setSearchBanner("Angiv et gyldigt InventarID (kun tal), eller scan posens QR-kode.");
    el("bag-result").hidden = true;
    return;
  }
  await lookupBag(inventarId);
  input.select(); // ready for the next QR scan
}

function renderCardResults(items, term) {
  el("card-results-title").textContent = term
    ? `Kort for “${term}” (${items.length})`
    : `Kort (${items.length})`;
  el("card-results-body").replaceChildren(
    ...items.map((item) => {
      const row = document.createElement("tr");
      const bagCell = document.createElement("td");
      bagCell.append(
        button(`#${item.inventar_id}`, () => {
          el("bag-search-id").value = String(item.inventar_id);
          lookupBag(item.inventar_id);
        }, "link"),
      );
      row.append(
        bagCell,
        textCell(BAG_STATUS_LABELS[item.bag_status] ?? item.bag_status),
        cardNameCell(item, true),
        textCell(cardSetLabel(item.card)),
        textCell(ownerLabel(item.owner)),
        cardStatusCell(item),
        hitCell(item.is_hit),
      );
      return row;
    }),
  );
  el("card-results-table").hidden = items.length === 0;
  el("card-results-empty").hidden = items.length > 0;
  el("card-results").hidden = false;
}

let searchSelectedCustomer = null;
let searchCustomerOptions = [];
let searchActiveOption = -1;
let searchCustomerTimer = null;

function closeSearchCustomerOptions() {
  el("search-customer-options").hidden = true;
  const input = el("customer-search-term");
  input.setAttribute("aria-expanded", "false");
  input.removeAttribute("aria-activedescendant");
  searchActiveOption = -1;
}

function renderSearchCustomerOptions() {
  const list = el("search-customer-options");
  if (searchCustomerOptions.length === 0) {
    const li = document.createElement("li");
    li.className = "customer-option is-empty";
    li.textContent = "Ingen kunder matcher.";
    list.replaceChildren(li);
  } else {
    list.replaceChildren(
      ...searchCustomerOptions.map((user, index) => {
        const li = document.createElement("li");
        li.id = `search-customer-option-${index}`;
        li.className = `customer-option${index === searchActiveOption ? " is-active" : ""}`;
        li.setAttribute("role", "option");
        li.setAttribute("aria-selected", String(index === searchActiveOption));
        const name = document.createElement("strong");
        name.textContent = ownerLabel(user);
        const meta = document.createElement("span");
        meta.className = "meta-text";
        meta.textContent = `#${user.user_id} · ${user.email}`;
        li.append(name, meta);
        li.addEventListener("mousedown", (event) => {
          event.preventDefault();
          selectSearchCustomer(user);
        });
        return li;
      }),
    );
  }
  list.hidden = false;
  const input = el("customer-search-term");
  input.setAttribute("aria-expanded", "true");
  if (searchActiveOption >= 0) {
    input.setAttribute("aria-activedescendant", `search-customer-option-${searchActiveOption}`);
  } else {
    input.removeAttribute("aria-activedescendant");
  }
}

async function fetchSearchCustomers() {
  const q = el("customer-search-term").value.trim();
  try {
    searchCustomerOptions = (await api(`/users${queryString({ role: "CUSTOMER", q })}`)).slice(0, 25);
  } catch (e) {
    if (e.status !== 401) setSearchBanner(e.message);
    return;
  }
  searchActiveOption = searchCustomerOptions.length > 0 ? 0 : -1;
  if (document.activeElement === el("customer-search-term")) renderSearchCustomerOptions();
}

function selectSearchCustomer(user) {
  searchSelectedCustomer = user;
  closeSearchCustomerOptions();
  el("search-customer-label").textContent = `${ownerLabel(user)} · #${user.user_id}`;
  el("search-customer-selected").hidden = false;
  el("customer-search-term").hidden = true;
  runCustomerCardSearch();
}

function clearSearchCustomer() {
  searchSelectedCustomer = null;
  searchCustomerOptions = [];
  el("customer-search-term").value = "";
  el("customer-search-term").hidden = false;
  el("search-customer-selected").hidden = true;
  closeSearchCustomerOptions();
}

async function runCustomerCardSearch() {
  const chosen = searchSelectedCustomer;
  const term = chosen
    ? (chosen.twitch_name || chosen.name)
    : el("customer-search-term").value.trim();
  const displayLabel = chosen ? ownerLabel(chosen) : term;
  const qs = queryString({
    customer: term,
    bag_status: el("customer-search-bag-status").value,
    card_status: el("customer-search-card-status").value,
    donated: el("customer-search-donated").value,
  });
  const items = await searchCall(() => api(`/cards${qs}`));
  if (!items) return;
  const filtered = chosen
    ? items.filter((item) => item.owner?.user_id === chosen.user_id)
    : items;
  renderCardResults(filtered, displayLabel);
}

async function submitCustomerSearch(event) {
  event.preventDefault();
  closeSearchCustomerOptions();
  await runCustomerCardSearch();
}

el("customer-search-term").addEventListener("input", () => {
  clearTimeout(searchCustomerTimer);
  searchCustomerTimer = setTimeout(fetchSearchCustomers, 200);
});
el("customer-search-term").addEventListener("focus", () => fetchSearchCustomers());
el("customer-search-term").addEventListener("blur", () => closeSearchCustomerOptions());
el("customer-search-term").addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    if (searchCustomerOptions.length === 0) return;
    event.preventDefault();
    const step = event.key === "ArrowDown" ? 1 : -1;
    searchActiveOption =
      (searchActiveOption + step + searchCustomerOptions.length) % searchCustomerOptions.length;
    renderSearchCustomerOptions();
  } else if (event.key === "Enter" && !el("search-customer-options").hidden) {
    if (searchActiveOption >= 0 && searchCustomerOptions[searchActiveOption]) {
      event.preventDefault();
      selectSearchCustomer(searchCustomerOptions[searchActiveOption]);
    }
  } else if (event.key === "Escape" && !el("search-customer-options").hidden) {
    event.stopPropagation();
    closeSearchCustomerOptions();
  }
});
el("search-customer-clear").addEventListener("click", () => {
  clearSearchCustomer();
  el("customer-search-term").focus();
});
for (const filterId of [
  "customer-search-bag-status",
  "customer-search-card-status",
  "customer-search-donated",
]) {
  el(filterId).addEventListener("change", () => {
    if (searchSelectedCustomer) runCustomerCardSearch();
  });
}

el("bag-search-form").addEventListener("submit", submitBagSearch);
el("customer-search-form").addEventListener("submit", submitCustomerSearch);


// --- Vault overview (graph-free) & persisted settings (US5) ------------------------

const DAY_MS = 24 * 60 * 60 * 1000;
let currentSettings = null;

function setOverviewBanner(message) {
  const box = el("overview-banner");
  box.textContent = message;
  box.hidden = !message;
}

function setSettingsMessage(error, ok) {
  el("settings-error").textContent = error;
  el("settings-error").hidden = !error;
  el("settings-status").textContent = ok;
  el("settings-status").hidden = !ok;
}

function renderVaultOverview(overview) {
  el("stat-in-vault").textContent = String(overview.total_in_vault_cards);
  el("stat-active-bags").textContent = String(overview.active_bags_count);
  el("stat-customers").textContent = String(overview.affected_customers_count);

  const days = overview.older_than_days_threshold;
  const isDefault = currentSettings && el("aging-days").value === "";
  el("aging-title").textContent =
    `Kort på lager i mere end ${days} dage${isDefault ? " (standard)" : ""} · ${overview.aging_cards.length}`;

  const now = Date.now();
  el("aging-body").replaceChildren(
    ...overview.aging_cards.map((item) => {
      const created = new Date(item.created_at);
      const row = document.createElement("tr");
      const bagCell = document.createElement("td");
      bagCell.append(
        button(`#${item.inventar_id}`, () => {
          el("bag-search-id").value = String(item.inventar_id);
          lookupBag(item.inventar_id);
          el("warehouse-search").scrollIntoView({ behavior: "smooth" });
        }, "link"),
      );
      row.append(
        bagCell,
        cardNameCell(item, true),
        textCell(cardSetLabel(item.card)),
        textCell(ownerLabel(item.owner)),
        textCell(created.toLocaleDateString("da-DK")),
        textCell(String(Math.floor((now - created.getTime()) / DAY_MS))),
        hitCell(item.is_hit),
      );
      return row;
    }),
  );
  el("aging-table").hidden = overview.aging_cards.length === 0;
  el("aging-empty").hidden = overview.aging_cards.length > 0;
}

/** Days field: empty = use the persisted default; otherwise a whole number 0..36500. */
function readAgingOverride() {
  const raw = el("aging-days").value.trim();
  if (raw === "") return { ok: true, value: null };
  const value = Number(raw);
  if (!Number.isInteger(value) || value < 0 || value > 36500) return { ok: false };
  return { ok: true, value };
}

async function loadVaultOverview() {
  const override = readAgingOverride();
  if (!override.ok) {
    setOverviewBanner("Antal dage skal være et helt tal mellem 0 og 36500.");
    return;
  }
  setOverviewBanner("");
  try {
    renderVaultOverview(await api(`/vault/overview${queryString({ older_than_days: override.value })}`));
  } catch (e) {
    if (e.status !== 401) setOverviewBanner(e.message);
  }
}

function renderSettings(settings) {
  currentSettings = settings;
  el("settings-bulk").value = Number(settings.bulk_threshold_dkk).toFixed(2);
  el("settings-aging").value = String(settings.vault_aging_days);
  el("aging-days").placeholder = `Standard: ${settings.vault_aging_days}`;
}

async function loadSettings() {
  try {
    renderSettings(await api("/settings"));
  } catch (e) {
    if (e.status !== 401) setSettingsMessage(e.message, "");
  }
}

async function saveSettings(event) {
  event.preventDefault();
  setSettingsMessage("", "");
  const bulk = Number(el("settings-bulk").value.replace(",", "."));
  const aging = Number(el("settings-aging").value);
  if (el("settings-bulk").value.trim() === "" || !Number.isFinite(bulk) || bulk < 0 || bulk > 99999999.99) {
    setSettingsMessage("Bulk-grænsen skal være et tal fra 0 og op (DKK).", "");
    return;
  }
  if (el("settings-aging").value.trim() === "" || !Number.isInteger(aging) || aging < 0 || aging > 36500) {
    setSettingsMessage("Standard liggetid skal være et helt antal dage mellem 0 og 36500.", "");
    return;
  }
  const saveBtn = el("settings-save");
  saveBtn.disabled = true;
  try {
    const saved = await api("/settings", {
      method: "PATCH",
      body: JSON.stringify({ bulk_threshold_dkk: bulk, vault_aging_days: aging }),
    });
    renderSettings(saved);
    setSettingsMessage("", "Indstillingerne er gemt.");
    await loadVaultOverview();
  } catch (e) {
    if (e.status !== 401) setSettingsMessage(e.message, "");
  } finally {
    saveBtn.disabled = false;
  }
}

el("aging-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadVaultOverview();
});
el("aging-reset").addEventListener("click", () => {
  el("aging-days").value = "";
  loadVaultOverview();
});
el("overview-refresh").addEventListener("click", loadVaultOverview);
el("settings-form").addEventListener("submit", saveSettings);


// --- Ownership history popup (US4 / T085) ----------------------------------------

const EVENT_LABELS = {
  INIT: "Registreret på lager",
  TRADE: "Bytte",
  BUYBACK: "Opkøb (store credit)",
  DONATION: "Doneret",
  SHIPMENT: "Afsendt",
};

function setHistoryBanner(message) {
  const box = el("history-banner");
  box.textContent = message;
  box.hidden = !message;
}

async function openCardHistory(unikKortId) {
  setHistoryBanner("");
  el("history-title").textContent = "Ejerskabshistorik";
  el("history-card").replaceChildren();
  el("history-events").replaceChildren();
  openModal("history-modal", el("history-close"));
  try {
    renderCardHistory(await api(`/cards/${encodeURIComponent(unikKortId)}/history`));
  } catch (e) {
    if (e.status === 404) setHistoryBanner("Kortet blev ikke fundet.");
    else if (e.status !== 401) setHistoryBanner(e.message);
  }
}

function definition(term, value, mono = false) {
  const wrap = document.createElement("div");
  const dt = document.createElement("dt");
  dt.textContent = term;
  const dd = document.createElement("dd");
  dd.textContent = value;
  if (mono) dd.className = "mono";
  wrap.append(dt, dd);
  return wrap;
}

function renderCardHistory(history) {
  const card = history.card;
  el("history-title").textContent = `${card.name} · ${card.set_code} #${card.card_number}`;

  const box = el("history-card");
  const imageUrl = safeImageUrl(card.image_url);
  if (imageUrl) {
    const img = document.createElement("img");
    img.src = imageUrl;
    img.alt = card.name;
    img.className = "history-img";
    box.append(img);
  }
  const facts = document.createElement("dl");
  facts.className = "history-facts";
  facts.append(
    definition("Status", CARD_STATUS_LABELS[history.status] ?? history.status),
    definition("Nuværende ejer", ownerLabel(history.current_owner)),
    definition("Pose", `#${history.inventar_id}`),
    definition("Variant", card.variant),
    definition("Pris (cache)", formatDkk(card.cached_price)),
    definition("Kort-ID", history.unik_kort_id, true),
  );
  box.append(facts);

  el("history-events").replaceChildren(
    ...history.events.map((event) => {
      const li = document.createElement("li");
      li.className = `history-event type-${event.type.toLowerCase()}`;
      const when = document.createElement("time");
      when.dateTime = event.created_at;
      when.textContent = new Date(event.created_at).toLocaleString("da-DK");
      const what = document.createElement("strong");
      what.textContent = EVENT_LABELS[event.type] ?? event.type;
      const who = document.createElement("span");
      if (event.type === "INIT") who.textContent = `Ejer: ${ownerLabel(event.to_user)}`;
      else if (event.type === "SHIPMENT") who.textContent = `Sendt til ${ownerLabel(event.to_user)}`;
      else who.textContent = `${event.from_user ? ownerLabel(event.from_user) : "?"} → ${ownerLabel(event.to_user)}`;
      li.append(when, what, who);
      if (event.reference_id) {
        const ref = document.createElement("span");
        ref.className = "mono meta-text";
        ref.textContent = event.reference_id;
        li.append(ref);
      }
      return li;
    }),
  );
  if (history.events.length === 0) setHistoryBanner("Ingen ejerskabshændelser registreret for kortet.");
}

el("history-close").addEventListener("click", () => closeModal("history-modal"));


// --- Default overview: all bags / all cards (US4 / T085) --------------------------

let browseTab = "bags";
let browseBags = [];
let browseCards = [];

const BROWSE_STATUS_OPTIONS = {
  bags: [["", "Alle"], ["ACTIVE", "Aktiv"], ["EMPTY", "Tom"]],
  cards: [
    ["", "Alle"],
    ["IN_VAULT", "På lager"],
    ["LOCKED_IN_TRADE", "Låst i bytte"],
    ["PENDING_SHIPMENT", "Afventer forsendelse"],
    ["SHIPPED", "Afsendt"],
  ],
};

function setBrowseTab(tab) {
  browseTab = tab === "cards" ? "cards" : "bags";
  document.querySelectorAll("[data-browse-tab]").forEach((btn) => {
    btn.setAttribute("aria-selected", String(btn.dataset.browseTab === browseTab));
  });
  el("browse-status").replaceChildren(
    ...BROWSE_STATUS_OPTIONS[browseTab].map(([value, label]) => {
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = label;
      return opt;
    }),
  );
  renderBrowse();
}

async function loadBrowse() {
  const [bags, cards] = await Promise.all([
    searchCall(() => api("/bags")),
    searchCall(() => api("/cards")),
  ]);
  if (bags) browseBags = bags;
  if (cards) browseCards = cards;
  renderBrowse();
}

async function showBag(inventarId) {
  el("bag-search-id").value = String(inventarId);
  await lookupBag(inventarId);
  if (!el("bag-result").hidden) el("bag-result").scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderBrowse() {
  const term = el("browse-filter").value.trim().toLowerCase();
  const status = el("browse-status").value;
  const isBags = browseTab === "bags";
  let shown;

  if (isBags) {
    shown = browseBags.filter(
      (bag) =>
        (!status || bag.status === status) &&
        (!term ||
          `#${bag.inventar_id} #${bag.shopify_order_number} ${bag.set_code ?? ""} ${bag.order_set_code ?? ""}`
            .toLowerCase()
            .includes(term)),
    );
    el("browse-bags-body").replaceChildren(
      ...shown.map((bag) => {
        const row = document.createElement("tr");
        const idCell = document.createElement("td");
        idCell.append(button(`#${bag.inventar_id}`, () => showBag(bag.inventar_id), "link"));
        const statusCell = document.createElement("td");
        statusCell.append(
          pill(BAG_STATUS_LABELS[bag.status] ?? bag.status, bag.status === "ACTIVE" ? "pill-live" : "pill-idle"),
        );
        const labelCell = document.createElement("td");
        labelCell.append(button("Label", () => openLabel(bag.inventar_id), "secondary compact-btn"));
        row.append(
          idCell,
          textCell(`#${bag.shopify_order_number}`),
          textCell(bag.set_code ?? bag.order_set_code ?? "—"),
          statusCell,
          textCell(new Date(bag.created_at).toLocaleDateString("da-DK")),
          labelCell,
        );
        return row;
      }),
    );
  } else {
    shown = browseCards.filter(
      (item) =>
        (!status || item.status === status) &&
        (!term ||
          `#${item.inventar_id} ${item.card.name} ${item.card.set_code} ${item.card.card_number} ${ownerLabel(item.owner)}`
            .toLowerCase()
            .includes(term)),
    );
    el("browse-cards-body").replaceChildren(
      ...shown.map((item) => {
        const row = document.createElement("tr");
        const bagCell = document.createElement("td");
        bagCell.append(button(`#${item.inventar_id}`, () => showBag(item.inventar_id), "link"));
        row.append(
          bagCell,
          cardNameCell(item, true),
          textCell(cardSetLabel(item.card)),
          textCell(ownerLabel(item.owner)),
          cardStatusCell(item),
          hitCell(item.is_hit),
        );
        return row;
      }),
    );
  }

  const total = isBags ? browseBags.length : browseCards.length;
  el("browse-bags-table").hidden = !isBags || shown.length === 0;
  el("browse-cards-table").hidden = isBags || shown.length === 0;
  el("browse-empty").hidden = shown.length > 0;
  el("browse-empty").textContent = total === 0
    ? (isBags ? "Ingen poser endnu." : "Ingen kort på lager endnu.")
    : "Intet matcher filteret.";
  el("browse-count").textContent = `${shown.length} af ${total} ${isBags ? "poser" : "kort"}`;
}

document.querySelectorAll("[data-browse-tab]").forEach((btn) => {
  btn.addEventListener("click", () => setBrowseTab(btn.dataset.browseTab));
});
el("browse-filter").addEventListener("input", renderBrowse);
el("browse-status").addEventListener("change", renderBrowse);
setBrowseTab("bags");


// --- "Håndtér kundekort": shipment, donation, release (US6 / D4 / T086) -----------

const REQUEST_TYPES = {
  SHIPMENT: {
    button: "Opret forsendelse",
    title: "Kundens kort på lager",
    hint: "Vælg kort på lager (IN_VAULT). De låses som “Afventer forsendelse”, og der oprettes en forsendelse med plukliste.",
  },
  DONATION: {
    button: "Donér valgte kort",
    title: "Kundens kort på lager",
    hint: "Ejerskabet overgår straks til Pack Med Os (donation). Det kan ikke fortrydes.",
  },
  RELEASE: {
    button: "Frigiv valgte kort",
    title: "Kundens låste kort",
    hint: "Frigiv kort, der er låst i bytte eller afventer forsendelse, tilbage til lageret (IN_VAULT).",
  },
};
const RELEASABLE = new Set(["LOCKED_IN_TRADE", "PENDING_SHIPMENT"]);

let usersById = new Map();
let reqType = "SHIPMENT";
let reqCustomer = null;
let reqCards = [];
const reqSelected = new Set();
let reqOptions = [];
let reqActiveOption = -1;
let reqSearchTimer = null;
let reqLoadSeq = 0;

async function loadUsersCache() {
  try {
    const users = await api("/users");
    usersById = new Map(users.map((user) => [user.user_id, user]));
  } catch {
    /* names are a convenience: shipments fall back to the user id */
  }
}

function resetRequestForm() {
  reqCustomer = null;
  reqCards = [];
  reqSelected.clear();
  reqOptions = [];
  el("req-customer-search").value = "";
  el("req-customer-search").hidden = false;
  el("req-customer-selected").hidden = true;
  closeCustomerOptions();
  el("req-cards-panel").hidden = true;
  updateRequestFooter();
}

function setRequestType(type) {
  reqType = REQUEST_TYPES[type] ? type : "SHIPMENT";
  const meta = REQUEST_TYPES[reqType];
  el("req-type-hint").textContent = meta.hint;
  el("req-cards-title").textContent = meta.title;
  el("req-submit").className = reqType === "DONATION" ? "danger" : "";
  updateRequestFooter();
  if (reqCustomer) loadReqCards();
}

// Customer combobox ---------------------------------------------------------------

function closeCustomerOptions() {
  el("req-customer-options").hidden = true;
  el("req-customer-search").setAttribute("aria-expanded", "false");
  el("req-customer-search").removeAttribute("aria-activedescendant");
  reqActiveOption = -1;
}

function renderCustomerOptions() {
  const list = el("req-customer-options");
  if (reqOptions.length === 0) {
    const li = document.createElement("li");
    li.className = "customer-option is-empty";
    li.textContent = "Ingen kunder matcher.";
    list.replaceChildren(li);
  } else {
    list.replaceChildren(
      ...reqOptions.map((user, index) => {
        const li = document.createElement("li");
        li.id = `req-customer-option-${index}`;
        li.className = `customer-option${index === reqActiveOption ? " is-active" : ""}`;
        li.setAttribute("role", "option");
        li.setAttribute("aria-selected", String(index === reqActiveOption));
        const name = document.createElement("strong");
        name.textContent = ownerLabel(user);
        const meta = document.createElement("span");
        meta.className = "meta-text";
        meta.textContent = `#${user.user_id} · ${user.email}`;
        li.append(name, meta);
        // mousedown (not click) so the input's blur does not close the list first
        li.addEventListener("mousedown", (event) => {
          event.preventDefault();
          selectCustomer(user);
        });
        return li;
      }),
    );
  }
  list.hidden = false;
  const input = el("req-customer-search");
  input.setAttribute("aria-expanded", "true");
  if (reqActiveOption >= 0) input.setAttribute("aria-activedescendant", `req-customer-option-${reqActiveOption}`);
  else input.removeAttribute("aria-activedescendant");
}

async function searchCustomers() {
  const q = el("req-customer-search").value.trim();
  try {
    reqOptions = (await api(`/users${queryString({ role: "CUSTOMER", q })}`)).slice(0, 25);
  } catch (e) {
    if (e.status !== 401) setFulfilBanner(e.message);
    return;
  }
  reqActiveOption = reqOptions.length > 0 ? 0 : -1;
  if (document.activeElement === el("req-customer-search")) renderCustomerOptions();
}

function selectCustomer(user) {
  reqCustomer = user;
  closeCustomerOptions();
  el("req-customer-label").textContent = `${ownerLabel(user)} · #${user.user_id}`;
  el("req-customer-selected").hidden = false;
  el("req-customer-search").hidden = true;
  setFulfilStatus("");
  loadReqCards();
}

el("req-customer-search").addEventListener("input", () => {
  clearTimeout(reqSearchTimer);
  reqSearchTimer = setTimeout(searchCustomers, 200);
});
el("req-customer-search").addEventListener("focus", () => searchCustomers());
el("req-customer-search").addEventListener("blur", () => closeCustomerOptions());
el("req-customer-search").addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    if (reqOptions.length === 0) return;
    event.preventDefault();
    const step = event.key === "ArrowDown" ? 1 : -1;
    reqActiveOption = (reqActiveOption + step + reqOptions.length) % reqOptions.length;
    renderCustomerOptions();
  } else if (event.key === "Enter") {
    event.preventDefault();
    if (reqActiveOption >= 0 && reqOptions[reqActiveOption]) selectCustomer(reqOptions[reqActiveOption]);
  } else if (event.key === "Escape" && !el("req-customer-options").hidden) {
    event.stopPropagation();
    closeCustomerOptions();
  }
});
el("req-customer-clear").addEventListener("click", () => {
  resetRequestForm();
  el("req-customer-search").focus();
});

// Cards of the chosen customer, grouped by bag ---------------------------------

async function loadReqCards() {
  const seq = ++reqLoadSeq;
  reqSelected.clear();
  reqCards = [];
  updateRequestFooter();
  if (!reqCustomer) {
    el("req-cards-panel").hidden = true;
    return;
  }
  el("req-cards-panel").hidden = false;
  el("req-cards").replaceChildren();
  const empty = el("req-cards-empty");
  empty.textContent = "Henter kort…";
  empty.hidden = false;

  const customer = reqCustomer;
  let cards;
  if (reqType === "RELEASE") {
    const found = await fulfil(() => api(`/cards${queryString({ customer: customer.name })}`));
    cards = found?.filter((item) => item.owner.user_id === customer.user_id && RELEASABLE.has(item.status));
  } else {
    const portfolio = await fulfil(() => api(`/users/${customer.user_id}/cards`));
    cards = portfolio?.in_vault;
  }
  if (seq !== reqLoadSeq) return; // customer or type changed meanwhile
  if (!cards) {
    empty.textContent = "Kortene kunne ikke hentes.";
    return;
  }
  reqCards = [...cards].sort(
    (a, b) => a.inventar_id - b.inventar_id || a.card.name.localeCompare(b.card.name),
  );
  renderReqCards();
}

function renderReqCards() {
  const container = el("req-cards");
  const empty = el("req-cards-empty");
  if (reqCards.length === 0) {
    container.replaceChildren();
    empty.textContent = reqType === "RELEASE"
      ? "Kunden har ingen låste kort."
      : "Kunden har ingen kort på lager.";
    empty.hidden = false;
    updateRequestFooter();
    return;
  }
  empty.hidden = true;

  const byBag = new Map();
  for (const item of reqCards) {
    if (!byBag.has(item.inventar_id)) byBag.set(item.inventar_id, []);
    byBag.get(item.inventar_id).push(item);
  }

  container.replaceChildren(
    ...Array.from(byBag, ([inventarId, items]) => {
      const group = document.createElement("fieldset");
      group.className = "req-bag";
      const legend = document.createElement("legend");
      const bagLabel = document.createElement("label");
      const bagBox = document.createElement("input");
      bagBox.type = "checkbox";
      bagBox.className = "req-bag-toggle";
      bagBox.addEventListener("change", () => {
        for (const item of items) {
          if (bagBox.checked) reqSelected.add(item.unik_kort_id);
          else reqSelected.delete(item.unik_kort_id);
        }
        syncRequestChecks();
      });
      bagLabel.append(bagBox, document.createTextNode(` Pose #${inventarId} · ${items.length} kort`));
      legend.append(bagLabel);
      group.append(legend);

      for (const item of items) {
        const row = document.createElement("label");
        row.className = "req-card";
        const box = document.createElement("input");
        box.type = "checkbox";
        box.dataset.cardId = item.unik_kort_id;
        box.addEventListener("change", () => {
          if (box.checked) reqSelected.add(item.unik_kort_id);
          else reqSelected.delete(item.unik_kort_id);
          syncRequestChecks();
        });
        row.append(box);
        const imageUrl = safeImageUrl(item.card.image_url);
        if (imageUrl) {
          const img = document.createElement("img");
          img.src = imageUrl;
          img.alt = "";
          img.loading = "lazy";
          img.className = "req-card-img";
          row.append(img);
        }
        const text = document.createElement("span");
        text.className = "req-card-text";
        const name = document.createElement("strong");
        name.textContent = item.card.name;
        const meta = document.createElement("span");
        meta.className = "meta-text";
        meta.textContent = `${cardSetLabel(item.card)} · ${item.card.variant} · ${formatDkk(item.card.cached_price)}`;
        text.append(name, meta);
        row.append(text, pill(item.is_hit ? "HIT" : "BULK", item.is_hit ? "badge-hit" : "badge-bulk"));
        if (reqType === "RELEASE") {
          row.append(pill(CARD_STATUS_LABELS[item.status] ?? item.status, "badge-status"));
        }
        group.append(row);
      }
      group.dataset.cardIds = items.map((item) => item.unik_kort_id).join(",");
      return group;
    }),
  );
  syncRequestChecks();
}

/** Mirrors reqSelected into every checkbox, incl. the per-bag "all / some" state. */
function syncRequestChecks() {
  for (const box of el("req-cards").querySelectorAll("input[data-card-id]")) {
    box.checked = reqSelected.has(box.dataset.cardId);
  }
  for (const group of el("req-cards").querySelectorAll("fieldset.req-bag")) {
    const ids = group.dataset.cardIds.split(",");
    const picked = ids.filter((id) => reqSelected.has(id)).length;
    const toggle = group.querySelector(".req-bag-toggle");
    toggle.checked = picked === ids.length;
    toggle.indeterminate = picked > 0 && picked < ids.length;
  }
  updateRequestFooter();
}

function updateRequestFooter() {
  const count = reqSelected.size;
  el("req-selection-count").textContent = `${count} kort valgt`;
  const submit = el("req-submit");
  submit.textContent = REQUEST_TYPES[reqType].button + (count ? ` (${count})` : "");
  submit.disabled = !reqCustomer || count === 0;
}

async function submitCustomerRequest() {
  const ids = reqCards.map((item) => item.unik_kort_id).filter((id) => reqSelected.has(id));
  const customer = reqCustomer;
  if (!customer || ids.length === 0) return;

  if (reqType === "DONATION") {
    const ok = await confirmDialog({
      title: "Donér kort?",
      text: `${ids.length} kort fra ${ownerLabel(customer)} doneres til Pack Med Os. Ejerskiftet kan ikke fortrydes.`,
      okLabel: "Donér",
      danger: true,
    });
    if (!ok) return;
  } else if (reqType === "RELEASE") {
    const ok = await confirmDialog({
      title: "Frigiv låste kort?",
      text: `${ids.length} kort fra ${ownerLabel(customer)} frigives til lageret. Afventende forsendelser opdateres.`,
      okLabel: "Frigiv",
    });
    if (!ok) return;
  }

  const submit = el("req-submit");
  submit.disabled = true;
  setFulfilStatus("");
  let result;
  if (reqType === "RELEASE") {
    result = await fulfil(() =>
      api("/requests/cancel", { method: "POST", body: JSON.stringify({ unik_kort_ids: ids }) }),
    );
    if (result) setFulfilStatus(`${result.released_cards} kort frigivet til lager.`);
  } else {
    result = await fulfil(() =>
      api("/requests", {
        method: "POST",
        body: JSON.stringify({ type: reqType, user_id: customer.user_id, unik_kort_ids: ids }),
      }),
    );
    if (result) {
      setFulfilStatus(
        result.type === "DONATION"
          ? `${result.affected_cards} kort doneret.`
          : `Forsendelse #${result.shipment_id} oprettet med ${result.affected_cards} kort.`,
      );
    }
  }
  updateRequestFooter();
  if (!result) return;
  loadReqCards();
  loadShipments();
  loadBrowse();
  loadVaultOverview();
}

document.querySelectorAll('input[name="req-type"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    if (radio.checked) setRequestType(radio.value);
  });
});
el("req-select-all").addEventListener("click", () => {
  for (const item of reqCards) reqSelected.add(item.unik_kort_id);
  syncRequestChecks();
});
el("req-select-none").addEventListener("click", () => {
  reqSelected.clear();
  syncRequestChecks();
});
el("req-submit").addEventListener("click", submitCustomerRequest);
setRequestType("SHIPMENT");


// --- Kort-sortiment (US3 / US5 / T092) ----------------------------------------

function setAssortmentBanner(message) {
  const box = el("assortment-banner");
  if (!box) return;
  box.textContent = message;
  box.hidden = !message;
}

function setAssortmentStatus(message) {
  const box = el("assortment-status");
  if (!box) return;
  box.textContent = message;
  box.hidden = !message;
}

function renderAssortmentSummary() {
  const summary = el("assortment-summary");
  if (!summary) return;
  if (!catalogSets.length) {
    summary.textContent = "Ingen sæt indlæst endnu.";
    return;
  }
  const activeCount = catalogSets.filter((s) => s.is_active !== false).length;
  summary.textContent =
    `${activeCount} af ${catalogSets.length} sæt aktive i sortiment`;
}

function renderAssortmentTable() {
  const tbody = el("assortment-body");
  const empty = el("assortment-empty");
  const countEl = el("assortment-modal-count");
  if (!tbody) return;

  const term = (el("assortment-filter")?.value || "").trim().toLowerCase();
  const activeTotal = catalogSets.filter((s) => s.is_active !== false).length;
  const filtered = catalogSets
    .filter((s) => {
      if (!term) return true;
      return `${s.name} ${s.set_code} ${s.series}`.toLowerCase().includes(term);
    })
    .sort((a, b) => Number(b.is_active) - Number(a.is_active) || a.name.localeCompare(b.name));

  countEl.textContent = `${activeTotal} af ${catalogSets.length} sæt aktive · viser ${filtered.length}`;
  empty.hidden = filtered.length > 0;
  tbody.replaceChildren(
    ...filtered.map((entry) => {
      const tr = document.createElement("tr");
      if (!entry.is_active) tr.classList.add("is-inactive");

      const statusCell = document.createElement("td");
      const pill = document.createElement("span");
      pill.className = entry.is_active ? "pill pill-live" : "pill pill-inactive";
      pill.textContent = entry.is_active ? "Aktiv" : "Inaktiv";
      statusCell.append(pill);

      const actionCell = document.createElement("td");
      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = entry.is_active ? "secondary compact-btn" : "compact-btn";
      toggleBtn.textContent = entry.is_active ? "Deaktivér" : "Aktivér";
      toggleBtn.addEventListener("click", () => toggleSetActive(entry, toggleBtn));
      actionCell.append(toggleBtn);

      tr.append(
        textCell(entry.name),
        textCell(entry.set_code, "mono"),
        textCell(entry.series),
        textCell(String(entry.printed_total), "mono"),
        statusCell,
        actionCell,
      );
      return tr;
    }),
  );
}

async function toggleSetActive(entry, button) {
  button.disabled = true;
  setAssortmentBanner("");
  setAssortmentStatus("");
  const nextState = !entry.is_active;
  try {
    const updated = await api(`/catalog/sets/${encodeURIComponent(entry.set_code)}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: nextState }),
    });
    const idx = catalogSets.findIndex((s) => s.set_code === updated.set_code);
    if (idx >= 0) catalogSets[idx] = updated;
    renderSetOptions();
    renderAssortmentSummary();
    renderAssortmentTable();
    setAssortmentStatus(
      updated.is_active
        ? `${updated.name} (${updated.set_code}) er nu aktivt i sortimentet.`
        : `${updated.name} (${updated.set_code}) er nu deaktiveret (eksisterende kort bevares i PostgreSQL).`,
    );
  } catch (e) {
    if (e.status !== 401) setAssortmentBanner(e.message);
  } finally {
    button.disabled = false;
  }
}

el("assortment-open-btn")?.addEventListener("click", async () => {
  setAssortmentBanner("");
  setAssortmentStatus("");
  openModal("assortment-modal", el("assortment-filter"));
  await loadCatalogSets();
  renderAssortmentTable();
});
el("assortment-close")?.addEventListener("click", () => closeModal("assortment-modal"));
el("assortment-modal")?.addEventListener("click", (event) => {
  if (event.target === el("assortment-modal")) closeModal("assortment-modal");
});
el("assortment-filter")?.addEventListener("input", () => renderAssortmentTable());


// --- Søg efter nye sæt (US3 / US5 / T093) --------------------------------------

let upstreamSets = [];
let upstreamSearched = false;
let upstreamBusy = false;
// Per-row import state: set_code -> { state: "prompt"|"active"|"inactive", cardsImported: number }
const upstreamRowState = new Map();

function setUpstreamBanner(message) {
  const box = el("upstream-banner");
  if (!box) return;
  box.textContent = message;
  box.hidden = !message;
}

function setUpstreamStatus(message) {
  const box = el("upstream-status");
  if (!box) return;
  box.textContent = message;
  box.hidden = !message;
}

function getFilteredUpstreamSets() {
  const term = (el("upstream-filter")?.value || "").trim().toLowerCase();
  return upstreamSets
    .filter((s) => {
      if (!term) return true;
      return `${s.name} ${s.set_code} ${s.series}`.toLowerCase().includes(term);
    })
    .sort((a, b) => a.series.localeCompare(b.series) || a.name.localeCompare(b.name));
}

function renderUpstreamTable() {
  const table = el("upstream-table");
  const tbody = el("upstream-body");
  const empty = el("upstream-empty");
  const countEl = el("upstream-count");
  const allBtn = el("upstream-import-all-btn");
  if (!tbody || !table) return;

  if (!upstreamSearched) {
    table.hidden = true;
    empty.hidden = false;
    empty.textContent = "Klik på “Søg efter nye sæt” for at hente tilgængelige udvidelser.";
    countEl.textContent = "";
    allBtn.hidden = true;
    return;
  }

  const filtered = getFilteredUpstreamSets();
  const pendingInFilter = filtered.filter((s) => !upstreamRowState.has(s.set_code));
  const pendingTotal = upstreamSets.filter((s) => !upstreamRowState.has(s.set_code)).length;

  countEl.textContent =
    `${upstreamSets.length} nye sæt fundet · ${pendingTotal} mangler import · viser ${filtered.length}`;

  allBtn.hidden = pendingInFilter.length === 0;
  allBtn.disabled = upstreamBusy || pendingInFilter.length === 0;
  allBtn.textContent = `Tilføj alle (${pendingInFilter.length})`;

  if (filtered.length === 0) {
    table.hidden = true;
    empty.hidden = false;
    empty.textContent = upstreamSets.length === 0
      ? "Alle sæt fra PokemonTCG/pokemon-tcg-data er allerede importeret i PostgreSQL."
      : "Ingen nye sæt matcher filteret.";
    return;
  }

  table.hidden = false;
  empty.hidden = true;

  tbody.replaceChildren(
    ...filtered.map((entry) => {
      const tr = document.createElement("tr");
      const rowState = upstreamRowState.get(entry.set_code);
      const actionCell = document.createElement("td");

      if (!rowState) {
        const addBtn = document.createElement("button");
        addBtn.type = "button";
        addBtn.className = "compact-btn";
        addBtn.textContent = "Tilføj";
        addBtn.disabled = upstreamBusy;
        addBtn.addEventListener("click", () => importUpstreamSets([entry.set_code], addBtn));
        actionCell.append(addBtn);
      } else if (rowState.state === "prompt") {
        const wrap = document.createElement("div");
        wrap.className = "upstream-prompt";

        const label = document.createElement("span");
        label.className = "upstream-prompt-text";
        label.textContent = `Tilføjet (${rowState.cardsImported} kort) — Aktivér i sortiment?`;

        const activateBtn = document.createElement("button");
        activateBtn.type = "button";
        activateBtn.className = "compact-btn";
        activateBtn.textContent = "Aktivér";
        activateBtn.disabled = upstreamBusy;
        activateBtn.addEventListener("click", () => activateImportedSet(entry, activateBtn));

        const keepBtn = document.createElement("button");
        keepBtn.type = "button";
        keepBtn.className = "secondary compact-btn";
        keepBtn.textContent = "Behold inaktiv";
        keepBtn.disabled = upstreamBusy;
        keepBtn.addEventListener("click", () => {
          upstreamRowState.set(entry.set_code, {
            state: "inactive",
            cardsImported: rowState.cardsImported,
          });
          renderUpstreamTable();
        });

        wrap.append(label, activateBtn, keepBtn);
        actionCell.append(wrap);
      } else if (rowState.state === "active") {
        actionCell.append(pill(`Aktiv i sortiment (${rowState.cardsImported} kort)`, "pill-live"));
      } else {
        actionCell.append(pill(`Tilføjet · inaktiv (${rowState.cardsImported} kort)`, "pill-inactive"));
      }

      tr.append(
        textCell(entry.name),
        textCell(entry.set_code, "mono"),
        textCell(entry.series),
        textCell(String(entry.printed_total), "mono"),
        actionCell,
      );
      return tr;
    }),
  );
}

async function searchUpstreamSets() {
  const searchBtn = el("upstream-search-btn");
  upstreamBusy = true;
  if (searchBtn) {
    searchBtn.disabled = true;
    searchBtn.textContent = "Søger…";
  }
  setUpstreamBanner("");
  setUpstreamStatus("");
  renderUpstreamTable();
  try {
    const sets = await api("/catalog/sets/upstream");
    upstreamSets = Array.isArray(sets) ? sets : [];
    upstreamRowState.clear();
    upstreamSearched = true;
    setUpstreamStatus(
      upstreamSets.length > 0
        ? `Fandt ${upstreamSets.length} nye sæt fra PokemonTCG/pokemon-tcg-data.`
        : "Ingen nye sæt fundet — alle upstream-sæt er allerede i databasen.",
    );
  } catch (e) {
    if (e.status !== 401) setUpstreamBanner(e.message);
  } finally {
    upstreamBusy = false;
    if (searchBtn) {
      searchBtn.disabled = false;
      searchBtn.textContent = "Søg efter nye sæt";
    }
    renderUpstreamTable();
  }
}

async function importUpstreamSets(setCodes, triggerBtn) {
  if (!setCodes.length) return;
  if (setCodes.length > 5) {
    const confirmed = await confirmDialog({
      title: `Tilføj ${setCodes.length} sæt?`,
      text: `Dette henter kortdata for ${setCodes.length} udvidelser fra PokemonTCG/pokemon-tcg-data og gemmer dem i PostgreSQL (inaktive som standard). Det kan tage et øjeblik.`,
      okLabel: `Tilføj ${setCodes.length} sæt`,
    });
    if (!confirmed) return;
  }

  upstreamBusy = true;
  const origLabel = triggerBtn ? triggerBtn.textContent : "";
  if (triggerBtn) {
    triggerBtn.disabled = true;
    triggerBtn.textContent = "Henter…";
  }
  setUpstreamBanner("");
  setUpstreamStatus("");
  renderUpstreamTable();

  try {
    const result = await api("/catalog/sets/import", {
      method: "POST",
      body: JSON.stringify({ set_codes: setCodes, is_active: false }),
    });
    const imported = Array.isArray(result.imported) ? result.imported : [];
    for (const item of imported) {
      upstreamRowState.set(item.set_code, {
        state: item.is_active ? "active" : "prompt",
        cardsImported: item.cards_imported ?? 0,
      });
    }
    await loadCatalogSets();
    renderAssortmentTable();
    setUpstreamStatus(
      `Importerede ${result.total_sets ?? imported.length} sæt (${result.total_cards ?? 0} kort). Vælg pr. sæt om det skal aktiveres i sortimentet.`,
    );
  } catch (e) {
    if (e.status !== 401) setUpstreamBanner(e.message);
  } finally {
    upstreamBusy = false;
    if (triggerBtn && document.contains(triggerBtn)) {
      triggerBtn.disabled = false;
      triggerBtn.textContent = origLabel;
    }
    renderUpstreamTable();
  }
}

async function activateImportedSet(entry, button) {
  button.disabled = true;
  setUpstreamBanner("");
  setUpstreamStatus("");
  try {
    const updated = await api(`/catalog/sets/${encodeURIComponent(entry.set_code)}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: true }),
    });
    const prev = upstreamRowState.get(entry.set_code);
    upstreamRowState.set(entry.set_code, {
      state: "active",
      cardsImported: prev ? prev.cardsImported : 0,
    });
    const idx = catalogSets.findIndex((s) => s.set_code === updated.set_code);
    if (idx >= 0) catalogSets[idx] = updated;
    else catalogSets.push(updated);
    renderSetOptions();
    renderAssortmentSummary();
    renderAssortmentTable();
    setUpstreamStatus(`${updated.name} (${updated.set_code}) er nu aktivt i sortimentet.`);
  } catch (e) {
    if (e.status !== 401) setUpstreamBanner(e.message);
  } finally {
    renderUpstreamTable();
  }
}

function openUpstreamModal() {
  setUpstreamBanner("");
  setUpstreamStatus("");
  openModal("upstream-sets-modal", el("upstream-search-btn"));
  renderUpstreamTable();
}

el("upstream-open-btn")?.addEventListener("click", openUpstreamModal);
el("assortment-upstream-btn")?.addEventListener("click", openUpstreamModal);
el("upstream-close")?.addEventListener("click", () => closeModal("upstream-sets-modal"));
el("upstream-search-btn")?.addEventListener("click", searchUpstreamSets);
el("upstream-filter")?.addEventListener("input", () => renderUpstreamTable());
el("upstream-import-all-btn")?.addEventListener("click", (event) => {
  const pendingCodes = getFilteredUpstreamSets()
    .filter((s) => !upstreamRowState.has(s.set_code))
    .map((s) => s.set_code);
  importUpstreamSets(pendingCodes, event.currentTarget);
});


// --- Boot ----------------------------------------------------------------------

// The server is the authority: a stored token is only trusted until the first 401.
if (getToken()) {
  showApp();
} else {
  showLogin();
}
