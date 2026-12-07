-- =====================================================================
-- Pack Med Os - Digitalt Kortlager (MVP)
-- PostgreSQL 16 schema. Idempotent: safe to run on every startup.
-- Source of truth: specs/001-digital-card-vault/data-model.md
-- =====================================================================

-- ---------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id        BIGSERIAL PRIMARY KEY,
    name           VARCHAR(120) NOT NULL,
    twitch_name    VARCHAR(80)  NULL UNIQUE,
    email          VARCHAR(255) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NULL,
    store_credit   INTEGER      NOT NULL DEFAULT 0 CHECK (store_credit >= 0),
    role           VARCHAR(20)  NOT NULL
                   CHECK (role IN ('CUSTOMER', 'ADMIN', 'SYSTEM_COMPANY', 'SYSTEM_DONATION')),
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------
-- orders
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    order_id              BIGSERIAL PRIMARY KEY,
    shopify_order_id      BIGINT      NOT NULL UNIQUE,
    shopify_order_number  INTEGER     NOT NULL UNIQUE,
    user_id               BIGINT      NOT NULL REFERENCES users(user_id),
    pack_count            INTEGER     NOT NULL CHECK (pack_count > 0),
    line_summary          TEXT        NOT NULL,
    set_code              VARCHAR(32) NULL,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------
-- order_items (added 2026-12-03): one row per Shopify line item, so a
-- mixed order keeps the set code and pack count of every line.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id  BIGSERIAL    PRIMARY KEY,
    order_id       BIGINT       NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    product_title  VARCHAR(200) NOT NULL,
    set_code       VARCHAR(32)  NULL,
    pack_count     INTEGER      NOT NULL CHECK (pack_count > 0)
);

-- ---------------------------------------------------------------------
-- inventory_bags (no placering / box_id columns by design)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS inventory_bags (
    inventar_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    original_order_id  BIGINT      NOT NULL REFERENCES orders(order_id),
    status             VARCHAR(16) NOT NULL DEFAULT 'ACTIVE'
                       CHECK (status IN ('ACTIVE', 'EMPTY')),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Added 2026-12-03 (idempotent on existing databases): the order line a bag
-- was opened from and the bag's own set lock. set_code is a set marker, not
-- a location (FR-005): NULL = mystery/custom bag, falls back to the order.
ALTER TABLE inventory_bags
    ADD COLUMN IF NOT EXISTS order_item_id BIGINT NULL REFERENCES order_items(order_item_id);
ALTER TABLE inventory_bags
    ADD COLUMN IF NOT EXISTS set_code VARCHAR(32) NULL;

-- ---------------------------------------------------------------------
-- card_sets (added Phase 13 / T088, is_active added T092): persisted Pokémon TCG expansions
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS card_sets (
    set_code       VARCHAR(32)  PRIMARY KEY,
    name           VARCHAR(160) NOT NULL,
    series         VARCHAR(120) NOT NULL,
    printed_total  INTEGER      NOT NULL CHECK (printed_total >= 0),
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE
);

ALTER TABLE card_sets
    ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;

-- ---------------------------------------------------------------------
-- card_catalog
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS card_catalog (
    univ_kort_id           VARCHAR(64)   PRIMARY KEY,
    cardmarket_product_id  BIGINT        NULL,
    name                   VARCHAR(160)  NOT NULL,
    set_code               VARCHAR(32)   NOT NULL,
    card_number            VARCHAR(32)   NOT NULL,
    variant                VARCHAR(32)   NOT NULL DEFAULT 'NORMAL',
    image_url              TEXT          NULL,
    cached_price           NUMERIC(10,2) NULL
                           CHECK (cached_price IS NULL OR cached_price >= 0),
    price_updated_at       TIMESTAMPTZ   NULL
);

-- ---------------------------------------------------------------------
-- card_items (immutable once the active stream bag is closed)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS card_items (
    unik_kort_id      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    univ_kort_id      VARCHAR(64) NOT NULL REFERENCES card_catalog(univ_kort_id),
    inventar_id       BIGINT      NOT NULL REFERENCES inventory_bags(inventar_id),
    current_owner_id  BIGINT      NOT NULL REFERENCES users(user_id),
    status            VARCHAR(24) NOT NULL DEFAULT 'IN_VAULT'
                      CHECK (status IN ('IN_VAULT', 'LOCKED_IN_TRADE', 'PENDING_SHIPMENT', 'SHIPPED')),
    is_hit            BOOLEAN     NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION prevent_card_item_delete()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_active_bag BIGINT;
BEGIN
    SELECT active_bag_id INTO current_active_bag
    FROM system_settings
    WHERE config_id = 1;

    IF OLD.status = 'IN_VAULT'
       AND current_active_bag IS NOT NULL
       AND OLD.inventar_id = current_active_bag
       AND NOT EXISTS (
           SELECT 1
           FROM ownership_logs ol
           WHERE ol.unik_kort_id = OLD.unik_kort_id
             AND ol.type <> 'INIT'
       )
    THEN
        RETURN OLD;
    END IF;

    RAISE EXCEPTION 'card_items rows cannot be deleted once finalized in vault (unik_kort_id=%)', OLD.unik_kort_id
        USING ERRCODE = 'restrict_violation';
END;
$$;

CREATE OR REPLACE TRIGGER prevent_card_item_delete
    BEFORE DELETE ON card_items
    FOR EACH ROW EXECUTE FUNCTION prevent_card_item_delete();

-- ---------------------------------------------------------------------
-- ownership_logs (append-only audit trail)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ownership_logs (
    log_id         BIGSERIAL   PRIMARY KEY,
    unik_kort_id   UUID        NOT NULL REFERENCES card_items(unik_kort_id),
    from_user_id   BIGINT      NULL REFERENCES users(user_id),
    to_user_id     BIGINT      NOT NULL REFERENCES users(user_id),
    type           VARCHAR(20) NOT NULL
                   CHECK (type IN ('INIT', 'TRADE', 'BUYBACK', 'DONATION', 'SHIPMENT')),
    reference_id   VARCHAR(64) NULL,
    actor_user_id  BIGINT      NULL REFERENCES users(user_id),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ownership_logs_from_user_matches_type CHECK (
        (type = 'INIT' AND from_user_id IS NULL)
        OR (type <> 'INIT' AND from_user_id IS NOT NULL)
    )
);

CREATE OR REPLACE FUNCTION prevent_ownership_log_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_active_bag BIGINT;
BEGIN
    IF TG_OP = 'DELETE' AND OLD.type = 'INIT' THEN
        SELECT active_bag_id INTO current_active_bag
        FROM system_settings
        WHERE config_id = 1;

        IF current_active_bag IS NOT NULL
           AND EXISTS (
               SELECT 1
               FROM card_items c
               WHERE c.unik_kort_id = OLD.unik_kort_id
                 AND c.status = 'IN_VAULT'
                 AND c.inventar_id = current_active_bag
           )
           AND NOT EXISTS (
               SELECT 1
               FROM ownership_logs ol
               WHERE ol.unik_kort_id = OLD.unik_kort_id
                 AND ol.type <> 'INIT'
           )
        THEN
            RETURN OLD;
        END IF;
    END IF;

    RAISE EXCEPTION 'ownership_logs is append-only (% rejected on log_id=%)', TG_OP, OLD.log_id
        USING ERRCODE = 'restrict_violation';
END;
$$;

CREATE OR REPLACE TRIGGER prevent_ownership_log_mutation
    BEFORE UPDATE OR DELETE ON ownership_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_ownership_log_mutation();

-- ---------------------------------------------------------------------
-- shipments
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS shipments (
    shipment_id  BIGSERIAL    PRIMARY KEY,
    user_id      BIGINT       NOT NULL REFERENCES users(user_id),
    status       VARCHAR(20)  NOT NULL DEFAULT 'REQUESTED'
                 CHECK (status IN ('REQUESTED', 'PICKING', 'SHIPPED', 'CANCELLED')),
    tracking_nr  VARCHAR(100) NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    shipped_at   TIMESTAMPTZ  NULL
);

CREATE TABLE IF NOT EXISTS shipment_items (
    shipment_id   BIGINT      NOT NULL REFERENCES shipments(shipment_id),
    unik_kort_id  UUID        NOT NULL UNIQUE REFERENCES card_items(unik_kort_id),
    picked_at     TIMESTAMPTZ NULL,
    PRIMARY KEY (shipment_id, unik_kort_id)
);

-- ---------------------------------------------------------------------
-- trade_proposals & trade_proposal_offers (added Phase 13 / T091)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS trade_proposals (
    proposal_id     BIGSERIAL   PRIMARY KEY,
    from_user_id    BIGINT      NOT NULL REFERENCES users(user_id),
    to_user_id      BIGINT      NOT NULL REFERENCES users(user_id),
    wanted_card_id  UUID        NOT NULL REFERENCES card_items(unik_kort_id),
    status          VARCHAR(16) NOT NULL DEFAULT 'PENDING'
                    CHECK (status IN ('PENDING', 'ACCEPTED', 'CANCELLED')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ NULL,
    CONSTRAINT trade_proposals_distinct_users CHECK (from_user_id <> to_user_id)
);

CREATE TABLE IF NOT EXISTS trade_proposal_offers (
    proposal_id   BIGINT NOT NULL REFERENCES trade_proposals(proposal_id) ON DELETE CASCADE,
    unik_kort_id  UUID   NOT NULL REFERENCES card_items(unik_kort_id),
    PRIMARY KEY (proposal_id, unik_kort_id)
);

-- ---------------------------------------------------------------------
-- system_settings (singleton row, config_id = 1)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS system_settings (
    config_id           INTEGER       PRIMARY KEY DEFAULT 1 CHECK (config_id = 1),
    bulk_threshold_dkk  NUMERIC(10,2) NOT NULL DEFAULT 10.00 CHECK (bulk_threshold_dkk >= 0),
    vault_aging_days    INTEGER       NOT NULL DEFAULT 60 CHECK (vault_aging_days >= 0),
    active_bag_id       BIGINT        NULL REFERENCES inventory_bags(inventar_id),
    active_set_code     VARCHAR(32)   NOT NULL DEFAULT 'ALL',
    updated_at          TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------
-- Performance indexes
-- ---------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_card_catalog_set_number      ON card_catalog (set_code, card_number);
CREATE INDEX IF NOT EXISTS idx_card_items_owner_status      ON card_items (current_owner_id, status);
CREATE INDEX IF NOT EXISTS idx_card_items_inventar_id       ON card_items (inventar_id);
CREATE INDEX IF NOT EXISTS idx_card_items_status_created_at ON card_items (status, created_at);
CREATE INDEX IF NOT EXISTS idx_ownership_logs_card_created  ON ownership_logs (unik_kort_id, created_at);
CREATE INDEX IF NOT EXISTS idx_users_name_lower             ON users (LOWER(name));
CREATE INDEX IF NOT EXISTS idx_users_twitch_lower           ON users (LOWER(twitch_name));
CREATE INDEX IF NOT EXISTS idx_order_items_order           ON order_items (order_id, order_item_id);
CREATE INDEX IF NOT EXISTS idx_inventory_bags_order_item   ON inventory_bags (order_item_id);
CREATE INDEX IF NOT EXISTS idx_trade_proposals_status_users ON trade_proposals (status, from_user_id, to_user_id);
CREATE INDEX IF NOT EXISTS idx_trade_proposals_wanted_card  ON trade_proposals (wanted_card_id);
CREATE INDEX IF NOT EXISTS idx_trade_proposal_offers_card   ON trade_proposal_offers (unik_kort_id);

-- ---------------------------------------------------------------------
-- Seed: singleton settings row
-- ---------------------------------------------------------------------
INSERT INTO system_settings (config_id) VALUES (1)
ON CONFLICT (config_id) DO NOTHING;

-- ---------------------------------------------------------------------
-- Seed: system accounts (non-loginable: password_hash IS NULL)
-- ---------------------------------------------------------------------
INSERT INTO users (name, email, password_hash, role) VALUES
    ('Pack Med Os (Firma)',    'system-company@packmedos.invalid',  NULL, 'SYSTEM_COMPANY'),
    ('Pack Med Os (Donation)', 'system-donation@packmedos.invalid', NULL, 'SYSTEM_DONATION')
ON CONFLICT (email) DO NOTHING;

-- ---------------------------------------------------------------------
-- Seed: card_sets (official PokemonTCG/pokemon-tcg-data sets/en.json metadata)
-- ---------------------------------------------------------------------
INSERT INTO card_sets (set_code, name, series, printed_total, is_active) VALUES
    ('sv3pt5', '151',                 'Scarlet & Violet', 165, TRUE),
    ('sv4pt5', 'Paldean Fates',       'Scarlet & Violet',  91, FALSE),
    ('sv6',    'Twilight Masquerade', 'Scarlet & Violet', 167, TRUE),
    ('sv7',    'Stellar Crown',       'Scarlet & Violet', 142, TRUE),
    ('sv8',    'Surging Sparks',      'Scarlet & Violet', 191, TRUE)
ON CONFLICT (set_code) DO NOTHING;

-- ---------------------------------------------------------------------
-- Seed: card catalog (offline fallback; prices in DKK, synthetic/indicative)
-- price_updated_at stays NULL so the 30-min cache treats them as stale.
-- ---------------------------------------------------------------------
INSERT INTO card_catalog (univ_kort_id, name, set_code, card_number, variant, image_url, cached_price) VALUES
    ('sv3pt5-001', 'Bulbasaur',  'sv3pt5', '001', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/1.png',     1.50),
    ('sv3pt5-004', 'Charmander', 'sv3pt5', '004', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/4.png',     2.00),
    ('sv3pt5-007', 'Squirtle',   'sv3pt5', '007', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/7.png',     1.50),
    ('sv3pt5-025', 'Pikachu',    'sv3pt5', '025', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/25.png',    3.00),
    ('sv3pt5-151', 'Mew ex',     'sv3pt5', '151', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/151.png',  25.00),
    ('sv3pt5-199', 'Charizard ex','sv3pt5','199', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/199.png', 850.00),
    ('sv7-001',    'Bulbasaur',  'sv7',    '001', 'NORMAL', 'https://images.pokemontcg.io/sv7/1.png',        1.00)
ON CONFLICT (univ_kort_id) DO NOTHING;

-- Phase 13 (2026-12-03): multi-set catalog for the Streamer card grid.
-- Names/numbers checked against api.pokemontcg.io; prices are indicative DKK.
INSERT INTO card_catalog (univ_kort_id, name, set_code, card_number, variant, image_url, cached_price) VALUES
    ('sv3pt5-003', 'Venusaur ex',           'sv3pt5', '003', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/3.png',     35.00),
    ('sv3pt5-009', 'Blastoise ex',          'sv3pt5', '009', 'NORMAL', 'https://images.pokemontcg.io/sv3pt5/9.png',     45.00),
    ('sv3pt5-173', 'Pikachu',               'sv3pt5', '173', 'IR',     'https://images.pokemontcg.io/sv3pt5/173.png',  180.00),
    ('sv7-028',    'Cinderace ex',          'sv7',    '028', 'NORMAL', 'https://images.pokemontcg.io/sv7/28.png',       15.00),
    ('sv7-128',    'Terapagos ex',          'sv7',    '128', 'NORMAL', 'https://images.pokemontcg.io/sv7/128.png',      35.00),
    ('sv7-170',    'Terapagos ex',          'sv7',    '170', 'SIR',    'https://images.pokemontcg.io/sv7/170.png',     420.00),
    ('sv8-057',    'Pikachu ex',            'sv8',    '057', 'NORMAL', 'https://images.pokemontcg.io/sv8/57.png',       65.00),
    ('sv8-238',    'Pikachu ex',            'sv8',    '238', 'SIR',    'https://images.pokemontcg.io/sv8/238.png',     900.00),
    ('sv6-025',    'Teal Mask Ogerpon ex',  'sv6',    '025', 'NORMAL', 'https://images.pokemontcg.io/sv6/25.png',       20.00),
    ('sv6-106',    'Greninja ex',           'sv6',    '106', 'NORMAL', 'https://images.pokemontcg.io/sv6/106.png',      30.00),
    ('sv6-141',    'Bloodmoon Ursaluna ex', 'sv6',    '141', 'NORMAL', 'https://images.pokemontcg.io/sv6/141.png',      25.00),
    ('sv4pt5-054', 'Charizard ex',          'sv4pt5', '054', 'NORMAL', 'https://images.pokemontcg.io/sv4pt5/54.png',    40.00),
    ('sv4pt5-234', 'Charizard ex',          'sv4pt5', '234', 'SIR',    'https://images.pokemontcg.io/sv4pt5/234.png', 1100.00)
ON CONFLICT (univ_kort_id) DO NOTHING;

-- The 9 basic Energy cards: set_code 'ENERGY' passes every set lock (D2).
INSERT INTO card_catalog (univ_kort_id, name, set_code, card_number, variant, image_url, cached_price) VALUES
    ('sve-001', 'Basic Grass Energy',     'ENERGY', '001', 'NORMAL', 'https://images.pokemontcg.io/sve/1.png',   0.50),
    ('sve-002', 'Basic Fire Energy',      'ENERGY', '002', 'NORMAL', 'https://images.pokemontcg.io/sve/2.png',   0.50),
    ('sve-003', 'Basic Water Energy',     'ENERGY', '003', 'NORMAL', 'https://images.pokemontcg.io/sve/3.png',   0.50),
    ('sve-004', 'Basic Lightning Energy', 'ENERGY', '004', 'NORMAL', 'https://images.pokemontcg.io/sve/4.png',   0.50),
    ('sve-005', 'Basic Psychic Energy',   'ENERGY', '005', 'NORMAL', 'https://images.pokemontcg.io/sve/5.png',   0.50),
    ('sve-006', 'Basic Fighting Energy',  'ENERGY', '006', 'NORMAL', 'https://images.pokemontcg.io/sve/6.png',   0.50),
    ('sve-007', 'Basic Darkness Energy',  'ENERGY', '007', 'NORMAL', 'https://images.pokemontcg.io/sve/7.png',   0.50),
    ('sve-008', 'Basic Metal Energy',     'ENERGY', '008', 'NORMAL', 'https://images.pokemontcg.io/sve/8.png',   0.50),
    ('sm1-172', 'Fairy Energy',           'ENERGY', '172', 'NORMAL', 'https://images.pokemontcg.io/sm1/172.png', 0.50)
ON CONFLICT (univ_kort_id) DO NOTHING;
