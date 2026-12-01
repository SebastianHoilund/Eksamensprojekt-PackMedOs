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
-- inventory_bags (no placering / box_id columns by design)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS inventory_bags (
    inventar_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    original_order_id  BIGINT      NOT NULL REFERENCES orders(order_id),
    status             VARCHAR(16) NOT NULL DEFAULT 'ACTIVE'
                       CHECK (status IN ('ACTIVE', 'EMPTY')),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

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
-- card_items (physical copies; never deleted)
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
BEGIN
    RAISE EXCEPTION 'card_items rows cannot be deleted (unik_kort_id=%)', OLD.unik_kort_id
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
BEGIN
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
