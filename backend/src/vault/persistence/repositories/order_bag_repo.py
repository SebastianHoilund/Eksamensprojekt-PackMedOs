"""Order (and, later, inventory-bag) SQL: raw parameterised queries.

Every method takes the caller's connection as its first argument, so one
service call can span several repositories inside a single transaction
(``vault.persistence.db.transaction``). The repository itself is stateless.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg import errors as pg_errors

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import (
    BagCardDetail,
    BagDetail,
    BagStatus,
    BagWithOrder,
    CardCatalogEntry,
    CardItem,
    CardStatus,
    InventoryBag,
    Order,
    OrderItem,
    OrderLine,
    User,
    UserRole,
)

_ORDER_COLUMNS = (
    "order_id, shopify_order_id, shopify_order_number, user_id, "
    "pack_count, line_summary, set_code, created_at"
)


def _to_order(row: dict) -> Order:
    return Order(
        order_id=row["order_id"],
        shopify_order_id=row["shopify_order_id"],
        shopify_order_number=row["shopify_order_number"],
        user_id=row["user_id"],
        pack_count=row["pack_count"],
        line_summary=row["line_summary"],
        set_code=row["set_code"],
        created_at=row["created_at"],
    )

_ORDER_ITEM_COLUMNS = "order_item_id, order_id, product_title, set_code, pack_count"


def _to_order_item(row: dict) -> OrderItem:
    return OrderItem(
        order_item_id=row["order_item_id"],
        order_id=row["order_id"],
        product_title=row["product_title"],
        set_code=row["set_code"],
        pack_count=row["pack_count"],
    )


_BAG_SELECT = """
    SELECT b.inventar_id, b.original_order_id, b.status, b.created_at,
           b.order_item_id, b.set_code,
           o.shopify_order_number, o.set_code AS order_set_code,
           o.user_id AS order_user_id
    FROM inventory_bags b
    JOIN orders o ON o.order_id = b.original_order_id
"""


def _to_bag(row: dict) -> BagWithOrder:
    return BagWithOrder(
        bag=InventoryBag(
            inventar_id=row["inventar_id"],
            original_order_id=row["original_order_id"],
            status=BagStatus(row["status"]),
            created_at=row["created_at"],
            order_item_id=row["order_item_id"],
            set_code=row["set_code"],
        ),
        shopify_order_number=row["shopify_order_number"],
        order_set_code=row["order_set_code"],
        order_user_id=row["order_user_id"],
    )


def _to_bag_card_detail(row: dict) -> BagCardDetail:
    raw_uuid = row["unik_kort_id"]
    card_uuid = raw_uuid if isinstance(raw_uuid, UUID) else UUID(str(raw_uuid))
    raw_price = row["cached_price"]
    cached_price = (
        None
        if raw_price is None
        else (raw_price if isinstance(raw_price, Decimal) else Decimal(str(raw_price)))
    )
    return BagCardDetail(
        item=CardItem(
            unik_kort_id=card_uuid,
            univ_kort_id=row["univ_kort_id"],
            inventar_id=row["inventar_id"],
            current_owner_id=row["current_owner_id"],
            is_hit=bool(row["is_hit"]),
            status=CardStatus(row["card_status"]),
            created_at=row["card_created_at"],
        ),
        owner=User(
            user_id=row["owner_user_id"],
            name=row["owner_name"],
            twitch_name=row["owner_twitch_name"],
            email=row["owner_email"],
            store_credit=row["owner_store_credit"],
            role=UserRole(row["owner_role"]),
            created_at=row["owner_created_at"],
        ),
        card=CardCatalogEntry(
            univ_kort_id=row["univ_kort_id"],
            cardmarket_product_id=row["cardmarket_product_id"],
            name=row["card_name"],
            set_code=row["card_set_code"],
            card_number=row["card_number"],
            variant=row["variant"],
            image_url=row["image_url"],
            cached_price=cached_price,
            price_updated_at=row["price_updated_at"],
        ),
    )


class OrderRepository:
    def upsert_order(
        self,
        conn: psycopg.Connection,
        *,
        shopify_order_id: int,
        shopify_order_number: int,
        user_id: int,
        pack_count: int,
        line_summary: str,
        set_code: str | None,
        created_at: datetime,
    ) -> tuple[Order, bool]:
        """Insert the order unless ``shopify_order_id`` is already stored.

        Returns ``(order, created)``. An existing order is returned untouched
        with ``created=False`` (idempotent re-sync). Raises ``ConflictError``
        if the Shopify order *number* is already used by a different order and
        ``ValidationError`` if ``pack_count`` is not positive.
        """
        try:
            row = conn.execute(
                f"""
                INSERT INTO orders (shopify_order_id, shopify_order_number, user_id,
                                    pack_count, line_summary, set_code, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (shopify_order_id) DO NOTHING
                RETURNING {_ORDER_COLUMNS}
                """,
                (shopify_order_id, shopify_order_number, user_id,
                 pack_count, line_summary, set_code, created_at),
            ).fetchone()
        except pg_errors.UniqueViolation as exc:
            raise ConflictError(
                f"Shopify order number {shopify_order_number} belongs to a different order"
            ) from exc
        except pg_errors.CheckViolation as exc:
            raise ValidationError("pack_count must be greater than 0") from exc

        if row is not None:
            return _to_order(row), True

        existing = conn.execute(
            f"SELECT {_ORDER_COLUMNS} FROM orders WHERE shopify_order_id = %s",
            (shopify_order_id,),
        ).fetchone()
        return _to_order(existing), False

    def list_orders(self, conn: psycopg.Connection) -> list[Order]:
        rows = conn.execute(
            f"SELECT {_ORDER_COLUMNS} FROM orders ORDER BY order_id"
        ).fetchall()
        return [_to_order(r) for r in rows]

    def get_order(self, conn: psycopg.Connection, order_id: int) -> Order | None:
        row = conn.execute(
            f"SELECT {_ORDER_COLUMNS} FROM orders WHERE order_id = %s", (order_id,)
        ).fetchone()
        return _to_order(row) if row else None

    # -- order items (Phase 13) ---------------------------------------------------

    def insert_order_items(
        self, conn: psycopg.Connection, order_id: int, lines: Sequence[OrderLine]
    ) -> list[OrderItem]:
        """Store one ``order_items`` row per line, in the given order."""
        return [
            _to_order_item(
                conn.execute(
                    f"""
                    INSERT INTO order_items (order_id, product_title, set_code, pack_count)
                    VALUES (%s, %s, %s, %s)
                    RETURNING {_ORDER_ITEM_COLUMNS}
                    """,
                    (order_id, line.product_title, line.set_code, line.pack_count),
                ).fetchone()
            )
            for line in lines
        ]

    def items_for(self, conn: psycopg.Connection, order_id: int) -> list[OrderItem]:
        """The order's pack lines in import order (empty for orders imported before Phase 13)."""
        rows = conn.execute(
            f"SELECT {_ORDER_ITEM_COLUMNS} FROM order_items WHERE order_id = %s "
            "ORDER BY order_item_id",
            (order_id,),
        ).fetchall()
        return [_to_order_item(r) for r in rows]

    def get_order_item(self, conn: psycopg.Connection, order_item_id: int) -> OrderItem | None:
        row = conn.execute(
            f"SELECT {_ORDER_ITEM_COLUMNS} FROM order_items WHERE order_item_id = %s",
            (order_item_id,),
        ).fetchone()
        return _to_order_item(row) if row else None

    def bag_ids_for(self, conn: psycopg.Connection, order_id: int) -> list[int]:
        """InventarIDs of the bags created on this order, ascending."""
        rows = conn.execute(
            "SELECT inventar_id FROM inventory_bags WHERE original_order_id = %s "
            "ORDER BY inventar_id",
            (order_id,),
        ).fetchall()
        return [r["inventar_id"] for r in rows]


    # -- inventory bags ---------------------------------------------------------

    def create_bag(
        self,
        conn: psycopg.Connection,
        order_id: int,
        *,
        order_item_id: int | None = None,
        set_code: str | None = None,
    ) -> BagWithOrder | None:
        """Create an ``ACTIVE`` bag on ``order_id``; ``None`` if the order does not exist.

        Existence is checked inside the same INSERT ... SELECT, so a missing
        order produces no row and never calls the identity sequence: rejected
        requests leave no gap in the InventarIDs. ``order_item_id`` must already
        have been checked to belong to the order by the caller.
        """
        row = conn.execute(
            """
            WITH new_bag AS (
                INSERT INTO inventory_bags (original_order_id, order_item_id, set_code)
                SELECT order_id, %s, %s FROM orders WHERE order_id = %s
                RETURNING inventar_id, original_order_id, status, created_at,
                          order_item_id, set_code
            )
            SELECT n.inventar_id, n.original_order_id, n.status, n.created_at,
                   n.order_item_id, n.set_code,
                   o.shopify_order_number, o.set_code AS order_set_code,
                   o.user_id AS order_user_id
            FROM new_bag n
            JOIN orders o ON o.order_id = n.original_order_id
            """,
            (order_item_id, set_code, order_id),
        ).fetchone()
        return _to_bag(row) if row else None

    def list_bags(
        self, conn: psycopg.Connection, status: BagStatus | None = None
    ) -> list[BagWithOrder]:
        """All bags (optionally one status), ordered by InventarID."""
        if status is None:
            rows = conn.execute(f"{_BAG_SELECT} ORDER BY b.inventar_id").fetchall()
        else:
            rows = conn.execute(
                f"{_BAG_SELECT} WHERE b.status = %s ORDER BY b.inventar_id", (status.value,)
            ).fetchall()
        return [_to_bag(r) for r in rows]

    def get_bag_summary(
        self, conn: psycopg.Connection, inventar_id: int, *, for_update: bool = False
    ) -> BagWithOrder | None:
        lock = " FOR UPDATE OF b" if for_update else ""
        row = conn.execute(
            f"{_BAG_SELECT} WHERE b.inventar_id = %s{lock}", (inventar_id,)
        ).fetchone()
        return _to_bag(row) if row else None

    def get_bag_detail(
        self,
        conn: psycopg.Connection,
        inventar_id: int,
        *,
        card_status: CardStatus | None = None,
        donated: bool | None = None,
    ) -> BagDetail | None:
        """The bag, its original order and owner, and every card in it with its current owner.

        Returns ``None`` for an unknown bag. ``original_owner`` is the customer
        of the original order (``orders.user_id``), whoever owns the cards now. ``card_status`` and ``donated`` narrow
        only the card list (FR-012); ``donated`` means the card is owned by
        ``SYSTEM_DONATION`` (``True``) or by anyone else (``False``).
        """
        summary = self.get_bag_summary(conn, inventar_id)
        if summary is None:
            return None
        filters = ""
        params: list[object] = [inventar_id]
        if card_status is not None:
            filters += " AND ci.status = %s"
            params.append(card_status.value)
        if donated is not None:
            filters += " AND u.role = %s" if donated else " AND u.role <> %s"
            params.append(UserRole.SYSTEM_DONATION.value)
        card_rows = conn.execute(
            f"""
            SELECT
                ci.unik_kort_id, ci.univ_kort_id, ci.inventar_id, ci.current_owner_id,
                ci.status AS card_status, ci.is_hit, ci.created_at AS card_created_at,
                u.user_id AS owner_user_id, u.name AS owner_name,
                u.twitch_name AS owner_twitch_name, u.email AS owner_email,
                u.store_credit AS owner_store_credit, u.role AS owner_role,
                u.created_at AS owner_created_at,
                cc.cardmarket_product_id, cc.name AS card_name,
                cc.set_code AS card_set_code, cc.card_number, cc.variant,
                cc.image_url, cc.cached_price, cc.price_updated_at
            FROM card_items ci
            JOIN users u ON u.user_id = ci.current_owner_id
            JOIN card_catalog cc ON cc.univ_kort_id = ci.univ_kort_id
            WHERE ci.inventar_id = %s{filters}
            ORDER BY ci.created_at ASC, ci.unik_kort_id ASC
            """,
            params,
        ).fetchall()
        owner_row = conn.execute(
            "SELECT user_id, name, twitch_name, email, store_credit, role, created_at "
            "FROM users WHERE user_id = %s",
            (summary.order_user_id,),
        ).fetchone()
        original_owner = (
            User(
                user_id=owner_row["user_id"],
                name=owner_row["name"],
                twitch_name=owner_row["twitch_name"],
                email=owner_row["email"],
                store_credit=owner_row["store_credit"],
                role=UserRole(owner_row["role"]),
                created_at=owner_row["created_at"],
            )
            if owner_row
            else None
        )
        return BagDetail(
            bag=summary.bag,
            shopify_order_number=summary.shopify_order_number,
            order_set_code=summary.order_set_code,
            cards=tuple(_to_bag_card_detail(r) for r in card_rows),
            original_owner=original_owner,
        )
