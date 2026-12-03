"use strict";

const API_BASE = "http://localhost:8000/api/v1";
const STREAM_POLL_MS = 3000;

const KNOWN_SETS = [
  { code: "sv3pt5", label: "sv3pt5 · Pokémon 151" },
  { code: "sv7", label: "sv7 · Stellar Crown" },
  { code: "sv8", label: "sv8 · Surging Sparks" },
  { code: "sv8pt5", label: "sv8pt5 · Prismatic Evolutions" },
  { code: "sv6", label: "sv6 · Twilight Masquerade" },
  { code: "sv6pt5", label: "sv6pt5 · Shrouded Fable" },
  { code: "sv5", label: "sv5 · Temporal Forces" },
  { code: "sv4pt5", label: "sv4pt5 · Paldean Fates" },
];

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
let discoveredSetCodes = new Set();
let catalogSuggestions = new Map();
let editingCardId = null;
let streamPollTimer = null;
let streamPollInFlight = false;
let catalogSearchDebounce = null;
let catalogBootstrapped = false;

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

// --- Views & OBS Sub-tabs ------------------------------------------------------

function setStreamTab(mode) {
  const workspace = el("stream-workspace");
  workspace.dataset.mode = mode;
  document.querySelectorAll("[data-stream-tab]").forEach((btn) => {
    btn.setAttribute("aria-selected", String(btn.dataset.streamTab === mode));
  });
}

function showLogin(notice) {
  stopStreamPolling();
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
  setStreamTab(window.innerWidth < 760 ? "live" : "split");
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
  } else {
    stopStreamPolling();
  }
  if (name === "lager") {
    loadShipments();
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

function renderOrders(orders) {
  for (const order of orders) {
    if (order.set_code) discoveredSetCodes.add(order.set_code);
  }
  renderSetOptions();

  const body = el("orders-body");
  body.replaceChildren(
    ...orders.map((order) => {
      const row = document.createElement("tr");
      const customer = order.customer.twitch_name
        ? `${order.customer.name} (${order.customer.twitch_name})`
        : order.customer.name;
      // textContent only: server values are never injected as HTML
      for (const text of [
        `#${order.shopify_order_number}`,
        customer,
        String(order.pack_count),
        order.set_code ?? "—",
      ]) {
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
      create.className = "create-bag compact-btn";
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

// --- Bags and printable Zebra label (US2) --------------------------------------

async function createBag(orderId, button) {
  button.disabled = true;
  setBanner("");
  try {
    const bag = await api("/bags", { method: "POST", body: JSON.stringify({ order_id: orderId }) });
    await Promise.all([loadOrders(), loadActiveBags()]); // updates order list and stream bag selector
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
        const setTag = bag.order_set_code ? ` (${bag.order_set_code})` : " (blandet/intet sæt)";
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
    const setTag = bag.order_set_code ? ` · ${bag.order_set_code}` : "";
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
  const labelMap = new Map(KNOWN_SETS.map((s) => [s.code, s.label]));
  const orderedCodes = [];
  const seen = new Set(["ALL"]);

  for (const entry of KNOWN_SETS) {
    seen.add(entry.code);
    orderedCodes.push(entry.code);
  }

  const extraCodes = new Set(discoveredSetCodes);
  if (currentSet && currentSet !== "ALL") extraCodes.add(currentSet);
  if (streamState.active_bag?.order_set_code) extraCodes.add(streamState.active_bag.order_set_code);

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
      (bag.order_set_code ? ` · Ordresæt: ${bag.order_set_code}` : " · Intet ordresæt");
    el("active-bag-counts").textContent = `${cards.length} kort (${hitCount} HIT · ${bulkCount} BULK)`;
    bagSummary.textContent = `Status: ${bag.status}`;
    bagHint.textContent = "Luk den aktive pose før en anden pose aktiveres (serveren afviser ellers med 409).";
    bagHint.hidden = false;
  } else {
    bagBar.hidden = true;
    bagSummary.textContent = "Ingen pose valgt";
    bagHint.textContent = "Vælg en ACTIVE pose for at aktivere live-scanning og auto-sætlås.";
    bagHint.hidden = false;
  }

  // Set lock badges & select
  const setBadge = el("active-set-badge");
  const setSource = el("active-set-source");
  if (activeSet === "ALL") {
    setBadge.textContent = "ALL · All Sets / Auto";
    setBadge.className = "pill pill-set-all";
    setSource.textContent = bag?.order_set_code ? "Manuelt overstyret" : "Åben for alle sæt";
  } else {
    setBadge.textContent = activeSet;
    setBadge.className = "pill pill-set";
    if (bag?.order_set_code && bag.order_set_code === activeSet) {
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
  note.textContent = "FR-010: Retter uden sletning og uden ekstra ejerskabslog.";

  const buttons = document.createElement("div");
  buttons.className = "edit-buttons";

  const saveBtn = document.createElement("button");
  saveBtn.type = "submit";
  saveBtn.className = "compact-btn";
  saveBtn.textContent = "Gem rettelse";

  const cancelBtn = document.createElement("button");
  cancelBtn.type = "button";
  cancelBtn.className = "secondary compact-btn";
  cancelBtn.textContent = "Annullér";
  cancelBtn.addEventListener("click", () => {
    editingCardId = null;
    renderLiveFeed();
  });

  buttons.append(saveBtn, cancelBtn);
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

async function loadActiveBags() {
  try {
    activeBags = await api("/bags?status=ACTIVE");
    for (const bag of activeBags) {
      if (bag.order_set_code) discoveredSetCodes.add(bag.order_set_code);
    }
    renderActiveBagSelectors();
    renderSetOptions();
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
      await loadCatalogCards({ silent: true });
    }
  } catch (e) {
    if (!silent && e.status !== 401) setStreamError(describeStreamError(e));
  }
}

async function loadStreamPanel() {
  await Promise.all([loadActiveBags(), loadStreamState()]);
  // One-time unfiltered fetch populates datalist & known set codes from catalog
  if (!catalogBootstrapped) {
    catalogBootstrapped = true;
    try {
      const allCatalog = await api("/catalog/cards");
      recordCatalogSuggestions(allCatalog);
      renderSetOptions();
    } catch {
      /* ignore: filtered search below will surface errors if needed */
    }
  }
  await loadCatalogCards({ silent: true });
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
    await loadCatalogCards({ silent: true });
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
    await loadCatalogCards({ silent: true });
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
  try {
    const items = await api(query ? `/catalog/cards?${query}` : "/catalog/cards");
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
      renderSetOptions();
      await loadCatalogCards({ silent: true });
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
    await Promise.all([loadActiveBags(), loadStreamState({ refreshCatalog: true })]);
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
  if (streamState.active_bag_id !== null) openLabel(streamState.active_bag_id);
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
  clearSession();
  editingCardId = null;
  catalogBootstrapped = false;
  streamState = { active_bag_id: null, active_set_code: "ALL", active_bag: null };
  activeBags = [];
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

// --- Boot ----------------------------------------------------------------------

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
  el("bag-result-meta").textContent =
    `Ordre #${bag.shopify_order_number} · Sæt: ${bag.order_set_code ?? "—"} · ` +
    `Oprettet ${created} · ${bag.cards.length} kort · ${owners.size} ejer${owners.size === 1 ? "" : "e"}`;

  el("bag-result-body").replaceChildren(
    ...bag.cards.map((item) => {
      const row = document.createElement("tr");
      row.append(
        textCell(item.card.name),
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
        textCell(`${item.card.name} · ${item.card.variant}`),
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

async function submitCustomerSearch(event) {
  event.preventDefault();
  const term = el("customer-search-term").value.trim();
  const qs = queryString({
    customer: term,
    bag_status: el("customer-search-bag-status").value,
    card_status: el("customer-search-card-status").value,
    donated: el("customer-search-donated").value,
  });
  const items = await searchCall(() => api(`/cards${qs}`));
  if (items) renderCardResults(items, term);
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
        textCell(`${item.card.name} · ${item.card.variant}`),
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
