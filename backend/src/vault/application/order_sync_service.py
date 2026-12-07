"""Order import use cases (FR-001, FR-002, FR-006, NFR-08).

The order source is called *before* any transaction is opened, so an outage
(``UpstreamUnavailableError``) leaves the database untouched. All writes of one
sync run in a single ACID transaction: either every order is imported or none.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from vault.domain.errors import NotFoundError, ValidationError
from vault.domain.models import CardSet, IncomingOrder, Order, OrderItem, OrderLine, User
from vault.domain.ports import OrderSourcePort
from vault.domain.rules import (
    anonymize_customer_name,
    infer_order_set_code,
    parse_order_line_items,
)


class OrderStore(Protocol):
    def upsert_order(self, conn: Any, *, shopify_order_id: int, shopify_order_number: int,
                     user_id: int, pack_count: int, line_summary: str,
                     set_code: str | None, created_at: datetime) -> tuple[Order, bool]: ...
    def list_orders(self, conn: Any) -> list[Order]: ...
    def get_order(self, conn: Any, order_id: int) -> Order | None: ...
    def bag_ids_for(self, conn: Any, order_id: int) -> list[int]: ...


class OrderItemStore(Protocol):
    """Pack lines of an order (``order_items``, Phase 13)."""

    def insert_order_items(self, conn: Any, order_id: int,
                           lines: Sequence[OrderLine]) -> list[OrderItem]: ...
    def items_for(self, conn: Any, order_id: int) -> list[OrderItem]: ...


class CardSetStore(Protocol):
    """Persisted Pokémon TCG expansions (``card_sets``, Phase 13 / T088)."""

    def list_card_sets(self, conn: Any) -> Sequence[CardSet]: ...


class CustomerStore(Protocol):
    def upsert_customer(self, *, full_name: str, email: str,
                        twitch_name: str | None = None, conn: Any = None) -> User: ...
    def get_by_id(self, user_id: int, *, conn: Any = None) -> User | None: ...


TransactionFactory = Callable[[], AbstractContextManager[Any]]


@dataclass(frozen=True)
class OrderDetails:
    order: Order
    customer: User
    bag_ids: list[int] = field(default_factory=list)
    items: list[OrderItem] = field(default_factory=list)


@dataclass(frozen=True)
class SyncResult:
    synced_orders: int
    skipped_existing: int
    orders: list[OrderDetails]


def summarise_line_items(order: IncomingOrder) -> tuple[int, str]:
    """``(pack_count, "3x Title, 1x Other")``; raises if nothing was ordered."""
    pack_count = sum(item.quantity for item in order.line_items)
    if not order.line_items or pack_count <= 0:
        raise ValidationError(f"Order {order.shopify_order_number} contains no packs")
    summary = ", ".join(f"{item.quantity}x {item.title.strip()}" for item in order.line_items)
    return pack_count, summary


class OrderSyncService:
    def __init__(self, source: OrderSourcePort, orders: OrderStore,
                 users: CustomerStore, transaction: TransactionFactory,
                 *, items: OrderItemStore | None = None,
                 sets: CardSetStore | None = None) -> None:
        self._source = source
        self._orders = orders
        self._users = users
        self._transaction = transaction
        self._items = items  # None: order lines are not stored (items stay empty)
        self._sets = sets    # None: pure unit-test fallback when no set store is wired

    # -- commands --------------------------------------------------------------

    def sync_orders(self) -> SyncResult:
        incoming = self._source.fetch_orders()  # outside the transaction on purpose
        created_count = 0
        details: list[OrderDetails] = []
        with self._transaction() as conn:
            known_sets = tuple(self._sets.list_card_sets(conn)) if self._sets is not None else None
            for raw in incoming:
                item, created = self._import(conn, raw, known_sets=known_sets)
                created_count += created
                details.append(item)
        return SyncResult(created_count, len(details) - created_count, details)

    def ingest_webhook_order(self, order: IncomingOrder) -> OrderDetails:
        with self._transaction() as conn:
            known_sets = tuple(self._sets.list_card_sets(conn)) if self._sets is not None else None
            details, _ = self._import(conn, order, known_sets=known_sets)
        return details

    # -- queries ---------------------------------------------------------------

    def list_orders(self) -> list[OrderDetails]:
        with self._transaction() as conn:
            return [self._details(conn, o) for o in self._orders.list_orders(conn)]

    def get_order(self, order_id: int) -> OrderDetails:
        with self._transaction() as conn:
            order = self._orders.get_order(conn, order_id)
            if order is None:
                raise NotFoundError(f"Order {order_id} not found")
            return self._details(conn, order)

    # -- internals -------------------------------------------------------------

    def _import(
        self,
        conn: Any,
        raw: IncomingOrder,
        *,
        known_sets: Sequence[CardSet] | None = None,
    ) -> tuple[OrderDetails, bool]:
        pack_count, summary = summarise_line_items(raw)
        lines = parse_order_line_items(raw.line_items, known_sets=known_sets)
        # GDPR: only "First L." ever leaves this method.
        full_name = anonymize_customer_name(f"{raw.first_name} {raw.last_name}")
        customer = self._users.upsert_customer(
            full_name=full_name, email=raw.email, twitch_name=raw.twitch_name, conn=conn,
        )
        order, created = self._orders.upsert_order(
            conn,
            shopify_order_id=raw.shopify_order_id,
            shopify_order_number=raw.shopify_order_number,
            user_id=customer.user_id,
            pack_count=pack_count,
            line_summary=summary,
            set_code=infer_order_set_code(raw.line_items, known_sets=known_sets),
            created_at=raw.created_at,
        )
        if self._items is None:
            items: list[OrderItem] = []
        elif created:  # a re-sync never adds the lines a second time
            items = self._items.insert_order_items(conn, order.order_id, lines)
        else:
            items = self._items.items_for(conn, order.order_id)
        if not created and order.user_id != customer.user_id:
            customer = self._customer(conn, order.user_id)
        return OrderDetails(order, customer, self._orders.bag_ids_for(conn, order.order_id),
                            items), created

    def _details(self, conn: Any, order: Order) -> OrderDetails:
        return OrderDetails(order, self._customer(conn, order.user_id),
                            self._orders.bag_ids_for(conn, order.order_id),
                            self._items.items_for(conn, order.order_id) if self._items else [])

    def _customer(self, conn: Any, user_id: int) -> User:
        user = self._users.get_by_id(user_id, conn=conn)
        if user is None:  # FK makes this impossible unless data is corrupt
            raise NotFoundError(f"Customer {user_id} not found")
        return user
