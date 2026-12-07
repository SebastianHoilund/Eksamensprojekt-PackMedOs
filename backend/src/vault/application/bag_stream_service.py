"""Inventory-bag and live-stream use cases (US2 & US3).

* US2: create bags on orders, list bags, and build Zebra 50.8 x 38.1 mm SVG QR labels.
* US3: server-persisted active stream bag mutex + auto set-lock from order,
  set-lock override, 30-min cached pricing with graceful fallback, atomic
  ``IN_VAULT`` + ``INIT`` card registration, catalog search, and FR-010 card
  correction without deletion or extra ``OwnershipLog`` entries.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

import segno

from vault.domain.errors import (
    ConflictError,
    NotFoundError,
    UpstreamUnavailableError,
    ValidationError,
)
from vault.domain.models import (
    ALL_SETS,
    BagDetail,
    BagStatus,
    BagWithOrder,
    CardCatalogEntry,
    CardItem,
    CardSet,
    ImportedSetResult,
    ManualCardInput,
    Order,
    OrderItem,
    RegisteredCard,
    StreamStateInfo,
    SystemSettings,
)
from vault.domain.ports import CardPricingPort, CatalogSourcePort
from vault.domain.rules import (
    MAX_SET_CODE_LENGTH,
    classify_is_hit,
    enforce_set_lock as enforce_set_lock_rule,
    is_price_cache_fresh,
    resolve_active_set_code,
    sanitize_text,
)

LABEL_WIDTH_MM = 50.8
LABEL_HEIGHT_MM = 38.1
QR_ERROR_LEVEL = "m"  # ~15 % recovery: robust on thermal prints at this small size
QR_QUIET_ZONE_MODULES = 2


class BagStore(Protocol):
    def create_bag(
        self,
        conn: Any,
        order_id: int,
        *,
        order_item_id: int | None = None,
        set_code: str | None = None,
    ) -> BagWithOrder | None: ...
    def get_order_item(self, conn: Any, order_item_id: int) -> OrderItem | None: ...
    def list_bags(self, conn: Any, status: BagStatus | None = None) -> list[BagWithOrder]: ...
    def get_bag_summary(
        self, conn: Any, inventar_id: int, *, for_update: bool = False
    ) -> BagWithOrder | None: ...
    def get_bag_detail(self, conn: Any, inventar_id: int) -> BagDetail | None: ...
    def get_order(self, conn: Any, order_id: int) -> Order | None: ...


class ConfigStore(Protocol):
    def get_settings(self, conn: Any, *, for_update: bool = False) -> SystemSettings: ...
    def set_active_stream(
        self, conn: Any, *, active_bag_id: int | None, active_set_code: str
    ) -> SystemSettings: ...
    def set_active_set_code(self, conn: Any, active_set_code: str) -> SystemSettings: ...


class CatalogCardStore(Protocol):
    def list_card_sets(self, conn: Any, *, active_only: bool = False) -> list[CardSet]: ...
    def set_card_set_active(
        self, conn: Any, set_code: str, *, is_active: bool
    ) -> CardSet: ...
    def upsert_card_set_with_cards(
        self,
        conn: Any,
        card_set: CardSet,
        cards: list[CardCatalogEntry],
    ) -> ImportedSetResult: ...
    def get_catalog_entry(
        self, conn: Any, univ_kort_id: str, *, for_update: bool = False
    ) -> CardCatalogEntry | None: ...
    def search_catalog(
        self,
        conn: Any,
        *,
        set_code: str | None = None,
        card_number: str | None = None,
        q: str | None = None,
    ) -> list[CardCatalogEntry]: ...
    def upsert_manual_catalog_entry(
        self, conn: Any, *, univ_kort_id: str, manual: ManualCardInput
    ) -> CardCatalogEntry: ...
    def update_cached_price(
        self,
        conn: Any,
        univ_kort_id: str,
        price_dkk: Decimal,
        *,
        updated_at: datetime | None = None,
    ) -> CardCatalogEntry: ...
    def register_card_item(
        self,
        conn: Any,
        *,
        univ_kort_id: str,
        inventar_id: int,
        owner_user_id: int,
        is_hit: bool,
        actor_user_id: int,
        reference_id: str | None = None,
    ) -> CardItem: ...
    def correct_card(
        self,
        conn: Any,
        unik_kort_id: UUID,
        *,
        univ_kort_id: str | None = None,
        inventar_id: int | None = None,
        is_hit: bool | None = None,
        bulk_threshold_dkk: Decimal = Decimal("10.00"),
    ) -> RegisteredCard: ...
    def delete_active_stream_card(
        self,
        conn: Any,
        unik_kort_id: UUID,
        *,
        active_bag_id: int | None,
    ) -> None: ...


TransactionFactory = Callable[[], AbstractContextManager[Any]]


@dataclass(frozen=True)
class BagLabel:
    inventar_id: int
    original_order_id: int
    shopify_order_number: int
    width_mm: float
    height_mm: float
    qr_svg: str


def build_qr_svg(inventar_id: int) -> str:
    """Standalone SVG QR code whose payload is the decimal InventarID.

    Includes ``xmlns="http://www.w3.org/2000/svg"``, intrinsic dimensions, and
    ``viewBox`` so it renders reliably inside ``<img src="data:image/svg+xml,...">``
    both on screen and in ``@media print`` Zebra 50.8 x 38.1 mm labels.
    """
    buf = io.BytesIO()
    qr = segno.make_qr(str(inventar_id), error=QR_ERROR_LEVEL)
    qr.save(
        buf,
        kind="svg",
        xmldecl=False,
        svgns=True,
        omitsize=True,
        border=QR_QUIET_ZONE_MODULES,
        dark="#000",
        light="#fff",
    )
    svg = buf.getvalue().decode("utf-8").strip()
    return svg.replace("viewBox=", 'width="256" height="256" viewBox=', 1)


def _clean_bag_set_code(set_code: str | None) -> str | None:
    """``None`` stays unset; ``"all"`` becomes ``ALL``; blank or too long is rejected."""
    if set_code is None:
        return None
    cleaned = sanitize_text(set_code)
    if not cleaned:
        raise ValidationError("set_code must not be blank")
    if len(cleaned) > MAX_SET_CODE_LENGTH:
        raise ValidationError(f"set_code must be at most {MAX_SET_CODE_LENGTH} characters")
    return ALL_SETS if cleaned.casefold() == ALL_SETS.casefold() else cleaned


def _validate_manual_input(manual: ManualCardInput) -> ManualCardInput:
    name = sanitize_text(manual.name)
    set_code = sanitize_text(manual.set_code)
    card_number = sanitize_text(manual.card_number)
    variant = sanitize_text(manual.variant or "NORMAL") or "NORMAL"
    image_url = sanitize_text(manual.image_url) if manual.image_url else None
    image_url = image_url or None
    if not name or not set_code or not card_number:
        raise ValidationError("Manual card name, set_code, and card_number must not be blank")
    return ManualCardInput(
        name=name,
        set_code=set_code,
        card_number=card_number,
        variant=variant,
        image_url=image_url,
    )


class BagStreamService:
    def __init__(
        self,
        bags: BagStore,
        transaction: TransactionFactory,
        *,
        config_repo: ConfigStore | None = None,
        catalog_repo: CatalogCardStore | None = None,
        pricing: CardPricingPort | None = None,
        catalog_source: CatalogSourcePort | None = None,
    ) -> None:
        self._bags = bags
        self._transaction = transaction
        self._config = config_repo
        self._catalog = catalog_repo
        self._pricing = pricing
        self._catalog_source = catalog_source

    def _require_config(self) -> ConfigStore:
        if self._config is None:
            raise RuntimeError("SystemConfigRepository is not wired on BagStreamService")
        return self._config

    def _require_catalog(self) -> CatalogCardStore:
        if self._catalog is None:
            raise RuntimeError("CatalogCardRepository is not wired on BagStreamService")
        return self._catalog

    def _require_catalog_source(self) -> CatalogSourcePort:
        if self._catalog_source is None:
            raise RuntimeError("CatalogSourcePort is not wired on BagStreamService")
        return self._catalog_source

    # -- US2: bags & Zebra QR labels -------------------------------------------

    def create_bag(
        self,
        order_id: int,
        *,
        order_item_id: int | None = None,
        set_code: str | None = None,
    ) -> BagWithOrder:
        """Open a bag on an order, optionally from one order line (Phase 13).

        The bag's set is the explicit ``set_code``, else the order line's, else
        unset (custom/mystery bag). Bags beyond the ordered ``pack_count`` are
        allowed: the UI only warns (D1). Raises ``NotFoundError`` for an unknown
        order and ``ValidationError`` for an order line of another order.
        """
        explicit_set = _clean_bag_set_code(set_code)
        with self._transaction() as conn:
            item: OrderItem | None = None
            if order_item_id is not None:
                if self._bags.get_order(conn, order_id) is None:
                    raise NotFoundError(f"Order {order_id} not found")
                item = self._bags.get_order_item(conn, order_item_id)
                if item is None or item.order_id != order_id:
                    raise ValidationError(
                        f"Order item {order_item_id} does not belong to order {order_id}"
                    )
            bag_set = explicit_set if explicit_set is not None else (
                item.set_code if item is not None else None
            )
            created = self._bags.create_bag(
                conn, order_id, order_item_id=order_item_id, set_code=bag_set
            )
        if created is None:
            raise NotFoundError(f"Order {order_id} not found")
        return created

    def list_bags(self, status: BagStatus | None = None) -> list[BagWithOrder]:
        with self._transaction() as conn:
            return self._bags.list_bags(conn, status)

    def get_label(self, inventar_id: int) -> BagLabel:
        with self._transaction() as conn:
            summary = self._bags.get_bag_summary(conn, inventar_id)
        if summary is None:
            raise NotFoundError(f"Bag {inventar_id} not found")
        return BagLabel(
            inventar_id=summary.bag.inventar_id,
            original_order_id=summary.bag.original_order_id,
            shopify_order_number=summary.shopify_order_number,
            width_mm=LABEL_WIDTH_MM,
            height_mm=LABEL_HEIGHT_MM,
            qr_svg=build_qr_svg(summary.bag.inventar_id),
        )

    # -- US3: live stream state & set lock -------------------------------------

    def get_stream_state(self) -> StreamStateInfo:
        config_repo = self._require_config()
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn)
            active_bag = (
                self._bags.get_bag_detail(conn, settings.active_bag_id)
                if settings.active_bag_id is not None
                else None
            )
        return StreamStateInfo(
            active_bag_id=settings.active_bag_id,
            active_set_code=settings.active_set_code,
            active_bag=active_bag,
        )

    def activate_stream_bag(
        self, inventar_id: int, *, set_code: str | None = None
    ) -> StreamStateInfo:
        config_repo = self._require_config()
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn, for_update=True)
            summary = self._bags.get_bag_summary(conn, inventar_id, for_update=True)
            if summary is None:
                raise NotFoundError(f"Bag {inventar_id} not found")
            if settings.active_bag_id is not None:
                raise ConflictError(
                    f"Bag {settings.active_bag_id} is already active; close it before activating another bag"
                )
            if summary.bag.status is not BagStatus.ACTIVE:
                raise ConflictError(
                    f"Bag {inventar_id} has status {summary.bag.status.value} and cannot be activated"
                )
            resolved_set = resolve_active_set_code(
                summary.order_set_code, set_code, bag_set_code=summary.bag.set_code
            )
            updated = config_repo.set_active_stream(
                conn,
                active_bag_id=inventar_id,
                active_set_code=resolved_set,
            )
            active_bag = self._bags.get_bag_detail(conn, inventar_id)
        return StreamStateInfo(
            active_bag_id=updated.active_bag_id,
            active_set_code=updated.active_set_code,
            active_bag=active_bag,
        )

    def close_stream_bag(self) -> int | None:
        config_repo = self._require_config()
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn, for_update=True)
            closed_id = settings.active_bag_id
            config_repo.set_active_stream(
                conn,
                active_bag_id=None,
                active_set_code=ALL_SETS,
            )
        return closed_id

    def set_active_set(self, set_code: str) -> StreamStateInfo:
        resolved_set = resolve_active_set_code(None, override_set_code=set_code)
        config_repo = self._require_config()
        with self._transaction() as conn:
            config_repo.get_settings(conn, for_update=True)
            updated = config_repo.set_active_set_code(conn, resolved_set)
            active_bag = (
                self._bags.get_bag_detail(conn, updated.active_bag_id)
                if updated.active_bag_id is not None
                else None
            )
        return StreamStateInfo(
            active_bag_id=updated.active_bag_id,
            active_set_code=updated.active_set_code,
            active_bag=active_bag,
        )

    # -- US3: card registration, catalog lookup & FR-010 correction ------------

    def register_in_active_stream_bag(
        self,
        *,
        univ_kort_id: str,
        actor_user_id: int,
        enforce_set_lock: bool = True,
        is_hit_override: bool | None = None,
        manual_card: ManualCardInput | None = None,
    ) -> RegisteredCard:
        return self._register_card(
            explicit_bag_id=None,
            univ_kort_id=univ_kort_id,
            actor_user_id=actor_user_id,
            enforce_set_lock=enforce_set_lock,
            is_hit_override=is_hit_override,
            manual_card=manual_card,
        )

    def register_in_bag(
        self,
        inventar_id: int,
        *,
        univ_kort_id: str,
        actor_user_id: int,
        enforce_set_lock: bool = True,
        is_hit_override: bool | None = None,
        manual_card: ManualCardInput | None = None,
    ) -> RegisteredCard:
        return self._register_card(
            explicit_bag_id=inventar_id,
            univ_kort_id=univ_kort_id,
            actor_user_id=actor_user_id,
            enforce_set_lock=enforce_set_lock,
            is_hit_override=is_hit_override,
            manual_card=manual_card,
        )

    def list_catalog_sets(self, *, active_only: bool = False) -> list[CardSet]:
        catalog_repo = self._require_catalog()
        with self._transaction() as conn:
            return catalog_repo.list_card_sets(conn, active_only=active_only)

    def set_catalog_set_active(self, set_code: str, *, is_active: bool) -> CardSet:
        catalog_repo = self._require_catalog()
        with self._transaction() as conn:
            return catalog_repo.set_card_set_active(conn, set_code, is_active=is_active)

    def list_upstream_catalog_sets(self) -> list[CardSet]:
        """List upstream Pokémon TCG sets not yet persisted in ``card_sets``.

        External HTTP fetch runs outside any DB transaction.
        """
        catalog_repo = self._require_catalog()
        catalog_source = self._require_catalog_source()
        with self._transaction() as conn:
            existing_codes = {s.set_code for s in catalog_repo.list_card_sets(conn)}
        upstream = catalog_source.fetch_sets_index()
        missing = [
            CardSet(
                set_code=s.set_code,
                name=s.name,
                series=s.series,
                printed_total=s.printed_total,
                is_active=False,
            )
            for s in upstream
            if s.set_code not in existing_codes
        ]
        return sorted(missing, key=lambda s: s.set_code)

    def import_upstream_catalog_sets(
        self,
        *,
        set_codes: list[str] | None = None,
        import_all: bool = False,
        is_active: bool = False,
    ) -> list[ImportedSetResult]:
        """Fetch and persist one, several, or all missing upstream Pokémon TCG sets.

        All external HTTP fetches execute before opening the write transaction.
        """
        catalog_repo = self._require_catalog()
        catalog_source = self._require_catalog_source()

        requested: list[str] = []
        seen_req: set[str] = set()
        for raw in set_codes or []:
            cleaned = sanitize_text(raw)
            if cleaned and cleaned not in seen_req:
                seen_req.add(cleaned)
                requested.append(cleaned)

        if not import_all and not requested:
            raise ValidationError("Provide at least one set_code or set import_all=true")

        with self._transaction() as conn:
            existing_codes = {s.set_code for s in catalog_repo.list_card_sets(conn)}

        upstream = catalog_source.fetch_sets_index()
        by_code = {s.set_code: s for s in upstream}

        if import_all:
            targets = sorted(
                (s for s in upstream if s.set_code not in existing_codes),
                key=lambda s: s.set_code,
            )
        else:
            targets = []
            for code in requested:
                found = by_code.get(code)
                if found is None:
                    raise NotFoundError(f"Upstream set '{code}' not found")
                targets.append(found)

        if not targets:
            return []

        fetched: list[tuple[CardSet, list[CardCatalogEntry]]] = []
        for target in targets:
            cards = catalog_source.fetch_set_cards(target.set_code)
            fetched.append(
                (
                    CardSet(
                        set_code=target.set_code,
                        name=target.name,
                        series=target.series,
                        printed_total=target.printed_total,
                        is_active=is_active,
                    ),
                    cards,
                )
            )

        results: list[ImportedSetResult] = []
        with self._transaction() as conn:
            for card_set, cards in fetched:
                results.append(
                    catalog_repo.upsert_card_set_with_cards(conn, card_set, cards)
                )
        return results

    def search_catalog(
        self,
        *,
        set_code: str | None = None,
        card_number: str | None = None,
        q: str | None = None,
    ) -> list[CardCatalogEntry]:
        catalog_repo = self._require_catalog()
        with self._transaction() as conn:
            return catalog_repo.search_catalog(
                conn, set_code=set_code, card_number=card_number, q=q
            )

    def correct_card(
        self,
        unik_kort_id: UUID,
        *,
        univ_kort_id: str | None = None,
        inventar_id: int | None = None,
        is_hit: bool | None = None,
    ) -> RegisteredCard:
        config_repo = self._require_config()
        catalog_repo = self._require_catalog()
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn)
            return catalog_repo.correct_card(
                conn,
                unik_kort_id,
                univ_kort_id=univ_kort_id,
                inventar_id=inventar_id,
                is_hit=is_hit,
                bulk_threshold_dkk=settings.bulk_threshold_dkk,
            )

    def delete_active_stream_card(self, unik_kort_id: UUID) -> None:
        """Hard-delete a mis-scanned card while its bag is still the active stream bag."""
        config_repo = self._require_config()
        catalog_repo = self._require_catalog()
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn, for_update=True)
            catalog_repo.delete_active_stream_card(
                conn,
                unik_kort_id,
                active_bag_id=settings.active_bag_id,
            )

    # -- internals -------------------------------------------------------------

    def _fetch_live_price(self, univ_kort_id: str, variant: str) -> Decimal | None:
        if self._pricing is None:
            return None
        try:
            return self._pricing.fetch_price_dkk(univ_kort_id, variant)
        except UpstreamUnavailableError:
            return None

    def _resolve_bag_owner_id(self, conn: Any, summary: BagWithOrder) -> int:
        if summary.order_user_id is not None:
            return summary.order_user_id
        order = self._bags.get_order(conn, summary.bag.original_order_id)
        if order is None:
            raise NotFoundError(f"Order {summary.bag.original_order_id} not found")
        return order.user_id

    def _register_card(
        self,
        *,
        explicit_bag_id: int | None,
        univ_kort_id: str,
        actor_user_id: int,
        enforce_set_lock: bool,
        is_hit_override: bool | None,
        manual_card: ManualCardInput | None,
    ) -> RegisteredCard:
        clean_univ_id = sanitize_text(univ_kort_id)
        if not clean_univ_id:
            raise ValidationError("univ_kort_id must not be blank")
        clean_manual = _validate_manual_input(manual_card) if manual_card is not None else None
        if is_hit_override is not None and not isinstance(is_hit_override, bool):
            raise ValidationError("is_hit_override must be a boolean")
        if not isinstance(enforce_set_lock, bool):
            raise ValidationError("enforce_set_lock must be a boolean")

        config_repo = self._require_config()
        catalog_repo = self._require_catalog()
        now = datetime.now(timezone.utc)

        # Phase 1: fast pre-check before any external HTTP call so invalid
        # requests fail immediately without holding DB locks during network I/O.
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn)
            target_bag_id = (
                explicit_bag_id if explicit_bag_id is not None else settings.active_bag_id
            )
            if target_bag_id is None:
                raise ConflictError("No active stream bag is open")

            summary = self._bags.get_bag_summary(conn, target_bag_id)
            if summary is None:
                raise NotFoundError(f"Bag {target_bag_id} not found")
            if summary.bag.status is not BagStatus.ACTIVE:
                raise ConflictError(
                    f"Bag {target_bag_id} has status {summary.bag.status.value} and cannot receive cards"
                )

            existing_entry = catalog_repo.get_catalog_entry(conn, clean_univ_id)
            if existing_entry is None and clean_manual is None:
                raise NotFoundError(f"Catalog card {clean_univ_id} not found")

            candidate_set = (
                clean_manual.set_code if clean_manual is not None else existing_entry.set_code
            )
            candidate_variant = (
                clean_manual.variant if clean_manual is not None else existing_entry.variant
            )
            effective_set_lock = (
                settings.active_set_code
                if explicit_bag_id is None or settings.active_bag_id == target_bag_id
                else resolve_active_set_code(
                    summary.order_set_code, bag_set_code=summary.bag.set_code
                )
            )
            enforce_set_lock_rule(candidate_set, effective_set_lock, enforce=enforce_set_lock)
            needs_price_fetch = existing_entry is None or not is_price_cache_fresh(
                existing_entry.price_updated_at, now
            )

        fetched_price = (
            self._fetch_live_price(clean_univ_id, candidate_variant)
            if needs_price_fetch
            else None
        )

        # Phase 2: single ACID write transaction with row-level locks.
        with self._transaction() as conn:
            settings = config_repo.get_settings(conn, for_update=True)
            target_bag_id = (
                explicit_bag_id if explicit_bag_id is not None else settings.active_bag_id
            )
            if target_bag_id is None:
                raise ConflictError("No active stream bag is open")

            summary = self._bags.get_bag_summary(conn, target_bag_id, for_update=True)
            if summary is None:
                raise NotFoundError(f"Bag {target_bag_id} not found")
            if summary.bag.status is not BagStatus.ACTIVE:
                raise ConflictError(
                    f"Bag {target_bag_id} has status {summary.bag.status.value} and cannot receive cards"
                )

            if clean_manual is not None:
                entry = catalog_repo.upsert_manual_catalog_entry(
                    conn, univ_kort_id=clean_univ_id, manual=clean_manual
                )
            else:
                loaded = catalog_repo.get_catalog_entry(conn, clean_univ_id, for_update=True)
                if loaded is None:
                    raise NotFoundError(f"Catalog card {clean_univ_id} not found")
                entry = loaded

            effective_set_lock = (
                settings.active_set_code
                if explicit_bag_id is None or settings.active_bag_id == target_bag_id
                else resolve_active_set_code(
                    summary.order_set_code, bag_set_code=summary.bag.set_code
                )
            )
            enforce_set_lock_rule(entry.set_code, effective_set_lock, enforce=enforce_set_lock)

            write_now = datetime.now(timezone.utc)
            if not is_price_cache_fresh(entry.price_updated_at, write_now) and fetched_price is not None:
                entry = catalog_repo.update_cached_price(
                    conn, entry.univ_kort_id, fetched_price, updated_at=write_now
                )

            is_hit = classify_is_hit(
                entry.cached_price,
                settings.bulk_threshold_dkk,
                is_hit_override=is_hit_override,
            )
            owner_user_id = self._resolve_bag_owner_id(conn, summary)
            item = catalog_repo.register_card_item(
                conn,
                univ_kort_id=entry.univ_kort_id,
                inventar_id=target_bag_id,
                owner_user_id=owner_user_id,
                is_hit=is_hit,
                actor_user_id=actor_user_id,
                reference_id=f"order:{summary.bag.original_order_id}",
            )
        return RegisteredCard(item=item, card=entry)
