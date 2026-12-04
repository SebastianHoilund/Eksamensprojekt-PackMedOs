"use strict";

const VAULT_API = "http://localhost:8000/api/v1";
const SHOPIFY_MOCK = "http://localhost:8001";
const TOKEN_KEY = "vault_jwt";
const TRADES_STORAGE_KEY = "packmedos_pending_trades_v2";
const CUSTOMER_STORAGE_KEY = "packmedos_active_customer_v1";

const PRODUCTS = [
  { title: "Pokémon 151 Booster Pack", set: "sv3pt5", price: "55 kr." },
  { title: "Stellar Crown Booster Pack", set: "sv7", price: "45 kr." },
  { title: "Surging Sparks Booster Pack", set: "sv8", price: "49 kr." },
  { title: "Twilight Masquerade Booster Pack", set: "sv6", price: "45 kr." },
  { title: "Paldean Fates Booster Pack", set: "sv4pt5", price: "59 kr." },
  { title: "Mystery Booster Pack", set: "Blandet", price: "49 kr." },
];

const el = (id) => document.getElementById(id);

let adminToken = sessionStorage.getItem(TOKEN_KEY) || "";
let currentPage = "shop";
let customers = [];
let activeCustomerId = null; // number or "NEW"
let currentPortfolio = null;
let currentPendingShipCards = [];
const cart = new Map(); // title -> quantity
const selectedVaultIds = new Set();
let apiLogs = [];

// Trade propose modal state
let pendingTradeTarget = null;
const selectedOfferIds = new Set();

// --- Price & Snapshot Helpers ------------------------------------------------

function parsePrice(raw) {
  if (raw === null || raw === undefined || raw === "") return 0;
  const n = Number(raw);
  return Number.isFinite(n) ? n : 0;
}

function formatDkk(amount) {
  return `${amount.toFixed(2).replace(".", ",")} kr.`;
}

function cardSnapshot(item) {
  return {
    id: item.unik_kort_id,
    name: item.card?.name || item.univ_kort_id,
    setCode: item.card?.set_code || "",
    cardNumber: item.card?.card_number || "",
    imageUrl: item.card?.image_url || "",
    price: parsePrice(item.card?.cached_price),
  };
}

// --- Pending trade proposals (persisted across user switches) ----------------

function loadPendingTrades() {
  try {
    const raw = localStorage.getItem(TRADES_STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function savePendingTrades(list) {
  localStorage.setItem(TRADES_STORAGE_KEY, JSON.stringify(list));
  updateTradeBadge();
}

function updateTradeBadge() {
  const badge = el("nav-trade-badge");
  if (typeof activeCustomerId !== "number") {
    badge.hidden = true;
    return;
  }
  const incoming = loadPendingTrades().filter((t) => t.toUserId === activeCustomerId);
  badge.textContent = String(incoming.length);
  badge.hidden = incoming.length === 0;
}

// --- Toast & API log ---------------------------------------------------------

function showOk(msg) {
  el("toast-ok").textContent = msg || "";
  el("toast-ok").hidden = !msg;
  if (msg) el("toast-err").hidden = true;
}

function showErr(msg) {
  el("toast-err").textContent = msg || "";
  el("toast-err").hidden = !msg;
  if (msg) el("toast-ok").hidden = true;
}

function clearToasts() {
  el("toast-ok").hidden = true;
  el("toast-err").hidden = true;
}

function recordApiLog(method, path, status, detail = "") {
  apiLogs.unshift({
    ts: new Date().toLocaleTimeString("da-DK"),
    method,
    path,
    status,
    detail,
  });
  if (apiLogs.length > 40) apiLogs.pop();
  el("log-count-badge").textContent = String(apiLogs.length);
  if (!el("log-modal").hidden) renderApiLogModal();
}

function renderApiLogModal() {
  const ul = el("api-log-list");
  ul.replaceChildren();
  el("api-log-empty").hidden = apiLogs.length > 0;
  for (const item of apiLogs) {
    const li = document.createElement("li");
    li.textContent = `[${item.ts}] ${item.method} ${item.path} → HTTP ${item.status}${item.detail ? " · " + item.detail : ""}`;
    if (item.status >= 400 || item.status === 0) li.classList.add("err");
    ul.append(li);
  }
}

async function vaultFetch(path, { method = "GET", body = null, useToken = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (useToken && adminToken) headers.Authorization = `Bearer ${adminToken}`;
  let res;
  try {
    res = await fetch(`${VAULT_API}${path}`, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
    });
  } catch (err) {
    recordApiLog(method, path, 0, "Netværksfejl");
    throw new Error(`Kunne ikke kontakte Vault API: ${err.message}`);
  }
  const data = await res.json().catch(() => ({}));
  const errMsg = data?.error?.message || data?.detail || res.statusText;
  recordApiLog(method, path, res.status, res.ok ? "" : errMsg);
  if (!res.ok) {
    const err = new Error(errMsg || `HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

async function mockShopifyFetch(path, { method = "GET", body = null } = {}) {
  let res;
  try {
    res = await fetch(`${SHOPIFY_MOCK}${path}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body !== null ? JSON.stringify(body) : undefined,
    });
  } catch (err) {
    recordApiLog(method, `shopify-mock${path}`, 0, "Netværksfejl");
    throw new Error(`Kunne ikke kontakte shopify-mock: ${err.message}`);
  }
  const data = await res.json().catch(() => ({}));
  recordApiLog(method, `shopify-mock${path}`, res.status, res.ok ? "" : (data?.detail || res.statusText));
  if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`);
  return data;
}

// --- Auth & Bootstrap --------------------------------------------------------

function showConnected(connected) {
  el("login-screen").hidden = connected;
  el("app").hidden = !connected;
  el("main-nav").hidden = !connected;
  el("nav-controls").hidden = !connected;
}

async function bootstrap() {
  try {
    await loadCustomers();
    showConnected(true);
    renderShopProducts();
    renderCart();
    await loadActivePageData();
  } catch (err) {
    if (err.status === 401 || err.status === 403) {
      adminToken = "";
      sessionStorage.removeItem(TOKEN_KEY);
      showConnected(false);
    } else {
      showConnected(true);
      showErr(err.message);
    }
  }
}

el("admin-login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  el("auth-error").hidden = true;
  try {
    const res = await vaultFetch("/auth/tokens", {
      method: "POST",
      body: {
        email: el("admin-email").value.trim(),
        password: el("admin-password").value,
      },
      useToken: false,
    });
    if (res.user?.role !== "ADMIN") {
      throw new Error("Log ind med en ADMIN-konto fra .env.");
    }
    adminToken = res.access_token;
    sessionStorage.setItem(TOKEN_KEY, adminToken);
    await bootstrap();
  } catch (err) {
    el("auth-error").textContent = err.message;
    el("auth-error").hidden = false;
  }
});

// --- Navigation & Customer Switcher ------------------------------------------

async function loadCustomers() {
  customers = await vaultFetch("/users?role=CUSTOMER");
  const sel = el("nav-customer-select");
  sel.replaceChildren();

  const newOpt = document.createElement("option");
  newOpt.value = "NEW";
  newOpt.textContent = "+ Ny kunde…";
  sel.append(newOpt);

  for (const c of customers) {
    const opt = document.createElement("option");
    opt.value = String(c.user_id);
    opt.textContent = `${c.name}${c.twitch_name ? ` (@${c.twitch_name})` : ""}`;
    sel.append(opt);
  }

  if (activeCustomerId === null) {
    const saved = localStorage.getItem(CUSTOMER_STORAGE_KEY);
    if (saved && saved !== "NEW") {
      const savedNum = Number(saved);
      activeCustomerId = customers.some((c) => c.user_id === savedNum) ? savedNum : "NEW";
    } else {
      activeCustomerId = "NEW";
    }
  } else if (activeCustomerId !== "NEW" && !customers.some((c) => c.user_id === activeCustomerId)) {
    activeCustomerId = "NEW";
  }

  sel.value = String(activeCustomerId);
  localStorage.setItem(CUSTOMER_STORAGE_KEY, String(activeCustomerId));
  syncCustomerNavMeta();
  updateTradeBadge();
}

function getActiveCustomer() {
  if (typeof activeCustomerId !== "number") return null;
  return customers.find((c) => c.user_id === activeCustomerId) || null;
}

function syncCustomerNavMeta() {
  const cust = getActiveCustomer();
  const pill = el("nav-credit-pill");
  if (cust) {
    pill.textContent = `${cust.store_credit} cr`;
    pill.hidden = false;
  } else {
    pill.hidden = true;
  }
  renderCart();
}

let prevCustomerFormMode = null;

function syncShopCustomerForm() {
  const isNew = activeCustomerId === "NEW";
  const cust = getActiveCustomer();
  const fields = [el("new-first"), el("new-last"), el("new-email"), el("new-twitch")];

  el("customer-form-heading").textContent = isNew ? "Ny kunde" : "Kundeoplysninger (logget ind)";

  if (isNew) {
    if (prevCustomerFormMode !== "NEW") {
      for (const f of fields) f.value = "";
    }
    for (const f of fields) f.disabled = false;
    prevCustomerFormMode = "NEW";
  } else if (cust) {
    const parts = cust.name.split(/\s+/);
    el("new-first").value = parts.length > 1 ? parts.slice(0, -1).join(" ") : parts[0];
    el("new-last").value = parts.length > 1 ? parts[parts.length - 1] : "";
    el("new-email").value = cust.email;
    el("new-twitch").value = cust.twitch_name || "";
    for (const f of fields) f.disabled = true;
    prevCustomerFormMode = cust.user_id;
  }
}

el("nav-customer-select").addEventListener("change", async (e) => {
  const val = e.target.value;
  activeCustomerId = val === "NEW" ? "NEW" : Number(val);
  localStorage.setItem(CUSTOMER_STORAGE_KEY, String(activeCustomerId));
  selectedVaultIds.clear();
  clearToasts();
  syncCustomerNavMeta();
  updateTradeBadge();
  await loadActivePageData();
});

function switchPage(page) {
  currentPage = page;
  clearToasts();
  document.querySelectorAll(".nav-btn").forEach((b) => {
    if (b.dataset.page === page) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  el("page-shop").hidden = page !== "shop";
  el("page-portfolio").hidden = page !== "portfolio";
  el("page-trade").hidden = page !== "trade";
  loadActivePageData();
}

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchPage(btn.dataset.page));
});

async function loadActivePageData() {
  if (currentPage === "shop") {
    renderCart();
  } else if (currentPage === "portfolio") {
    await loadPortfolio();
  } else if (currentPage === "trade") {
    await loadTradePage();
  }
}

// --- PAGE 1: SHOP & CART -----------------------------------------------------

function renderShopProducts() {
  const grid = el("shop-products");
  grid.replaceChildren();
  for (const p of PRODUCTS) {
    const card = document.createElement("div");
    card.className = "product-card";

    const info = document.createElement("div");
    const tag = document.createElement("div");
    tag.className = "product-tag";
    tag.textContent = p.set;
    const name = document.createElement("div");
    name.className = "product-name";
    name.textContent = p.title;
    const price = document.createElement("div");
    price.className = "product-price";
    price.textContent = p.price;
    info.append(tag, name, price);

    const addBtn = document.createElement("button");
    addBtn.type = "button";
    addBtn.className = "btn small";
    addBtn.textContent = "+ Tilføj til kurv";
    addBtn.addEventListener("click", () => {
      cart.set(p.title, (cart.get(p.title) || 0) + 1);
      renderCart();
    });

    card.append(info, addBtn);
    grid.append(card);
  }
}

function renderCart() {
  const list = el("cart-items");
  list.replaceChildren();

  let totalPacks = 0;
  for (const [title, qty] of cart.entries()) {
    totalPacks += qty;
    const row = document.createElement("div");
    row.className = "cart-row";

    const label = document.createElement("span");
    label.textContent = title;

    const controls = document.createElement("div");
    controls.className = "cart-qty";

    const minus = document.createElement("button");
    minus.type = "button";
    minus.className = "btn ghost small";
    minus.textContent = "−";
    minus.addEventListener("click", () => {
      if (qty <= 1) cart.delete(title);
      else cart.set(title, qty - 1);
      renderCart();
    });

    const count = document.createElement("strong");
    count.textContent = String(qty);

    const plus = document.createElement("button");
    plus.type = "button";
    plus.className = "btn ghost small";
    plus.textContent = "+";
    plus.addEventListener("click", () => {
      cart.set(title, qty + 1);
      renderCart();
    });

    controls.append(minus, count, plus);
    row.append(label, controls);
    list.append(row);
  }

  el("cart-total-badge").textContent = `${totalPacks} ${totalPacks === 1 ? "pakke" : "pakker"}`;
  el("cart-empty").hidden = totalPacks > 0;
  el("place-order-btn").disabled = totalPacks === 0;

  syncShopCustomerForm();
  const isNew = activeCustomerId === "NEW";
  const cust = getActiveCustomer();
  el("cart-customer-note").textContent = isNew
    ? "Udfyld oplysninger for den nye kunde herover."
    : cust
      ? `Bestiller som ${cust.name} (${cust.email})`
      : "";
}

el("place-order-btn").addEventListener("click", async () => {
  clearToasts();
  if (cart.size === 0) return;

  let customerPayload;
  let twitchName = null;

  if (activeCustomerId === "NEW") {
    const first = el("new-first").value.trim();
    const last = el("new-last").value.trim();
    const email = el("new-email").value.trim();
    twitchName = el("new-twitch").value.trim() || null;
    if (!first || !last || !email) {
      showErr("Udfyld fornavn, efternavn og e-mail for den nye kunde.");
      return;
    }
    customerPayload = { first_name: first, last_name: last, email };
  } else {
    const cust = getActiveCustomer();
    if (!cust) return;
    const parts = cust.name.split(/\s+/);
    customerPayload = {
      first_name: parts.length > 1 ? parts.slice(0, -1).join(" ") : parts[0],
      last_name: parts.length > 1 ? parts[parts.length - 1].replace(/\.$/, "") : "K",
      email: cust.email,
    };
    twitchName = cust.twitch_name || null;
  }

  const lineItems = [...cart.entries()].map(([title, quantity]) => ({ title, quantity }));

  try {
    const created = await mockShopifyFetch("/__admin/orders", {
      method: "POST",
      body: {
        customer: customerPayload,
        twitch_name: twitchName,
        line_items: lineItems,
      },
    });
    cart.clear();
    renderCart();
    showOk(`Ordre #${created.order_number} er sendt! Opdatér ordrelisten på Streamer frontend for at hente den ind.`);
  } catch (err) {
    showErr(err.message);
  }
});

// --- PAGE 2: PORTFOLIO -------------------------------------------------------

async function loadPortfolio() {
  const isNew = activeCustomerId === "NEW" || !activeCustomerId;
  el("pf-new-customer-notice").hidden = !isNew;
  el("pf-content").hidden = isNew;
  if (isNew) {
    el("portfolio-heading").textContent = "Min portefølje";
    el("pf-credit").textContent = "0";
    el("pf-vault-count").textContent = "0";
    el("pf-shipped-count").textContent = "0";
    return;
  }

  try {
    const [portfolio, allPending] = await Promise.all([
      vaultFetch(`/users/${activeCustomerId}/cards`),
      vaultFetch("/cards?card_status=PENDING_SHIPMENT"),
    ]);
    currentPortfolio = portfolio;
    currentPendingShipCards = (allPending || []).filter(
      (c) => c.owner?.user_id === activeCustomerId,
    );
    renderPortfolio();
  } catch (err) {
    showErr(err.message);
  }
}

function updatePortfolioButtons() {
  const n = selectedVaultIds.size;
  el("pf-selected-count").textContent = String(n);
  el("pf-ship-btn").disabled = n === 0;
  el("pf-sell-btn").disabled = n === 0;
  el("pf-donate-btn").disabled = n === 0;
}

function statusLabel(status) {
  if (status === "IN_VAULT") return "På lager";
  if (status === "PENDING_SHIPMENT") return "Afventer afsendelse";
  if (status === "LOCKED_IN_TRADE") return "Låst i bytte";
  if (status === "SHIPPED") return "Afsendt";
  return status;
}

function renderCardTile(item, { selectable = false, onTradeClick = null } = {}) {
  const tile = document.createElement("div");
  tile.className = "poke-card";
  const canSelect = selectable && item.status === "IN_VAULT";
  if (canSelect) tile.classList.add("selectable");
  if (selectedVaultIds.has(item.unik_kort_id)) tile.classList.add("selected");

  const top = document.createElement("div");
  top.className = "row-between";

  const statusPill = document.createElement("span");
  statusPill.className =
    item.status === "LOCKED_IN_TRADE" || item.status === "PENDING_SHIPMENT"
      ? "pill pill-locked"
      : "pill pill-status";
  statusPill.textContent = statusLabel(item.status);

  const hitPill = document.createElement("span");
  hitPill.className = item.is_hit ? "pill pill-hit" : "pill pill-bulk";
  hitPill.textContent = item.is_hit ? "HIT" : "BULK";

  top.append(statusPill, hitPill);
  tile.append(top);

  if (item.card?.image_url) {
    const img = document.createElement("img");
    img.src = item.card.image_url;
    img.alt = item.card.name;
    img.loading = "lazy";
    tile.append(img);
  }

  const title = document.createElement("div");
  title.className = "poke-card-title";
  title.textContent = item.card?.name || item.univ_kort_id;

  const meta1 = document.createElement("div");
  meta1.className = "poke-card-meta";
  const priceText = item.card?.cached_price != null ? formatDkk(parsePrice(item.card.cached_price)) : "—";
  meta1.textContent = `${item.card?.set_code} #${item.card?.card_number} · ${priceText}`;

  tile.append(title, meta1);

  if (onTradeClick) {
    const ownerLine = document.createElement("div");
    ownerLine.className = "poke-card-meta";
    ownerLine.textContent = `Ejer: ${item.owner?.name || "?"}`;
    tile.append(ownerLine);

    const tradeBtn = document.createElement("button");
    tradeBtn.type = "button";
    tradeBtn.className = "btn small full";
    tradeBtn.textContent = "Anmod om byt";
    tradeBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      onTradeClick(item);
    });
    tile.append(tradeBtn);
  }

  if (canSelect) {
    tile.addEventListener("click", () => {
      if (selectedVaultIds.has(item.unik_kort_id)) selectedVaultIds.delete(item.unik_kort_id);
      else selectedVaultIds.add(item.unik_kort_id);
      tile.classList.toggle("selected", selectedVaultIds.has(item.unik_kort_id));
      updatePortfolioButtons();
    });
  }

  return tile;
}

function renderPortfolio() {
  if (!currentPortfolio) return;
  const user = currentPortfolio.user;
  const inVault = currentPortfolio.in_vault || [];
  const history = currentPortfolio.history || [];

  el("portfolio-heading").textContent = `${user.name} – Portefølje`;
  el("pf-credit").textContent = String(user.store_credit);
  el("pf-vault-count").textContent = String(inVault.length);
  el("pf-shipped-count").textContent = String(history.length);
  el("nav-credit-pill").textContent = `${user.store_credit} cr`;

  // Pending Shipment compact bar (only visible when > 0)
  el("pf-pending-section").hidden = currentPendingShipCards.length === 0;
  el("pf-pending-count").textContent = String(currentPendingShipCards.length);

  const valid = new Set(inVault.filter((c) => c.status === "IN_VAULT").map((c) => c.unik_kort_id));
  for (const id of [...selectedVaultIds]) {
    if (!valid.has(id)) selectedVaultIds.delete(id);
  }

  const vGrid = el("pf-vault-grid");
  vGrid.replaceChildren(...inVault.map((c) => renderCardTile(c, { selectable: true })));
  el("pf-vault-empty").hidden = inVault.length > 0;

  // Shipped History compact bar (only visible when > 0)
  el("pf-history-section").hidden = history.length === 0;
  el("pf-history-count").textContent = String(history.length);

  updatePortfolioButtons();
}

function openCardsListModal(title, cards) {
  el("cards-list-modal-title").textContent = `${title} (${cards.length})`;
  el("cards-list-modal-grid").replaceChildren(
    ...cards.map((c) => renderCardTile(c, { selectable: false })),
  );
  el("cards-list-modal").hidden = false;
}

el("pf-pending-open-btn").addEventListener("click", () => {
  openCardsListModal("Afventer afsendelse", currentPendingShipCards);
});

el("pf-history-open-btn").addEventListener("click", () => {
  openCardsListModal("Tidligere afsendt", currentPortfolio?.history || []);
});

el("cards-list-modal-close").addEventListener("click", () => {
  el("cards-list-modal").hidden = true;
});

el("cards-list-modal").addEventListener("click", (e) => {
  if (e.target === el("cards-list-modal")) el("cards-list-modal").hidden = true;
});

el("pf-select-all").addEventListener("click", () => {
  if (!currentPortfolio) return;
  for (const c of currentPortfolio.in_vault || []) {
    if (c.status === "IN_VAULT") selectedVaultIds.add(c.unik_kort_id);
  }
  renderPortfolio();
});

el("pf-clear-sel").addEventListener("click", () => {
  selectedVaultIds.clear();
  renderPortfolio();
});

async function runPortfolioRequest(type, okLabel) {
  const ids = [...selectedVaultIds];
  if (typeof activeCustomerId !== "number" || ids.length === 0) return;
  clearToasts();
  try {
    const res = await vaultFetch("/requests", {
      method: "POST",
      body: { type, user_id: activeCustomerId, unik_kort_ids: ids },
    });
    selectedVaultIds.clear();
    const extra = res.shipment_id ? ` (Forsendelse #${res.shipment_id})` : "";
    showOk(`${okLabel}: ${res.affected_cards} kort${extra}.`);
    await loadCustomers();
    await loadPortfolio();
  } catch (err) {
    showErr(err.message);
  }
}

el("pf-ship-btn").addEventListener("click", () => runPortfolioRequest("SHIPMENT", "Forsendelse bestilt"));
el("pf-sell-btn").addEventListener("click", () => runPortfolioRequest("BUYBACK", "Solgt for store credit (+1/kort)"));
el("pf-donate-btn").addEventListener("click", () => runPortfolioRequest("DONATION", "Doneret"));

// --- PAGE 3: TRADE (BYT) -----------------------------------------------------

async function loadTradePage() {
  const isNew = activeCustomerId === "NEW" || !activeCustomerId;
  el("trade-new-customer-notice").hidden = !isNew;
  el("trade-content").hidden = isNew;
  if (isNew) return;

  try {
    const [allInVault, myPortfolio] = await Promise.all([
      vaultFetch("/cards?card_status=IN_VAULT"),
      vaultFetch(`/users/${activeCustomerId}/cards`),
    ]);
    currentPortfolio = myPortfolio;

    renderTradeRequests();

    const others = (allInVault || []).filter(
      (c) => c.owner?.role === "CUSTOMER" && c.owner?.user_id !== activeCustomerId,
    );
    const grid = el("other-cards-grid");
    grid.replaceChildren(
      ...others.map((c) => renderCardTile(c, { onTradeClick: openProposeTradeModal })),
    );
    el("other-cards-empty").hidden = others.length > 0;
  } catch (err) {
    showErr(err.message);
  }
}

function renderTradeRequests() {
  const all = loadPendingTrades();
  const incoming = all.filter((t) => t.toUserId === activeCustomerId);
  const outgoing = all.filter((t) => t.fromUserId === activeCustomerId);

  el("incoming-trades-section").hidden = incoming.length === 0;
  el("incoming-trades-count").textContent = String(incoming.length);
  const inList = el("incoming-trades-list");
  inList.replaceChildren();
  for (const req of incoming) {
    const row = document.createElement("div");
    row.className = "trade-req-row";

    const offerTotal = (req.offeredCards || []).reduce((sum, c) => sum + parsePrice(c.price), 0);
    const offerLabel =
      req.offeredCards && req.offeredCards.length > 0
        ? `${req.offeredCards.length} kort (${formatDkk(offerTotal)})`
        : "intet modkort";

    const text = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = req.fromUserName;
    text.append(
      strong,
      document.createTextNode(
        ` anmoder om ${req.wantedCard.name} (${formatDkk(parsePrice(req.wantedCard.price))}) · byder ${offerLabel}`,
      ),
    );

    const viewBtn = document.createElement("button");
    viewBtn.type = "button";
    viewBtn.className = "btn small";
    viewBtn.textContent = "Se handel";
    viewBtn.addEventListener("click", () => openReviewTradeModal(req.id));

    row.append(text, viewBtn);
    inList.append(row);
  }

  el("outgoing-trades-section").hidden = outgoing.length === 0;
  el("outgoing-trades-count").textContent = String(outgoing.length);
  const outList = el("outgoing-trades-list");
  outList.replaceChildren();
  for (const req of outgoing) {
    const row = document.createElement("div");
    row.className = "trade-req-row";

    const offerTotal = (req.offeredCards || []).reduce((sum, c) => sum + parsePrice(c.price), 0);
    const offerLabel =
      req.offeredCards && req.offeredCards.length > 0
        ? `${req.offeredCards.length} kort (${formatDkk(offerTotal)})`
        : "intet modkort";

    const text = document.createElement("div");
    text.textContent = `Afventer ${req.toUserName}: ${req.wantedCard.name} (${formatDkk(parsePrice(req.wantedCard.price))}) · dit bud: ${offerLabel}`;

    const viewBtn = document.createElement("button");
    viewBtn.type = "button";
    viewBtn.className = "btn secondary small";
    viewBtn.textContent = "Se handel";
    viewBtn.addEventListener("click", () => openReviewTradeModal(req.id));

    row.append(text, viewBtn);
    outList.append(row);
  }

  updateTradeBadge();
}

// --- Modal: Propose Trade (multi-select grid + value comparison) -------------

function buildCardPreviewEl(snap, ownerName = "") {
  const wrap = document.createElement("div");
  wrap.className = "trade-card-preview";
  if (snap.imageUrl) {
    const img = document.createElement("img");
    img.src = snap.imageUrl;
    img.alt = snap.name;
    wrap.append(img);
  }
  const info = document.createElement("div");
  const title = document.createElement("div");
  title.className = "poke-card-title";
  title.textContent = snap.name;
  const meta = document.createElement("div");
  meta.className = "poke-card-meta";
  meta.textContent = `${snap.setCode} #${snap.cardNumber}`;
  const price = document.createElement("div");
  price.className = "mini-card-price";
  price.textContent = formatDkk(parsePrice(snap.price));
  info.append(title, meta, price);
  if (ownerName) {
    const own = document.createElement("div");
    own.className = "poke-card-meta";
    own.textContent = `Ejer: ${ownerName}`;
    info.append(own);
  }
  wrap.append(info);
  return wrap;
}

function updateProposeOfferSummary() {
  const myCards = (currentPortfolio?.in_vault || []).filter((c) => c.status === "IN_VAULT");
  const chosen = myCards.filter((c) => selectedOfferIds.has(c.unik_kort_id));
  const total = chosen.reduce((sum, c) => sum + parsePrice(c.card?.cached_price), 0);

  el("trade-offer-count").textContent = String(chosen.length);
  el("trade-offer-value").textContent = formatDkk(total);

  const box = el("trade-offer-summary");
  box.replaceChildren();
  if (chosen.length === 0) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "Vælg ét eller flere af dine kort nedenfor (eller send som 1-vejs anmodning).";
    box.append(p);
    return;
  }
  for (const c of chosen) {
    const row = document.createElement("div");
    row.className = "review-offer-item";
    if (c.card?.image_url) {
      const img = document.createElement("img");
      img.src = c.card.image_url;
      img.alt = c.card.name;
      row.append(img);
    }
    const info = document.createElement("div");
    const name = document.createElement("div");
    name.className = "poke-card-title";
    name.textContent = c.card?.name || c.univ_kort_id;
    const meta = document.createElement("div");
    meta.className = "poke-card-meta";
    meta.textContent = `${c.card?.set_code} #${c.card?.card_number} · ${formatDkk(parsePrice(c.card?.cached_price))}`;
    info.append(name, meta);
    row.append(info);
    box.append(row);
  }
}

function openProposeTradeModal(targetCard) {
  pendingTradeTarget = targetCard;
  selectedOfferIds.clear();

  const targetSnap = cardSnapshot(targetCard);
  el("trade-wanted-value").textContent = formatDkk(targetSnap.price);
  el("trade-wanted-preview").replaceChildren(
    buildCardPreviewEl(targetSnap, targetCard.owner?.name || ""),
  );

  const myCards = (currentPortfolio?.in_vault || []).filter((c) => c.status === "IN_VAULT");
  const grid = el("trade-my-cards-grid");
  grid.replaceChildren();
  el("trade-my-cards-empty").hidden = myCards.length > 0;

  for (const c of myCards) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "mini-card";
    if (c.card?.image_url) {
      const img = document.createElement("img");
      img.src = c.card.image_url;
      img.alt = c.card.name;
      img.loading = "lazy";
      btn.append(img);
    }
    const name = document.createElement("div");
    name.className = "mini-card-name";
    name.textContent = c.card?.name || c.univ_kort_id;
    const price = document.createElement("div");
    price.className = "mini-card-price";
    price.textContent = formatDkk(parsePrice(c.card?.cached_price));
    btn.append(name, price);

    btn.addEventListener("click", () => {
      if (selectedOfferIds.has(c.unik_kort_id)) selectedOfferIds.delete(c.unik_kort_id);
      else selectedOfferIds.add(c.unik_kort_id);
      btn.classList.toggle("selected", selectedOfferIds.has(c.unik_kort_id));
      updateProposeOfferSummary();
    });
    grid.append(btn);
  }

  updateProposeOfferSummary();
  el("trade-modal").hidden = false;
}

function closeTradeModal() {
  el("trade-modal").hidden = true;
  pendingTradeTarget = null;
  selectedOfferIds.clear();
}

el("trade-modal-close").addEventListener("click", closeTradeModal);
el("trade-modal-cancel").addEventListener("click", closeTradeModal);
el("trade-modal").addEventListener("click", (e) => {
  if (e.target === el("trade-modal")) closeTradeModal();
});

el("trade-modal-submit").addEventListener("click", async () => {
  if (!pendingTradeTarget || typeof activeCustomerId !== "number") return;
  clearToasts();

  const myCards = (currentPortfolio?.in_vault || []).filter((c) => c.status === "IN_VAULT");
  const offeredCards = myCards.filter((c) => selectedOfferIds.has(c.unik_kort_id));
  const me = getActiveCustomer();
  const target = pendingTradeTarget;

  try {
    // Lock target card in LOCKED_IN_TRADE
    await vaultFetch("/requests", {
      method: "POST",
      body: {
        type: "TRADE",
        user_id: target.owner.user_id,
        unik_kort_ids: [target.unik_kort_id],
      },
    });
    // Lock all offered cards in LOCKED_IN_TRADE (supports 1 or multiple cards)
    if (offeredCards.length > 0) {
      await vaultFetch("/requests", {
        method: "POST",
        body: {
          type: "TRADE",
          user_id: activeCustomerId,
          unik_kort_ids: offeredCards.map((c) => c.unik_kort_id),
        },
      });
    }

    const list = loadPendingTrades();
    list.push({
      id: `tr-${Date.now()}`,
      fromUserId: activeCustomerId,
      fromUserName: me?.name || `#${activeCustomerId}`,
      toUserId: target.owner.user_id,
      toUserName: target.owner.name,
      wantedCard: cardSnapshot(target),
      offeredCards: offeredCards.map(cardSnapshot),
    });
    savePendingTrades(list);
    closeTradeModal();
    showOk(`Bytteanmodning sendt til ${target.owner.name}! Skift til ${target.owner.name} i toppen for at se og bekræfte handlen.`);
    await loadTradePage();
  } catch (err) {
    closeTradeModal();
    showErr(err.message);
  }
});

// --- Modal: Review Trade ("Se handel") ---------------------------------------

function closeReviewTradeModal() {
  el("review-trade-modal").hidden = true;
}

function openReviewTradeModal(reqId) {
  const req = loadPendingTrades().find((t) => t.id === reqId);
  if (!req) return;

  const isRecipient = req.toUserId === activeCustomerId;
  el("review-trade-title").textContent = isRecipient
    ? `Bytteanmodning fra ${req.fromUserName}`
    : `Sendt bytteanmodning til ${req.toUserName}`;
  el("review-trade-sub").textContent = isRecipient
    ? `${req.fromUserName} ønsker at bytte med dig. Gennemgå kort og værdi herunder.`
    : `Afventer svar fra ${req.toUserName}. Du kan annullere anmodningen herunder.`;

  el("review-wanted-label").textContent = `Anmodet kort (${req.toUserName})`;
  el("review-wanted-value").textContent = formatDkk(parsePrice(req.wantedCard.price));
  el("review-wanted-preview").replaceChildren(buildCardPreviewEl(req.wantedCard));

  const offered = req.offeredCards || [];
  const offerTotal = offered.reduce((sum, c) => sum + parsePrice(c.price), 0);
  el("review-offer-label").textContent = `Modbud fra ${req.fromUserName} (${offered.length} kort)`;
  el("review-offer-value").textContent = formatDkk(offerTotal);

  const offerGrid = el("review-offer-grid");
  offerGrid.replaceChildren();
  if (offered.length === 0) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "Intet modkort (1-vejs overdragelse).";
    offerGrid.append(p);
  } else {
    for (const c of offered) {
      const row = document.createElement("div");
      row.className = "review-offer-item";
      if (c.imageUrl) {
        const img = document.createElement("img");
        img.src = c.imageUrl;
        img.alt = c.name;
        row.append(img);
      }
      const info = document.createElement("div");
      const name = document.createElement("div");
      name.className = "poke-card-title";
      name.textContent = c.name;
      const meta = document.createElement("div");
      meta.className = "poke-card-meta";
      meta.textContent = `${c.setCode} #${c.cardNumber} · ${formatDkk(parsePrice(c.price))}`;
      info.append(name, meta);
      row.append(info);
      offerGrid.append(row);
    }
  }

  const actions = el("review-trade-actions");
  actions.replaceChildren();

  if (isRecipient) {
    const declineBtn = document.createElement("button");
    declineBtn.type = "button";
    declineBtn.className = "btn danger";
    declineBtn.textContent = "Afvis";
    declineBtn.addEventListener("click", () => {
      closeReviewTradeModal();
      cancelTradeRequest(req.id, "Bytteanmodning afvist.");
    });

    const acceptBtn = document.createElement("button");
    acceptBtn.type = "button";
    acceptBtn.className = "btn";
    acceptBtn.textContent = "Bekræft bytte";
    acceptBtn.addEventListener("click", () => {
      closeReviewTradeModal();
      acceptTradeRequest(req.id);
    });

    actions.append(declineBtn, acceptBtn);
  } else {
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "btn danger";
    cancelBtn.textContent = "Annullér anmodning";
    cancelBtn.addEventListener("click", () => {
      closeReviewTradeModal();
      cancelTradeRequest(req.id, "Bytteanmodning annulleret.");
    });
    actions.append(cancelBtn);
  }

  el("review-trade-modal").hidden = false;
}

el("review-trade-close").addEventListener("click", closeReviewTradeModal);
el("review-trade-modal").addEventListener("click", (e) => {
  if (e.target === el("review-trade-modal")) closeReviewTradeModal();
});

async function acceptTradeRequest(reqId) {
  const list = loadPendingTrades();
  const req = list.find((t) => t.id === reqId);
  if (!req) return;
  clearToasts();

  const transfers = [{ unik_kort_id: req.wantedCard.id, to_user_id: req.fromUserId }];
  for (const c of req.offeredCards || []) {
    transfers.push({ unik_kort_id: c.id, to_user_id: req.toUserId });
  }

  try {
    await vaultFetch("/trades", {
      method: "POST",
      body: { type: "TRADE", transfers },
    });
    savePendingTrades(list.filter((t) => t.id !== reqId));
    showOk("Bytte gennemført! Kortene har nu skiftet ejer.");
    await loadTradePage();
  } catch (err) {
    showErr(err.message);
  }
}

async function cancelTradeRequest(reqId, okMsg) {
  const list = loadPendingTrades();
  const req = list.find((t) => t.id === reqId);
  if (!req) return;
  clearToasts();

  const ids = [req.wantedCard.id, ...(req.offeredCards || []).map((c) => c.id)];

  try {
    await vaultFetch("/requests/cancel", {
      method: "POST",
      body: { unik_kort_ids: ids },
    });
    savePendingTrades(list.filter((t) => t.id !== reqId));
    showOk(okMsg);
    await loadTradePage();
  } catch (err) {
    if (err.status === 409 || err.status === 404) {
      savePendingTrades(list.filter((t) => t.id !== reqId));
      renderTradeRequests();
    }
    showErr(err.message);
  }
}

el("trade-refresh-btn").addEventListener("click", loadTradePage);

// --- Modal: API Log ----------------------------------------------------------

el("open-log-btn").addEventListener("click", () => {
  renderApiLogModal();
  el("log-modal").hidden = false;
});
el("log-modal-close").addEventListener("click", () => { el("log-modal").hidden = true; });
el("clear-log-btn").addEventListener("click", () => {
  apiLogs = [];
  el("log-count-badge").textContent = "0";
  renderApiLogModal();
});
el("log-modal").addEventListener("click", (e) => {
  if (e.target === el("log-modal")) el("log-modal").hidden = true;
});

// --- Init --------------------------------------------------------------------

if (adminToken) {
  bootstrap();
} else {
  showConnected(false);
}
