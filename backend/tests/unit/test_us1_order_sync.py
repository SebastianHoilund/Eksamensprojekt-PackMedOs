"""US1 unit tests: set-code inference and OrderSyncService (FR-001, FR-002, FR-006).

Written test-first from spec.md / research.md R5 / external-integrations.md §1.
Expected red state until T025 (``infer_order_set_code``) and T028
(``OrderSyncService``): the imports below fail.

Interfaces assumed here (implement them as written):

``vault.domain.rules.infer_order_set_code(line_items) -> str | None``
    ``line_items`` is a sequence of ``IncomingLineItem``. Titles are matched
    case-, accent- and whitespace-insensitively by keyword:
    "Pokémon 151" -> ``sv3pt5``, "Stellar Crown" -> ``sv7``. The result is a
    set code only when EVERY line item matches the SAME set; an empty order,
    an unknown line, or lines from different sets give ``None`` (the streamer
    then picks the set lock manually).

``vault.application.order_sync_service.OrderSyncService(source, orders, users, transaction)``
    * ``source``      — an ``OrderSourcePort``.
    * ``orders``      — ``upsert_order(conn, *, shopify_order_id, shopify_order_number,
      user_id, pack_count, line_summary, set_code, created_at) -> (Order, created: bool)``
      (an existing ``shopify_order_id`` is returned untouched with ``created=False``),
      ``list_orders(conn) -> list[Order]``, ``get_order(conn, order_id) -> Order | None``,
      ``bag_ids_for(conn, order_id) -> list[int]``.
    * ``users``       — ``upsert_customer(*, full_name, email, twitch_name=None, conn=None) -> User``
      and ``get_by_id(user_id, *, conn=None) -> User | None``.
    * ``transaction`` — zero-argument callable returning a context manager that yields
      the connection handed to the repositories; one ACID transaction per call.
    Methods: ``sync_orders() -> SyncResult(synced_orders, skipped_existing, orders)``,
    ``ingest_webhook_order(IncomingOrder) -> OrderDetails``, ``list_orders()``,
    ``get_order(order_id)`` (``NotFoundError`` if missing). ``OrderDetails`` has
    ``order``, ``customer`` and ``bag_ids``.
    ``pack_count`` = sum of quantities; ``line_summary`` = ``"3x Title"`` joined by ``", "``.
"""

from __future__ import annotations

import copy
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from vault.domain.errors import NotFoundError, UpstreamUnavailableError, ValidationError
from vault.domain.models import IncomingLineItem, IncomingOrder, Order, User, UserRole
from vault.domain.rules import infer_order_set_code
from vault.application.order_sync_service import OrderSyncService

NOW = datetime(2026, 11, 30, 19, 0, tzinfo=timezone.utc)


def line(title: str, quantity: int = 1) -> IncomingLineItem:
    return IncomingLineItem(title=title, quantity=quantity)


def incoming(
    shopify_id: int = 5001,
    number: int = 1001,
    *,
    first: str = "Mads",
    last: str = "Kristensen",
    email: str = "mads@example.invalid",
    twitch: str | None = "MadsTCG",
    lines: tuple[IncomingLineItem, ...] = (line("Pokémon 151 Booster Pack", 3),),
) -> IncomingOrder:
    return IncomingOrder(
        shopify_order_id=shopify_id,
        shopify_order_number=number,
        created_at=NOW,
        first_name=first,
        last_name=last,
        email=email,
        line_items=lines,
        twitch_name=twitch,
    )


# ---------------------------------------------------------------------------
# infer_order_set_code
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        ((line("Pokémon 151 Booster Pack", 3),), "sv3pt5"),
        ((line("Stellar Crown Booster Pack", 2),), "sv7"),
        ((line("Stellar Crown"),), "sv7"),
        # case, accents and whitespace do not matter
        ((line("POKEMON 151 BOOSTER PACK"),), "sv3pt5"),
        ((line("  pokémon   151  booster pack "),), "sv3pt5"),
        # several lines, all the same set
        ((line("Pokémon 151 Booster Pack", 2), line("Pokémon 151 Booster Pack", 1)), "sv3pt5"),
    ],
)
def test_single_set_orders_resolve_to_that_set(items, expected):
    assert infer_order_set_code(items) == expected


@pytest.mark.parametrize(
    "items",
    [
        (line("Pokémon 151 Booster Pack"), line("Stellar Crown Booster Pack")),  # mixed sets
        (line("Mystery Booster Pack"),),                                           # unknown title
        (line("Pokémon 151 Booster Pack"), line("Card Sleeves")),                  # known + unknown
        (),                                                                         # nothing ordered
    ],
)
def test_ambiguous_or_unknown_orders_give_none(items):
    assert infer_order_set_code(items) is None


def test_inference_is_deterministic_and_order_independent():
    items = (line("Stellar Crown Booster Pack"), line("Stellar Crown Booster Pack", 4))
    assert infer_order_set_code(items) == infer_order_set_code(tuple(reversed(items))) == "sv7"
    assert infer_order_set_code(items) == infer_order_set_code(items)


# ---------------------------------------------------------------------------
# Fakes: in-memory repositories with a transactional rollback
# ---------------------------------------------------------------------------


class FakeDb:
    """Shared state for the fake repositories; ``transaction`` rolls back on error."""

    def __init__(self) -> None:
        self.orders: dict[int, Order] = {}        # keyed by order_id
        self.users: dict[str, User] = {}          # keyed by email
        self.bags: dict[int, list[int]] = {}      # order_id -> bag ids
        self.upsert_user_calls: list[dict] = []
        self.transactions = 0
        self._next_order_id = 1
        self._next_user_id = 10

    @contextmanager
    def transaction(self):
        snapshot = copy.deepcopy((self.orders, self.users, self._next_order_id, self._next_user_id))
        self.transactions += 1
        try:
            yield self
        except BaseException:
            self.orders, self.users, self._next_order_id, self._next_user_id = snapshot
            raise


class FakeOrders:
    def __init__(self, db: FakeDb) -> None:
        self.db = db
        self.fail_on_shopify_id: int | None = None

    def upsert_order(self, conn, *, shopify_order_id, shopify_order_number, user_id,
                     pack_count, line_summary, set_code, created_at):
        assert conn is self.db, "repositories must receive the transaction connection"
        if self.fail_on_shopify_id == shopify_order_id:
            raise RuntimeError("database exploded")
        for existing in self.db.orders.values():
            if existing.shopify_order_id == shopify_order_id:
                return existing, False
        order = Order(
            order_id=self.db._next_order_id,
            shopify_order_id=shopify_order_id,
            shopify_order_number=shopify_order_number,
            user_id=user_id,
            pack_count=pack_count,
            line_summary=line_summary,
            set_code=set_code,
            created_at=created_at,
        )
        self.db._next_order_id += 1
        self.db.orders[order.order_id] = order
        return order, True

    def list_orders(self, conn):
        return sorted(self.db.orders.values(), key=lambda o: o.order_id)

    def get_order(self, conn, order_id):
        return self.db.orders.get(order_id)

    def bag_ids_for(self, conn, order_id):
        return list(self.db.bags.get(order_id, []))


class FakeUsers:
    def __init__(self, db: FakeDb) -> None:
        self.db = db

    def upsert_customer(self, *, full_name, email, twitch_name=None, conn=None):
        self.db.upsert_user_calls.append({"full_name": full_name, "email": email, "twitch_name": twitch_name})
        existing = self.db.users.get(email)
        if existing:
            return existing
        user = User(self.db._next_user_id, full_name, email, UserRole.CUSTOMER, twitch_name=twitch_name)
        self.db._next_user_id += 1
        self.db.users[email] = user
        return user

    def get_by_id(self, user_id, *, conn=None):
        return next((u for u in self.db.users.values() if u.user_id == user_id), None)


class FakeSource:
    def __init__(self, orders=()):
        self.orders = list(orders)
        self.fail = False
        self.calls = 0

    def fetch_orders(self):
        self.calls += 1
        if self.fail:
            raise UpstreamUnavailableError("shopify-mock down")
        return list(self.orders)


@pytest.fixture
def db() -> FakeDb:
    return FakeDb()


@pytest.fixture
def source() -> FakeSource:
    return FakeSource([incoming(5001, 1001), incoming(5002, 1002, first="Anna", last="Jensen",
                                                      email="anna@example.invalid", twitch=None,
                                                      lines=(line("Stellar Crown Booster Pack", 2),))])


@pytest.fixture
def orders_repo(db) -> FakeOrders:
    return FakeOrders(db)


@pytest.fixture
def service(db, source, orders_repo) -> OrderSyncService:
    return OrderSyncService(source, orders_repo, FakeUsers(db), db.transaction)


# ---------------------------------------------------------------------------
# OrderSyncService
# ---------------------------------------------------------------------------


def test_first_sync_imports_everything(service, db):
    result = service.sync_orders()
    assert (result.synced_orders, result.skipped_existing) == (2, 0)
    assert len(result.orders) == 2 and len(db.orders) == 2


def test_sync_is_idempotent(service, db):
    service.sync_orders()
    again = service.sync_orders()
    assert (again.synced_orders, again.skipped_existing) == (0, 2)
    assert len(db.orders) == 2
    assert len(db.users) == 2  # no duplicate customers either
    assert {d.order.order_id for d in again.orders} == set(db.orders)  # existing orders still returned


def test_new_order_in_second_sync_is_the_only_one_imported(service, db, source):
    service.sync_orders()
    source.orders.append(incoming(5003, 1003, email="bo@example.invalid", first="Bo", last="Hansen"))
    result = service.sync_orders()
    assert (result.synced_orders, result.skipped_existing) == (1, 2)
    assert len(db.orders) == 3


def test_full_surname_never_reaches_the_user_repository(service, db):
    service.sync_orders()
    sent = {c["full_name"] for c in db.upsert_user_calls}
    assert sent == {"Mads K.", "Anna J."}
    assert all("Kristensen" not in n and "Jensen" not in n for n in sent)
    assert {u.name for u in db.users.values()} == {"Mads K.", "Anna J."}


def test_compound_and_hyphenated_names_are_minimised(db):
    src = FakeSource([incoming(1, 1, first="Anne Marie", last="Nielsen-Lund", email="a@example.invalid")])
    OrderSyncService(src, FakeOrders(db), FakeUsers(db), db.transaction).sync_orders()
    assert db.upsert_user_calls[0]["full_name"] == "Anne Marie N."


def test_twitch_name_and_email_are_passed_through(service, db):
    service.sync_orders()
    first = db.upsert_user_calls[0]
    assert first["email"] == "mads@example.invalid" and first["twitch_name"] == "MadsTCG"
    assert db.upsert_user_calls[1]["twitch_name"] is None


def test_set_code_pack_count_and_summary_are_derived(service, db):
    service.sync_orders()
    by_number = {o.shopify_order_number: o for o in db.orders.values()}
    assert by_number[1001].set_code == "sv3pt5" and by_number[1001].pack_count == 3
    assert by_number[1001].line_summary == "3x Pokémon 151 Booster Pack"
    assert by_number[1002].set_code == "sv7" and by_number[1002].pack_count == 2


def test_multi_line_order_summary_and_pack_count(db):
    src = FakeSource([incoming(1, 1, lines=(line("Pokémon 151 Booster Pack", 2), line("Stellar Crown Booster Pack", 1)))])
    OrderSyncService(src, FakeOrders(db), FakeUsers(db), db.transaction).sync_orders()
    order = next(iter(db.orders.values()))
    assert order.pack_count == 3
    assert order.line_summary == "2x Pokémon 151 Booster Pack, 1x Stellar Crown Booster Pack"
    assert order.set_code is None  # mixed sets


def test_upstream_outage_raises_and_stores_nothing(service, db, source):
    source.fail = True
    with pytest.raises(UpstreamUnavailableError):
        service.sync_orders()
    assert db.orders == {} and db.users == {}


def test_sync_is_all_or_nothing(service, db, orders_repo):
    orders_repo.fail_on_shopify_id = 5002  # second order blows up after the first was written
    with pytest.raises(RuntimeError):
        service.sync_orders()
    assert db.orders == {} and db.users == {}, "partial import must be rolled back"
    assert db.transactions == 1, "the whole sync must run in ONE transaction"


def test_order_without_any_packs_is_rejected(db):
    src = FakeSource([incoming(1, 1, lines=())])
    svc = OrderSyncService(src, FakeOrders(db), FakeUsers(db), db.transaction)
    with pytest.raises(ValidationError):
        svc.sync_orders()
    assert db.orders == {}


def test_webhook_ingest_creates_then_returns_existing(service, db):
    first = service.ingest_webhook_order(incoming(7001, 2001))
    again = service.ingest_webhook_order(incoming(7001, 2001))
    assert first.order.order_id == again.order.order_id
    assert len(db.orders) == 1
    assert first.customer.name == "Mads K." and first.order.set_code == "sv3pt5"


def test_list_and_get_include_customer_and_bag_ids(service, db):
    service.sync_orders()
    db.bags[1] = [734, 735]
    listed = service.list_orders()
    assert [d.order.order_id for d in listed] == [1, 2]
    detail = service.get_order(1)
    assert detail.customer.name == "Mads K." and detail.bag_ids == [734, 735]
    assert service.get_order(2).bag_ids == []


def test_get_order_unknown_id_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.get_order(999)


def test_sync_with_empty_source_is_a_noop(db):
    svc = OrderSyncService(FakeSource([]), FakeOrders(db), FakeUsers(db), db.transaction)
    result = svc.sync_orders()
    assert (result.synced_orders, result.skipped_existing, result.orders) == (0, 0, [])
