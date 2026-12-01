"""Order (and, later, inventory-bag) SQL: raw parameterised queries.

Every method takes the caller's connection as its first argument, so one
service call can span several repositories inside a single transaction
(``vault.persistence.db.transaction``). The repository itself is stateless.
"""

from __future__ import annotations

from datetime import datetime

import psycopg
from psycopg import errors as pg_errors

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import BagStatus, BagWithOrder, InventoryBag, Order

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

_BAG_SELECT = """
    SELECT b.inventar_id, b.original_order_id, b.status, b.created_at,
           o.shopify_order_number, o.set_code AS order_set_code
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
        ),
        shopify_order_number=row["shopify_order_number"],
        order_set_code=row["order_set_code"],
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

    def bag_ids_for(self, conn: psycopg.Connection, order_id: int) -> list[int]:
        """InventarIDs of the bags created on this order, ascending."""
        rows = conn.execute(
            "SELECT inventar_id FROM inventory_bags WHERE original_order_id = %s "
            "ORDER BY inventar_id",
            (order_id,),
        ).fetchall()
        return [r["inventar_id"] for r in rows]


    # -- inventory bags ---------------------------------------------------------

    def create_bag(self, conn: psycopg.Connection, order_id: int) -> BagWithOrder | None:
        """Create an ``ACTIVE`` bag on ``order_id``; ``None`` if the order does not exist.

        Existence is checked inside the same INSERT ... SELECT, so a missing
        order produces no row and never calls the identity sequence: rejected
        requests leave no gap in the InventarIDs.
        """
        row = conn.execute(
            """
            WITH new_bag AS (
                INSERT INTO inventory_bags (original_order_id)
                SELECT order_id FROM orders WHERE order_id = %s
                RETURNING inventar_id, original_order_id, status, created_at
            )
            SELECT n.inventar_id, n.original_order_id, n.status, n.created_at,
                   o.shopify_order_number, o.set_code AS order_set_code
            FROM new_bag n
            JOIN orders o ON o.order_id = n.original_order_id
            """,
            (order_id,),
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
        self, conn: psycopg.Connection, inventar_id: int
    ) -> BagWithOrder | None:
        row = conn.execute(
            f"{_BAG_SELECT} WHERE b.inventar_id = %s", (inventar_id,)
        ).fetchone()
        return _to_bag(row) if row else None
