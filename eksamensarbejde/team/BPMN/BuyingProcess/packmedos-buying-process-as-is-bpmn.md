# BPMN 2.0 AS-IS Process Description: Buying Process on Packmedos.dk

## 1. Document Metadata & Scope

| Attribute | Value |
| :--- | :--- |
| **Process Name** | Customer Purchase-to-Delivery Process (AS-IS) |
| **Target Shop** | [https://www.packmedos.dk](https://www.packmedos.dk) (28 Laavis ApS, CVR: 46327217) |
| **Storefront / Checkout Stack** | Custom Landing-Site Frontend (`packmedos.dk`) + Embedded Shopify Buy Button SDK → Hosted Shopify Checkout (`394zde-66.myshopify.com`) |
| **Walkthrough Product** | *Surging Sparks Booster Pack* (`89,00 kr.` inkl. moms) — `/surging-sparks` |
| **Inspection Method** | Automated live browser walkthrough using Python + Playwright (Chrome, `da-DK`), stopping prior to final payment submission (`Betal nu`), supplemented by live extraction of `/saadan-fungerer-det`, `/fragt`, `/faq`, and `/handelsbetingelser` |
| **Process Trigger (Start Event)** | Customer decides to purchase a Pokémon TCG product for live pack opening |
| **Process End States (End Events)** | (1) Cards delivered to customer, (2) Cards held in storage (*Saml til bunke*), (3) Damage claim resolved, or (4) Cart/checkout abandoned |

---

## 2. Pools, Swimlanes & Participants

This AS-IS model uses **three Pools** representing the collaborating actors and systems:

1. **Pool: Customer**
   - Browses the storefront, manages the cart, completes checkout, optionally watches the Twitch live stream, and receives/inspects the cards.
2. **Pool: Packmedos (28 Laavis ApS)**
   - **Lane 2A — Storefront (`packmedos.dk` & Shopify Buy Button):** Renders product catalog, streaming schedule, embedded `"Køb nu"` / `"Køb fragt"` iframes, and the slide-out cart drawer (`frame-cart`).
   - **Lane 2B — E-Commerce Backend (Shopify Checkout `394zde-66.myshopify.com`):** Handles single-page checkout, dynamic shipping rate lookup, payment routing, order creation, and email confirmation.
   - **Lane 2C — Operations & Live Stream (Jonas & Lars / Twitch):** Reserves purchased packs, opens them live on Twitch, manages card storage (*Saml til bunke*), sleeves/packs cards, and dispatches shipments.
3. **Pool: External Providers**
   - **Lane 3A — Payment Gateways:** Shopify Payments (Credit Card), Klarna, MobilePay, Google Pay.
   - **Lane 3B — Shipping Carrier:** DAO (shown in Checkout) / GLS & PostNord (referenced on `/fragt` and `/handelsbetingelser`).

---

## 3. AS-IS Process Diagram (BPMN-Style Flowchart)

```mermaid
flowchart TD
    %% ==========================================
    %% POOL 1: CUSTOMER
    %% ==========================================
    subgraph Customer["Pool: Customer"]
        S1(("Start: Wants to buy<br/>Pokémon product"))
        C1["Browse homepage or<br/>category (/booster-packs)"]
        C2["Open product page<br/>(e.g., /surging-sparks)"]
        C3["Click 'Køb nu'"]
        G1{"Add more items<br/>or standalone 'Fragt'?"}
        C4["Adjust quantity or<br/>click 'Til kassen'"]
        G2{"Use Express Checkout<br/>(Google Pay)?"}
        C5["Enter email & Danish<br/>delivery address"]
        C6["Select delivery method:<br/>Saml til bunke / DAO Home /<br/>DAO Pakkeshop"]
        C7["Select payment method:<br/>Card / Klarna / MobilePay"]
        C8["Click 'Betal nu'"]
        G3{"Payment<br/>succeeded?"}
        C9["Receive order<br/>confirmation email"]
        G4{"Watch live<br/>Twitch stream?"}
        C10["Watch pack opening<br/>on twitch.tv/Packmedos"]
        C11["Receive parcel &<br/>inspect cards"]
        G5{"Cards damaged?"}
        C12["Email kontakt@packmedos.dk<br/>within 7 days"]
        E_OK(("End: Order<br/>Completed"))
        E_HOLD(("End: Cards Stored<br/>for Future Shipment"))
        E_ABANDON(("End: Checkout<br/>Abandoned"))
    end

    %% ==========================================
    %% POOL 2: PACKMEDOS
    %% ==========================================
    subgraph Packmedos["Pool: Packmedos (28 Laavis ApS)"]
        subgraph Storefront["Lane: Storefront (packmedos.dk + Shopify Buy Button)"]
            SF1["Render product info,<br/>stream times & Shopify<br/>Buy Button iframes"]
            SF2["Add item to slide-out<br/>cart (frame-cart) &<br/>update subtotal"]
            SF3["Redirect same tab to<br/>394zde-66.myshopify.com<br/>checkout"]
        end

        subgraph Shopify["Lane: Shopify Checkout Backend"]
            SH1["Display single-page<br/>checkout & express<br/>wallet options"]
            SH2["Calculate shipping rates<br/>for entered address<br/>(default: Saml til bunke)"]
            SH3["Create order & send<br/>confirmation email"]
        end

        subgraph Ops["Lane: Operations & Live Stream (Twitch)"]
            OP1["Reserve product in<br/>customer's name"]
            OP2["Open pack LIVE on<br/>next Twitch stream"]
            G6{"Shipping paid<br/>(DAO or Fragt)?"}
            OP3["Store opened cards<br/>indefinitely (Saml til bunke)"]
            OP4["Sleeve, protect &<br/>pack all cards"]
            OP5["Hand parcel to carrier<br/>& notify customer"]
            OP6["Handle damage claim<br/>(24h weekday SLA)"]
        end
    end

    %% ==========================================
    %% POOL 3: EXTERNAL PROVIDERS
    %% ==========================================
    subgraph External["Pool: External Providers"]
        EX1["Authorize & capture<br/>payment (Card / Klarna /<br/>MobilePay / Google Pay)"]
        EX2["Transport & deliver<br/>parcel (1-5 weekdays)"]
    end

    %% Sequence & Message Flows
    S1 --> C1 --> C2 --> SF1 --> C3 --> SF2 --> G1
    G1 -- "Yes (Close cart)" --> C1
    G1 -- "No (Proceed)" --> C4 --> SF3 --> SH1 --> G2
    G2 -- "Yes" --> EX1
    G2 -- "No (Standard)" --> C5 --> SH2 --> C6 --> C7 --> C8 --> EX1
    EX1 --> G3
    G3 -- "No (Retry/Leave)" --> E_ABANDON
    G3 -- "Yes" --> SH3 --> C9
    SH3 -. "Order Data" .-> OP1 --> OP2
    C9 --> G4
    G4 -- "Yes" --> C10
    G4 -- "No" --> G6
    C10 -. "Live Feed" .-> OP2
    OP2 --> G6
    G6 -- "No (Saml til bunke)" --> OP3 --> E_HOLD
    G6 -- "Yes" --> OP4 --> OP5 --> EX2 --> C11 --> G5
    G5 -- "No" --> E_OK
    G5 -- "Yes" --> C12 --> OP6 --> E_OK
```

---

## 4. Detailed BPMN 2.0 Element-by-Element Specification

### Phase 1: Product Discovery & Selection
| BPMN Element | Type | Lane / Actor | Description |
| :--- | :--- | :--- | :--- |
| **Start Event** | None Start Event | Customer | Customer visits `https://www.packmedos.dk` seeking Pokémon TCG products to be opened live on Twitch. |
| **Browse Catalog** | User Task | Customer | Customer navigates via top navigation (`Produkter`, `Sådan fungerer det`, `Twitch`) or category pages (`/booster-packs`, `/booster-bundles`, `/tins`, `/bokse`, `/special-collection`, `/tilbehoer`, `/snipes`, `/pack-pot`, `/fragt`). |
| **View Product Page** | User Task / Service Task | Customer / Storefront | Storefront renders product title, price (`89 kr.` inkl. moms), description (e.g., 10 cards per pack, opened live on Twitch), Twitch schedule banner (Mon & Thu 17:00; Fri 18:30 in even weeks), interactive example card gallery, a `"Køb nu"` Shopify Buy Button iframe, and a floating/embedded `"Køb fragt"` (`49 kr.`) Buy Button iframe. |
| **Click "Køb nu"** | User Task | Customer | Customer clicks `"Køb nu"` inside `frame-product-<id>`. |

### Phase 2: Cart Management (Shopify Buy Button Drawer)
| BPMN Element | Type | Lane / Actor | Description |
| :--- | :--- | :--- | :--- |
| **Update Slide-Out Cart** | Service Task | Storefront (`frame-cart`) | Shopify Buy Button SDK adds 1 unit to the cart and slides open the `frame-cart` overlay showing line items, unit price, quantity controls (`-`, `+`, numeric input), subtotal (`I ALT`, *"Alle priser er inkl. moms"*), and `"Til kassen"`. |
| **Continue Shopping / Add Fragt?** | Exclusive Gateway (XOR) | Customer | Customer decides whether to close the cart (`×`) to add more products or the standalone `Fragt` (`49 kr.`) item, modify quantities, or proceed directly to checkout. |
| **Click "Til kassen"** | User Task | Customer | Customer initiates checkout. |
| **Redirect to Shopify Checkout** | Service Task | Storefront | Browser navigates in the **same tab** to `https://394zde-66.myshopify.com/checkouts/cn/<token>/da-dk?...&channel=buy_button`. |

### Phase 3: Checkout & Payment (Single-Page Shopify Checkout)
| BPMN Element | Type | Lane / Actor | Description |
| :--- | :--- | :--- | :--- |
| **Express Checkout?** | Exclusive Gateway (XOR) | Customer | Customer may click **Hurtig betaling** (**Google Pay**; Apple Pay if supported by browser) to bypass manual address/card entry, or continue with standard checkout. |
| **Enter Contact & Delivery Details** | User Task | Customer | Customer optionally logs into a Shop account (`Log ind`) or checks out as guest by entering Email (`Mail`), Country (`Danmark`), First Name, Last Name, Street Address (`Adresse`), optional Apt/Floor, Postal Code (`Postnummer`), City (`By`), and Phone (`Telefon`). |
| **Fetch Delivery Methods** | Service Task | Shopify Checkout | Once a valid Danish address is entered, Shopify dynamically loads the `Leveringsmetode` options and defaults to **Saml til bunke (GRATIS)**. |
| **Select Delivery Method** | User Task | Customer | Customer keeps the default or selects a paid shipping method: <br/>• **Saml til bunke** — *Vent med afsendelse* — **GRATIS** (default)<br/>• **DAO Hjemmelevering** — *Afsendes næste hverdag* — **55,00 kr.**<br/>• **DAO Pakkeshop** — *Afsendes næste hverdag* — **55,00 kr.** |
| **Select Payment Method & Billing** | User Task | Customer | Customer chooses **Kreditkort** (Visa, Mastercard, Amex, UnionPay), **Klarna**, or **MobilePay**; confirms billing address (defaults to delivery address); optionally enables `"Husk mig"` (creates a Shop account via mobile number). |
| **Click "Betal nu"** | User Task | Customer | Customer submits the order for the displayed total in DKK (inkl. moms). Note: per `/handelsbetingelser`, there is **no right of return** once purchased because packs are opened specifically for the customer. |
| **Authorize & Capture Payment** | Service Task | External Payment Gateway | Selected payment provider authenticates (e.g., 3DS / MobilePay / Klarna) and authorizes payment. |
| **Payment Succeeded?** | Exclusive Gateway (XOR) | Shopify Checkout | If declined or cancelled, customer may retry or abandon (**End: Checkout Abandoned**). If approved, checkout finalizes the order. |

### Phase 4: Order Confirmation & Live Opening (Twitch)
| BPMN Element | Type | Lane / Actor | Description |
| :--- | :--- | :--- | :--- |
| **Create Order & Send Confirmation** | Service Task + Message Throw Event | Shopify Checkout | Order is recorded in Shopify; automated confirmation email is sent to the customer's email address (binding order confirmation per Terms §2). |
| **Reserve Pack(s)** | Manual / User Task | Packmedos Ops | Purchased pack(s) are allocated and reserved in the customer's name for the upcoming stream. |
| **Wait for Next Scheduled Stream** | Intermediate Timer Event | Packmedos Ops | Wait until next Twitch broadcast (Mon & Thu 17:00; plus Fri 18:30 in even weeks). |
| **Open Pack LIVE on Twitch** | Manual Task | Packmedos Ops (Jonas & Lars) | Hosts open the customer's pack(s) live on `twitch.tv/Packmedos` for transparency. Customer watching is optional — packs are opened regardless of attendance. |

### Phase 5: Storage vs. Packing & Delivery
| BPMN Element | Type | Lane / Actor | Description |
| :--- | :--- | :--- | :--- |
| **Shipping Paid?** | Exclusive Gateway (XOR) | Packmedos Ops | Checks whether the customer paid for shipping (either via DAO in checkout or by adding the standalone `Fragt` product) or selected **Saml til bunke (GRATIS)**. |
| **Store Opened Cards** | Manual Task | Packmedos Ops | If *Saml til bunke*, cards are stored safely by Packmedos indefinitely until the customer later purchases shipping (**End: Cards Stored for Future Shipment**). |
| **Protect & Pack Cards** | Manual Task | Packmedos Ops | All cards from the opened pack(s) are sleeved/protected against bending and packed securely. |
| **Dispatch Parcel & Notify** | Manual / Service Task | Packmedos Ops | Parcel is handed over to the shipping carrier and a dispatch notification is sent to the customer. |
| **Deliver Parcel** | Service Task | Shipping Carrier | Carrier delivers to customer's home address or parcel shop (stated as 1–3 business days on `/fragt`, 3–5 business days on `/faq` and `/handelsbetingelser`). |

### Phase 6: Post-Delivery & Exception Handling
| BPMN Element | Type | Lane / Actor | Description |
| :--- | :--- | :--- | :--- |
| **Inspect Delivered Cards** | User Task | Customer | Customer receives and inspects the cards. |
| **Cards Damaged?** | Exclusive Gateway (XOR) | Customer | If intact, process terminates (**End: Order Completed**). |
| **Submit Damage Claim** | Message Throw Event | Customer | Customer emails `kontakt@packmedos.dk` (or uses `/kontakt`) within **7 days** of receipt. |
| **Resolve Claim** | User Task | Packmedos Ops | Support responds within a 24-hour weekday target and resolves the claim (**End: Order Completed**). |

---

## 5. Data Objects Captured in Checkout

| Section | Field / Element | Required? | Notes |
| :--- | :--- | :--- | :--- |
| **Kontaktoplysninger** | `email` (`Mail`) | Yes | Used for order confirmation & cart reminders |
| **Levering** | `countryCode` (`Land/område`) | Yes | Defaults to `Danmark` |
| **Levering** | `firstName` (`Fornavn`), `lastName` (`Efternavn`) | Yes | Customer name |
| **Levering** | `address1` (`Adresse`), `address2` (`Lejlighed, etage osv.`) | `address1` Yes / `address2` No | Street address; triggers shipping rate lookup |
| **Levering** | `postalCode` (`Postnummer`), `city` (`By`) | Yes | Danish postal code & city |
| **Levering** | `phone` (`Telefon`) | Optional/Recommended | For order contact |
| **Leveringsmetode** | Radio selection | Yes | `Saml til bunke` (0 kr., default), `DAO Hjemmelevering` (55 kr.), `DAO Pakkeshop` (55 kr.) |
| **Betaling** | `payment-tiles` | Yes | `Kreditkort`, `Klarna`, `MobilePay` (+ `Google Pay` express) |
| **Fakturering** | `billingAddress` checkbox | Default checked | Uses delivery address as billing address |
| **Husk mig** | `phone` (`Mobiltelefon`) | Optional | Opt-in to create a Shop account |

---

## 6. AS-IS Process Gaps & Inconsistencies Observed

Walking through the live storefront and checkout revealed several notable **AS-IS discrepancies** between the website copy, the embedded cart, and the live Shopify checkout:

1. **Conflicting Shipping Mechanisms & Prices:**
   - The storefront promotes a standalone **`Fragt` product at `49 kr.`** (claiming delivery via **GLS / PostNord** in **1–3 business days**).
   - Live Shopify Checkout instead offers **DAO Hjemmelevering (`55,00 kr.`)**, **DAO Pakkeshop (`55,00 kr.`)**, and **Saml til bunke (`GRATIS`)**.
   - `/handelsbetingelser` §3 states **PostNord** with **3–5 business days** delivery.
   - *Risk:* A customer could accidentally buy both the `49 kr.` `Fragt` product and `55 kr.` DAO shipping in checkout (double-paying shipping), or leave `Saml til bunke (GRATIS)` selected without realizing their cards will be held instead of shipped.
2. **Missing Twitch Username / Order Note Field:**
   - Neither the Shopify Buy Button cart (`frame-cart`) nor the Shopify Checkout page includes a dedicated field for the customer's Twitch handle, even though orders are called out and opened live on Twitch.
3. **Payment Processor Documentation Mismatch:**
   - `/faq` and `/handelsbetingelser` state payments are processed via **Stripe**, while the actual checkout runs on **Shopify Checkout** (`394zde-66.myshopify.com`) with Shopify Payments, Klarna, MobilePay, and Google Pay.
4. **Cross-Domain Checkout Handoff:**
   - Clicking `"Til kassen"` redirects the user from `packmedos.dk` to `394zde-66.myshopify.com` (an unbranded `.myshopify.com` subdomain), which can reduce trust for first-time buyers.
