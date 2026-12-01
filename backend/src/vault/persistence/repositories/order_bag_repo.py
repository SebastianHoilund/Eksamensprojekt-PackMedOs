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
from vault.domain.models import Order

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
