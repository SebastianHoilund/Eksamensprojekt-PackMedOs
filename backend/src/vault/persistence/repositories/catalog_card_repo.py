"""Catalog lookup, manual catalog fallback, 30-min price cache, atomic card
registration (``card_items`` + ``ownership_logs`` ``INIT``) and FR-010
correction without deletion or extra audit log rows.

Raw parameterised SQL only (no ORM). Stateless: every method operates on the
caller's ``psycopg.Connection`` inside an explicit ACID transaction.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import psycopg

from vault.domain.errors import (
    ConflictError,
    NotFoundError,
    UpstreamUnavailableError,
    ValidationError,
)
from vault.domain.models import (
    ALL_SETS,
    BagStatus,
    CardCatalogEntry,
    CardHistory,
    CardItem,
    CardSet,
    CardStatus,
    CardWithDetails,
    ImportedSetResult,
    ManualCardInput,
    OwnershipEventType,
    OwnershipLogDetail,
    OwnershipLogEntry,
    RegisteredCard,
    User,
    UserPortfolio,
    UserRole,
    VaultOverview,
)
from vault.domain.ports import CardPricingPort
from vault.domain.rules import (
    DEFAULT_BULK_THRESHOLD_DKK,
    classify_is_hit,
    is_price_cache_fresh,
    sanitize_text,
)

_CATALOG_COLUMNS = (
    "univ_kort_id, cardmarket_product_id, name, set_code, card_number, "
    "variant, image_url, cached_price, price_updated_at"
)

_CARD_ITEM_COLUMNS = (
    "unik_kort_id, univ_kort_id, inventar_id, current_owner_id, "
    "status, is_hit, created_at"
)


def _to_catalog_entry(row: dict) -> CardCatalogEntry:
    raw_price = row["cached_price"]
    cached_price = (
        None
        if raw_price is None
        else (raw_price if isinstance(raw_price, Decimal) else Decimal(str(raw_price)))
    )
    return CardCatalogEntry(
        univ_kort_id=row["univ_kort_id"],
        cardmarket_product_id=row["cardmarket_product_id"],
        name=row["name"],
        set_code=row["set_code"],
        card_number=row["card_number"],
        variant=row["variant"],
        image_url=row["image_url"],
        cached_price=cached_price,
        price_updated_at=row["price_updated_at"],
    )


def _to_card_item(row: dict) -> CardItem:
    raw_uuid = row["unik_kort_id"]
    card_uuid = raw_uuid if isinstance(raw_uuid, UUID) else UUID(str(raw_uuid))
    return CardItem(
        unik_kort_id=card_uuid,
        univ_kort_id=row["univ_kort_id"],
        inventar_id=row["inventar_id"],
        current_owner_id=row["current_owner_id"],
        is_hit=bool(row["is_hit"]),
        status=CardStatus(row["status"]),
        created_at=row["created_at"],
    )


_USER_COLUMNS = "user_id, name, twitch_name, email, store_credit, role, created_at"

_CARD_DETAIL_SELECT = """
    SELECT c.unik_kort_id, c.univ_kort_id, c.inventar_id, c.current_owner_id,
           c.status, c.is_hit, c.created_at,
           b.status AS bag_status,
           cc.cardmarket_product_id, cc.name, cc.set_code, cc.card_number, cc.variant,
           cc.image_url, cc.cached_price, cc.price_updated_at
    FROM card_items c
    JOIN inventory_bags b ON b.inventar_id = c.inventar_id
    JOIN card_catalog cc ON cc.univ_kort_id = c.univ_kort_id
"""


# Card details plus the current owner, for searches spanning several owners.
_CARD_SEARCH_SELECT = """
    SELECT c.unik_kort_id, c.univ_kort_id, c.inventar_id, c.current_owner_id,
           c.status, c.is_hit, c.created_at,
           b.status AS bag_status,
           cc.cardmarket_product_id, cc.name, cc.set_code, cc.card_number, cc.variant,
           cc.image_url, cc.cached_price, cc.price_updated_at,
           u.user_id AS owner_user_id, u.name AS owner_name,
           u.twitch_name AS owner_twitch_name, u.email AS owner_email,
           u.store_credit AS owner_store_credit, u.role AS owner_role,
           u.created_at AS owner_created_at
    FROM card_items c
    JOIN inventory_bags b ON b.inventar_id = c.inventar_id
    JOIN card_catalog cc ON cc.univ_kort_id = c.univ_kort_id
    JOIN users u ON u.user_id = c.current_owner_id
"""


def _owner_from_row(row: dict) -> User:
    # password_hash is deliberately not selected: read models never carry it
    return User(
        user_id=row["owner_user_id"],
        name=row["owner_name"],
        email=row["owner_email"],
        role=UserRole(row["owner_role"]),
        twitch_name=row["owner_twitch_name"],
        store_credit=row["owner_store_credit"],
        created_at=row["owner_created_at"],
    )


def _to_user(row: dict) -> User:
    # password_hash is deliberately not selected: read models never carry it
    return User(
        user_id=row["user_id"],
        name=row["name"],
        email=row["email"],
        role=UserRole(row["role"]),
        twitch_name=row["twitch_name"],
        store_credit=row["store_credit"],
        created_at=row["created_at"],
    )


def _to_card_with_details(row: dict, owner: User) -> CardWithDetails:
    return CardWithDetails(
        card=_to_card_item(row),
        bag_status=BagStatus(row["bag_status"]),
        owner=owner,
        catalog=_to_catalog_entry(row),
    )


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class CatalogCardRepository:
    def list_card_sets(
        self, conn: psycopg.Connection, *, active_only: bool = False
    ) -> list[CardSet]:
        where_sql = "WHERE is_active = TRUE " if active_only else ""
        rows = conn.execute(
            "SELECT set_code, name, series, printed_total, is_active "
            f"FROM card_sets {where_sql}"
            "ORDER BY set_code ASC"
        ).fetchall()
        return [
            CardSet(
                set_code=r["set_code"],
                name=r["name"],
                series=r["series"],
                printed_total=int(r["printed_total"]),
                is_active=bool(r["is_active"]),
            )
            for r in rows
        ]

    def set_card_set_active(
        self, conn: psycopg.Connection, set_code: str, *, is_active: bool
    ) -> CardSet:
        clean_code = sanitize_text(set_code)
        if not clean_code:
            raise ValidationError("set_code must not be blank")
        row = conn.execute(
            "UPDATE card_sets SET is_active = %s "
            "WHERE set_code = %s "
            "RETURNING set_code, name, series, printed_total, is_active",
            (is_active, clean_code),
        ).fetchone()
        if row is None:
            raise NotFoundError(f"Card set '{clean_code}' not found")
        return CardSet(
            set_code=row["set_code"],
            name=row["name"],
            series=row["series"],
            printed_total=int(row["printed_total"]),
            is_active=bool(row["is_active"]),
        )

    def upsert_card_set_with_cards(
        self,
        conn: psycopg.Connection,
        card_set: CardSet,
        cards: list[CardCatalogEntry],
    ) -> ImportedSetResult:
        """Upsert one ``card_sets`` row (preserving ``is_active`` if already present)
        and bulk-insert its cards into ``card_catalog`` (``ON CONFLICT DO NOTHING``).
        """
        clean_code = sanitize_text(card_set.set_code)
        if not clean_code:
            raise ValidationError("set_code must not be blank")
        set_row = conn.execute(
            "INSERT INTO card_sets (set_code, name, series, printed_total, is_active) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (set_code) DO UPDATE "
            "SET name = EXCLUDED.name, "
            "    series = EXCLUDED.series, "
            "    printed_total = EXCLUDED.printed_total "
            "RETURNING set_code, name, series, printed_total, is_active",
            (
                clean_code,
                sanitize_text(card_set.name),
                sanitize_text(card_set.series),
                int(card_set.printed_total),
                bool(card_set.is_active),
            ),
        ).fetchone()
        assert set_row is not None
        persisted_set = CardSet(
            set_code=set_row["set_code"],
            name=set_row["name"],
            series=set_row["series"],
            printed_total=int(set_row["printed_total"]),
            is_active=bool(set_row["is_active"]),
        )

        before_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM card_catalog WHERE set_code = %s",
            (clean_code,),
        ).fetchone()
        before_count = int(before_row["cnt"]) if before_row else 0

        if cards:
            now = datetime.now(timezone.utc)
            rows = [
                (
                    c.univ_kort_id,
                    c.name,
                    c.set_code,
                    c.card_number,
                    c.variant,
                    c.image_url,
                    c.cached_price,
                    c.price_updated_at or now,
                )
                for c in cards
            ]
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO card_catalog "
                    "  (univ_kort_id, name, set_code, card_number, variant, "
                    "   image_url, cached_price, price_updated_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                    "ON CONFLICT (univ_kort_id) DO NOTHING",
                    rows,
                )

        after_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM card_catalog WHERE set_code = %s",
            (clean_code,),
        ).fetchone()
        after_count = int(after_row["cnt"]) if after_row else before_count
        return ImportedSetResult(
            card_set=persisted_set,
            cards_imported=max(0, after_count - before_count),
        )

    def get_catalog_entry(
        self,
        conn: psycopg.Connection,
        univ_kort_id: str,
        *,
        for_update: bool = False,
    ) -> CardCatalogEntry | None:
        lock = " FOR UPDATE" if for_update else ""
        row = conn.execute(
            f"SELECT {_CATALOG_COLUMNS} FROM card_catalog WHERE univ_kort_id = %s{lock}",
            (univ_kort_id,),
        ).fetchone()
        return _to_catalog_entry(row) if row else None

    def search_catalog(
        self,
        conn: psycopg.Connection,
        *,
        set_code: str | None = None,
        card_number: str | None = None,
        q: str | None = None,
    ) -> list[CardCatalogEntry]:
        clauses: list[str] = []
        params: list[object] = []

        if set_code is not None:
            clean_set = sanitize_text(set_code)
            if clean_set and clean_set.casefold() != ALL_SETS.casefold():
                clauses.append("LOWER(set_code) = LOWER(%s)")
                params.append(clean_set)

        if card_number is not None:
            clean_num = sanitize_text(card_number)
            if clean_num:
                clauses.append("LOWER(card_number) = LOWER(%s)")
                params.append(clean_num)

        if q is not None:
            clean_q = sanitize_text(q)
            if clean_q:
                pattern = f"%{_escape_like(clean_q)}%"
                clauses.append(
                    "(name ILIKE %s ESCAPE '\\' "
                    "OR card_number ILIKE %s ESCAPE '\\' "
                    "OR univ_kort_id ILIKE %s ESCAPE '\\')"
                )
                params.extend([pattern, pattern, pattern])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"""
            SELECT {_CATALOG_COLUMNS}
            FROM card_catalog
            {where_sql}
            ORDER BY set_code ASC, card_number ASC, variant ASC, univ_kort_id ASC
            """,
            params,
        ).fetchall()
        return [_to_catalog_entry(r) for r in rows]

    def upsert_manual_catalog_entry(
        self,
        conn: psycopg.Connection,
        *,
        univ_kort_id: str,
        manual: ManualCardInput,
    ) -> CardCatalogEntry:
        clean_id = sanitize_text(univ_kort_id)
        clean_name = sanitize_text(manual.name)
        clean_set = sanitize_text(manual.set_code)
        clean_number = sanitize_text(manual.card_number)
        clean_variant = sanitize_text(manual.variant or "NORMAL") or "NORMAL"
        clean_image = sanitize_text(manual.image_url) if manual.image_url else None
        clean_image = clean_image or None

        if not clean_id or not clean_name or not clean_set or not clean_number:
            raise ValidationError(
                "univ_kort_id, name, set_code and card_number must not be blank"
            )

        row = conn.execute(
            f"""
            INSERT INTO card_catalog (univ_kort_id, name, set_code, card_number, variant, image_url)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (univ_kort_id) DO UPDATE
                SET name = EXCLUDED.name,
                    set_code = EXCLUDED.set_code,
                    card_number = EXCLUDED.card_number,
                    variant = EXCLUDED.variant,
                    image_url = COALESCE(EXCLUDED.image_url, card_catalog.image_url)
            RETURNING {_CATALOG_COLUMNS}
            """,
            (clean_id, clean_name, clean_set, clean_number, clean_variant, clean_image),
        ).fetchone()
        return _to_catalog_entry(row)

    def update_cached_price(
        self,
        conn: psycopg.Connection,
        univ_kort_id: str,
        price_dkk: Decimal,
        *,
        updated_at: datetime | None = None,
    ) -> CardCatalogEntry:
        if (
            isinstance(price_dkk, bool)
            or not isinstance(price_dkk, Decimal)
            or not price_dkk.is_finite()
            or price_dkk < Decimal("0")
        ):
            raise ValidationError("price_dkk must be a non-negative Decimal")
        stamp = datetime.now(timezone.utc) if updated_at is None else updated_at
        row = conn.execute(
            f"""
            UPDATE card_catalog
            SET cached_price = %s,
                price_updated_at = %s
            WHERE univ_kort_id = %s
            RETURNING {_CATALOG_COLUMNS}
            """,
            (price_dkk, stamp, univ_kort_id),
        ).fetchone()
        if row is None:
            raise NotFoundError(f"Catalog card {univ_kort_id} not found")
        return _to_catalog_entry(row)

    def ensure_fresh_price(
        self,
        conn: psycopg.Connection,
        entry: CardCatalogEntry,
        pricing: CardPricingPort | None,
        *,
        now: datetime | None = None,
    ) -> CardCatalogEntry:
        """Return ``entry`` with a fresh (< 30 min) ``cached_price`` when available.

        Preserves any existing ``cached_price`` if ``pricing`` is ``None``,
        returns ``None``, or raises ``UpstreamUnavailableError`` (FR-008, FR-009).
        """
        current = datetime.now(timezone.utc) if now is None else now
        if is_price_cache_fresh(entry.price_updated_at, current):
            return entry
        if pricing is None:
            return entry
        try:
            fetched = pricing.fetch_price_dkk(entry.univ_kort_id, entry.variant)
        except UpstreamUnavailableError:
            fetched = None
        if fetched is None:
            return entry
        return self.update_cached_price(
            conn, entry.univ_kort_id, fetched, updated_at=current
        )

    def register_card_item(
        self,
        conn: psycopg.Connection,
        *,
        univ_kort_id: str,
        inventar_id: int,
        owner_user_id: int,
        is_hit: bool,
        actor_user_id: int,
        reference_id: str | None = None,
    ) -> CardItem:
        """Atomically create an ``IN_VAULT`` ``CardItem`` and its ``INIT`` ``OwnershipLog``."""
        item_row = conn.execute(
            f"""
            INSERT INTO card_items (univ_kort_id, inventar_id, current_owner_id, status, is_hit)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING {_CARD_ITEM_COLUMNS}
            """,
            (
                univ_kort_id,
                inventar_id,
                owner_user_id,
                CardStatus.IN_VAULT.value,
                is_hit,
            ),
        ).fetchone()
        item = _to_card_item(item_row)

        conn.execute(
            """
            INSERT INTO ownership_logs (
                unik_kort_id, from_user_id, to_user_id, type, reference_id, actor_user_id
            )
            VALUES (%s, NULL, %s, %s, %s, %s)
            """,
            (
                item.unik_kort_id,
                owner_user_id,
                OwnershipEventType.INIT.value,
                reference_id,
                actor_user_id,
            ),
        )
        return item

    def correct_card(
        self,
        conn: psycopg.Connection,
        unik_kort_id: UUID,
        *,
        univ_kort_id: str | None = None,
        inventar_id: int | None = None,
        is_hit: bool | None = None,
        bulk_threshold_dkk: Decimal = DEFAULT_BULK_THRESHOLD_DKK,
    ) -> RegisteredCard:
        """FR-010 correction of an ``IN_VAULT`` card without deletion or ``OwnershipLog`` row."""
        if univ_kort_id is None and inventar_id is None and is_hit is None:
            raise ValidationError("At least one correction field must be provided")

        clean_univ_id: str | None = None
        if univ_kort_id is not None:
            clean_univ_id = sanitize_text(univ_kort_id)
            if not clean_univ_id:
                raise ValidationError("univ_kort_id must not be blank")

        current_row = conn.execute(
            f"SELECT {_CARD_ITEM_COLUMNS} FROM card_items WHERE unik_kort_id = %s FOR UPDATE",
            (unik_kort_id,),
        ).fetchone()
        if current_row is None:
            raise NotFoundError(f"Card {unik_kort_id} not found")

        if current_row["status"] != CardStatus.IN_VAULT.value:
            raise ConflictError(
                f"Card {unik_kort_id} has status {current_row['status']} and cannot be corrected"
            )

        target_univ_id = clean_univ_id if clean_univ_id is not None else current_row["univ_kort_id"]
        catalog_entry = self.get_catalog_entry(conn, target_univ_id)
        if catalog_entry is None:
            raise NotFoundError(f"Catalog card {target_univ_id} not found")

        if inventar_id is not None:
            bag_row = conn.execute(
                "SELECT inventar_id, status FROM inventory_bags WHERE inventar_id = %s FOR UPDATE",
                (inventar_id,),
            ).fetchone()
            if bag_row is None:
                raise NotFoundError(f"Bag {inventar_id} not found")
            if bag_row["status"] != BagStatus.ACTIVE.value:
                raise ConflictError(
                    f"Target bag {inventar_id} has status {bag_row['status']} and cannot receive cards"
                )
            target_bag_id = inventar_id
        else:
            target_bag_id = current_row["inventar_id"]

        if is_hit is not None:
            target_is_hit = classify_is_hit(
                catalog_entry.cached_price,
                bulk_threshold_dkk,
                is_hit_override=is_hit,
            )
        elif clean_univ_id is not None:
            target_is_hit = classify_is_hit(catalog_entry.cached_price, bulk_threshold_dkk)
        else:
            target_is_hit = bool(current_row["is_hit"])

        updated_row = conn.execute(
            f"""
            UPDATE card_items
            SET univ_kort_id = %s,
                    inventar_id = %s,
                    is_hit = %s
            WHERE unik_kort_id = %s
            RETURNING {_CARD_ITEM_COLUMNS}
            """,
            (target_univ_id, target_bag_id, target_is_hit, unik_kort_id),
        ).fetchone()
        return RegisteredCard(item=_to_card_item(updated_row), card=catalog_entry)

    def delete_active_stream_card(
        self,
        conn: psycopg.Connection,
        unik_kort_id: UUID,
        *,
        active_bag_id: int | None,
    ) -> None:
        """Hard-delete a freshly scanned card while its bag is still open on stream.

        Once ``active_bag_id`` is closed (or the card has left ``IN_VAULT`` /
        accrued any post-``INIT`` ownership history), deletion is rejected with
        ``ConflictError`` (and also blocked by PostgreSQL triggers).
        """
        current_row = conn.execute(
            f"SELECT {_CARD_ITEM_COLUMNS} FROM card_items WHERE unik_kort_id = %s FOR UPDATE",
            (unik_kort_id,),
        ).fetchone()
        if current_row is None:
            raise NotFoundError(f"Card {unik_kort_id} not found")

        if active_bag_id is None or current_row["inventar_id"] != active_bag_id:
            raise ConflictError(
                f"Card {unik_kort_id} can only be deleted while its bag (#{current_row['inventar_id']}) "
                "is the active stream bag"
            )

        if current_row["status"] != CardStatus.IN_VAULT.value:
            raise ConflictError(
                f"Card {unik_kort_id} has status {current_row['status']} and cannot be deleted"
            )

        has_post_init_events = conn.execute(
            """
            SELECT EXISTS (
                SELECT 1 FROM ownership_logs
                WHERE unik_kort_id = %s AND type <> %s
            ) AS has_history
            """,
            (unik_kort_id, OwnershipEventType.INIT.value),
        ).fetchone()["has_history"]
        if has_post_init_events:
            raise ConflictError(
                f"Card {unik_kort_id} already has ownership history and cannot be deleted"
            )

        conn.execute(
            "DELETE FROM ownership_logs WHERE unik_kort_id = %s AND type = %s",
            (unik_kort_id, OwnershipEventType.INIT.value),
        )
        conn.execute(
            "DELETE FROM card_items WHERE unik_kort_id = %s",
            (unik_kort_id,),
        )

    def get_user_portfolio_cards(
        self, conn: psycopg.Connection, user_id: int
    ) -> UserPortfolio | None:
        """The user plus their ``IN_VAULT`` cards and ``SHIPPED`` history (FR-017).

        Returns ``None`` if the user does not exist. Cards that are locked or
        pending are in neither list; cards owned by anyone else never appear.
        Both lists are newest first, ties broken by card id so the order is stable.
        """
        user_row = conn.execute(
            f"SELECT {_USER_COLUMNS} FROM users WHERE user_id = %s", (user_id,)
        ).fetchone()
        if user_row is None:
            return None
        user = _to_user(user_row)

        rows = conn.execute(
            f"{_CARD_DETAIL_SELECT} "
            "WHERE c.current_owner_id = %s AND c.status IN ('IN_VAULT', 'SHIPPED') "
            "ORDER BY c.created_at DESC, c.unik_kort_id",
            (user_id,),
        ).fetchall()

        in_vault: list[CardWithDetails] = []
        history: list[CardWithDetails] = []
        for row in rows:
            item = _to_card_with_details(row, user)
            (in_vault if item.card.status is CardStatus.IN_VAULT else history).append(item)
        return UserPortfolio(user, tuple(in_vault), tuple(history))

    def get_card_history(
        self, conn: psycopg.Connection, unik_kort_id: UUID
    ) -> CardHistory | None:
        """The card with its current owner and catalog entry, and every
        ``OwnershipLog`` entry for it, oldest first (``None`` for an unknown card)."""
        row = conn.execute(
            f"{_CARD_SEARCH_SELECT} WHERE c.unik_kort_id = %s", (unik_kort_id,)
        ).fetchone()
        if row is None:
            return None
        details = _to_card_with_details(row, _owner_from_row(row))

        log_rows = conn.execute(
            """
            SELECT l.log_id, l.unik_kort_id, l.from_user_id, l.to_user_id, l.type,
                   l.reference_id, l.actor_user_id, l.created_at,
                   t.name AS to_name, t.twitch_name AS to_twitch, t.email AS to_email,
                   t.store_credit AS to_credit, t.role AS to_role, t.created_at AS to_created,
                   f.name AS from_name, f.twitch_name AS from_twitch, f.email AS from_email,
                   f.store_credit AS from_credit, f.role AS from_role,
                   f.created_at AS from_created
            FROM ownership_logs l
            JOIN users t ON t.user_id = l.to_user_id
            LEFT JOIN users f ON f.user_id = l.from_user_id
            WHERE l.unik_kort_id = %s
            ORDER BY l.created_at ASC, l.log_id ASC
            """,
            (unik_kort_id,),
        ).fetchall()

        def user(r: dict, prefix: str, user_id: int) -> User:
            return User(
                user_id=user_id,
                name=r[f"{prefix}_name"],
                twitch_name=r[f"{prefix}_twitch"],
                email=r[f"{prefix}_email"],
                store_credit=r[f"{prefix}_credit"],
                role=UserRole(r[f"{prefix}_role"]),
                created_at=r[f"{prefix}_created"],
            )

        events = tuple(
            OwnershipLogDetail(
                entry=OwnershipLogEntry(
                    log_id=r["log_id"],
                    unik_kort_id=details.card.unik_kort_id,
                    to_user_id=r["to_user_id"],
                    type=OwnershipEventType(r["type"]),
                    from_user_id=r["from_user_id"],
                    reference_id=r["reference_id"],
                    actor_user_id=r["actor_user_id"],
                    created_at=r["created_at"],
                ),
                to_user=user(r, "to", r["to_user_id"]),
                from_user=(
                    user(r, "from", r["from_user_id"]) if r["from_user_id"] is not None else None
                ),
            )
            for r in log_rows
        )
        return CardHistory(
            card=details.card, owner=details.owner, catalog=details.catalog, events=events
        )

    def get_vault_overview_metrics(
        self, conn: psycopg.Connection, *, older_than_days: int
    ) -> VaultOverview:
        """Key figures and aged cards for the vault overview (FR-013).

        Only ``IN_VAULT`` cards in ``ACTIVE`` bags count; ``EMPTY`` bags are always
        left out. ``active_bags_count`` is the number of ``ACTIVE`` bags holding such
        cards and ``affected_customers_count`` the number of distinct ``CUSTOMER``
        owners (system accounts are not customers). ``aging_cards`` are the cards
        registered more than ``older_than_days`` days ago, oldest first.
        """
        if (
            isinstance(older_than_days, bool)
            or not isinstance(older_than_days, int)
            or older_than_days < 0
        ):
            raise ValidationError("older_than_days must be a non-negative integer")

        in_vault_filter = "c.status = 'IN_VAULT' AND b.status = 'ACTIVE'"
        counts = conn.execute(
            f"""
            SELECT COUNT(*) AS total_in_vault_cards,
                   COUNT(DISTINCT c.inventar_id) AS active_bags_count,
                   COUNT(DISTINCT c.current_owner_id)
                       FILTER (WHERE u.role = 'CUSTOMER') AS affected_customers_count
            FROM card_items c
            JOIN inventory_bags b ON b.inventar_id = c.inventar_id
            JOIN users u ON u.user_id = c.current_owner_id
            WHERE {in_vault_filter}
            """
        ).fetchone()
        rows = conn.execute(
            f"{_CARD_SEARCH_SELECT} "
            f"WHERE {in_vault_filter} "
            "AND c.created_at < NOW() - make_interval(days => %s) "
            "ORDER BY c.created_at ASC, c.unik_kort_id ASC",
            (older_than_days,),
        ).fetchall()
        return VaultOverview(
            total_in_vault_cards=counts["total_in_vault_cards"],
            active_bags_count=counts["active_bags_count"],
            affected_customers_count=counts["affected_customers_count"],
            older_than_days_threshold=older_than_days,
            aging_cards=tuple(
                _to_card_with_details(row, _owner_from_row(row)) for row in rows
            ),
        )

    def search_cards(
        self,
        conn: psycopg.Connection,
        *,
        customer: str | None = None,
        inventar_id: int | None = None,
        bag_status: BagStatus | None = None,
        card_status: CardStatus | None = None,
        donated: bool | None = None,
    ) -> list[CardWithDetails]:
        """Cards across bags matching every given filter (FR-011, FR-012).

        * ``customer``: case-insensitive substring of the owner's name or Twitch
          name; LIKE wildcards are matched literally; blank means no filter.
        * ``donated``: owned by ``SYSTEM_DONATION`` (``True``) or not (``False``).

        Unknown customers or bags simply match nothing. Ordered by bag, then
        card creation time, then card id, so the order is stable.
        """
        clauses: list[str] = []
        params: list[object] = []

        clean_customer = sanitize_text(customer) if customer is not None else ""
        if clean_customer:
            pattern = f"%{_escape_like(clean_customer)}%"
            clauses.append("(u.name ILIKE %s ESCAPE '\\' OR u.twitch_name ILIKE %s ESCAPE '\\')")
            params.extend([pattern, pattern])
        if inventar_id is not None:
            clauses.append("c.inventar_id = %s")
            params.append(inventar_id)
        if bag_status is not None:
            clauses.append("b.status = %s")
            params.append(bag_status.value)
        if card_status is not None:
            clauses.append("c.status = %s")
            params.append(card_status.value)
        if donated is not None:
            clauses.append("u.role = %s" if donated else "u.role <> %s")
            params.append(UserRole.SYSTEM_DONATION.value)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"{_CARD_SEARCH_SELECT} {where_sql} "
            "ORDER BY c.inventar_id ASC, c.created_at ASC, c.unik_kort_id ASC",
            params,
        ).fetchall()
        return [_to_card_with_details(row, _owner_from_row(row)) for row in rows]
