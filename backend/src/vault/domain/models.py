"""Domain entities and enums (pure stdlib — no Pydantic, FastAPI or psycopg).

Mirrors specs/001-digital-card-vault/data-model.md. Prices and thresholds
use ``Decimal``; all entities are immutable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class UserRole(StrEnum):
    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"
    SYSTEM_COMPANY = "SYSTEM_COMPANY"
    SYSTEM_DONATION = "SYSTEM_DONATION"


class BagStatus(StrEnum):
    ACTIVE = "ACTIVE"
    EMPTY = "EMPTY"


class CardStatus(StrEnum):
    IN_VAULT = "IN_VAULT"
    LOCKED_IN_TRADE = "LOCKED_IN_TRADE"
    PENDING_SHIPMENT = "PENDING_SHIPMENT"
    SHIPPED = "SHIPPED"


class OwnershipEventType(StrEnum):
    INIT = "INIT"
    TRADE = "TRADE"
    BUYBACK = "BUYBACK"
    DONATION = "DONATION"
    SHIPMENT = "SHIPMENT"


class ShipmentStatus(StrEnum):
    REQUESTED = "REQUESTED"
    PICKING = "PICKING"
    SHIPPED = "SHIPPED"
    CANCELLED = "CANCELLED"


class RequestType(StrEnum):
    SHIPMENT = "SHIPMENT"
    DONATION = "DONATION"
    TRADE = "TRADE"
    BUYBACK = "BUYBACK"


class TradeProposalStatus(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    CANCELLED = "CANCELLED"


ALL_SETS = "ALL"
"""Sentinel for ``SystemSettings.active_set_code`` meaning "All Sets / Auto"."""

ENERGY_SET_CODE = "ENERGY"
"""``card_catalog.set_code`` of the basic Energy cards, which pass every set lock."""


# ---------------------------------------------------------------------------
# Persisted entities
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class User:
    user_id: int
    name: str
    email: str
    role: UserRole
    twitch_name: str | None = None
    password_hash: str | None = None
    store_credit: int = 0
    created_at: datetime | None = None

    @property
    def is_system_account(self) -> bool:
        return self.role in (UserRole.SYSTEM_COMPANY, UserRole.SYSTEM_DONATION)


@dataclass(frozen=True)
class Order:
    order_id: int
    shopify_order_id: int
    shopify_order_number: int
    user_id: int
    pack_count: int
    line_summary: str
    set_code: str | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class OrderItem:
    """One ordered pack line of an order (``order_items``); ``set_code`` may be ``None``."""

    order_item_id: int
    order_id: int
    product_title: str
    pack_count: int
    set_code: str | None = None


@dataclass(frozen=True)
class InventoryBag:
    inventar_id: int
    original_order_id: int
    status: BagStatus = BagStatus.ACTIVE
    created_at: datetime | None = None
    order_item_id: int | None = None
    set_code: str | None = None


@dataclass(frozen=True)
class BagWithOrder:
    """A bag together with the facts of its original order (read model)."""

    bag: InventoryBag
    shopify_order_number: int
    order_set_code: str | None = None
    order_user_id: int | None = None


@dataclass(frozen=True)
class CardSet:
    """Pokémon TCG expansion metadata persisted in ``card_sets``."""

    set_code: str
    name: str
    series: str
    printed_total: int
    is_active: bool = True


@dataclass(frozen=True)
class ImportedSetResult:
    """Result of importing one upstream Pokémon TCG set and its cards."""

    card_set: CardSet
    cards_imported: int


@dataclass(frozen=True)
class CardCatalogEntry:
    univ_kort_id: str
    name: str
    set_code: str
    card_number: str
    variant: str = "NORMAL"
    cardmarket_product_id: int | None = None
    image_url: str | None = None
    cached_price: Decimal | None = None
    price_updated_at: datetime | None = None


@dataclass(frozen=True)
class CardItem:
    unik_kort_id: UUID
    univ_kort_id: str
    inventar_id: int
    current_owner_id: int
    is_hit: bool
    status: CardStatus = CardStatus.IN_VAULT
    created_at: datetime | None = None


@dataclass(frozen=True)
class OwnershipLogEntry:
    log_id: int
    unik_kort_id: UUID
    to_user_id: int
    type: OwnershipEventType
    from_user_id: int | None = None
    reference_id: str | None = None
    actor_user_id: int | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class Shipment:
    shipment_id: int
    user_id: int
    status: ShipmentStatus = ShipmentStatus.REQUESTED
    tracking_nr: str | None = None
    created_at: datetime | None = None
    shipped_at: datetime | None = None


@dataclass(frozen=True)
class SystemSettings:
    bulk_threshold_dkk: Decimal = Decimal("10.00")
    vault_aging_days: int = 60
    active_bag_id: int | None = None
    active_set_code: str = ALL_SETS
    updated_at: datetime | None = None


# ---------------------------------------------------------------------------
# Read models / value objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PicklistGroup:
    """Cards of one shipment that sit in the same bag."""

    inventar_id: int
    take_whole_bag: bool
    instruction: str
    cards: tuple[CardItem, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class IncomingLineItem:
    title: str
    quantity: int


@dataclass(frozen=True)
class OrderLine:
    """A validated order line before it is stored as an ``OrderItem``."""

    product_title: str
    set_code: str | None
    pack_count: int


@dataclass(frozen=True)
class IncomingOrder:
    """Order as delivered by an ``OrderSourcePort`` (before GDPR minimisation)."""

    shopify_order_id: int
    shopify_order_number: int
    created_at: datetime
    first_name: str
    last_name: str
    email: str
    line_items: tuple[IncomingLineItem, ...]
    twitch_name: str | None = None


@dataclass(frozen=True)
class ManualCardInput:
    """Manual fallback catalog metadata when a card is not yet in ``card_catalog``."""

    name: str
    set_code: str
    card_number: str
    variant: str = "NORMAL"
    image_url: str | None = None


@dataclass(frozen=True)
class RegisteredCard:
    """A registered physical ``CardItem`` paired with its ``CardCatalogEntry``."""

    item: CardItem
    card: CardCatalogEntry


@dataclass(frozen=True)
class BagCardDetail:
    """One physical card in a bag together with its current owner and catalog entry."""

    item: CardItem
    owner: User
    card: CardCatalogEntry


@dataclass(frozen=True)
class BagDetail:
    """Full bag read model including order metadata and all cards in the bag."""

    bag: InventoryBag
    shopify_order_number: int
    order_set_code: str | None = None
    cards: tuple[BagCardDetail, ...] = field(default_factory=tuple)
    original_owner: User | None = None  # the customer of the original order


@dataclass(frozen=True)
class StreamStateInfo:
    """Server-persisted live-stream state (active bag + active set lock)."""

    active_bag_id: int | None
    active_set_code: str = ALL_SETS
    active_bag: BagDetail | None = None


@dataclass(frozen=True)
class ShipmentOverview:
    """A shipment with the number of cards on it (read model)."""

    shipment: Shipment
    item_count: int


@dataclass(frozen=True)
class RequestOutcome:
    """Result of a SHIPMENT / TRADE / DONATION request."""

    cards: tuple[CardItem, ...]
    new_status: CardStatus
    shipment_id: int | None = None
    new_owner_id: int | None = None


@dataclass(frozen=True)
class PicklistSource:
    """Everything needed to build and display one shipment's picklist."""

    shipment: Shipment
    shipment_cards: tuple[CardItem, ...]
    bag_contents: dict[int, tuple[CardItem, ...]]
    catalog: dict[str, CardCatalogEntry]
    owners: dict[int, User]


@dataclass(frozen=True)
class CardWithDetails:
    """A card item with its bag status, owner and catalog entry (read model)."""

    card: CardItem
    bag_status: BagStatus
    owner: User
    catalog: CardCatalogEntry


@dataclass(frozen=True)
class OwnershipLogDetail:
    """One ``OwnershipLog`` entry with its users resolved (read model)."""

    entry: OwnershipLogEntry
    to_user: User
    from_user: User | None = None


@dataclass(frozen=True)
class CardHistory:
    """A card, its current owner and catalog entry, and its ownership log, oldest first."""

    card: CardItem
    owner: User
    catalog: CardCatalogEntry
    events: tuple[OwnershipLogDetail, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class UserPortfolio:
    """A user with the cards on stock (``IN_VAULT``) and the shipped history."""

    user: User
    in_vault: tuple[CardWithDetails, ...]
    history: tuple[CardWithDetails, ...]


@dataclass(frozen=True)
class VaultOverview:
    """Graph-free vault overview (FR-013): ``IN_VAULT`` cards in ``ACTIVE`` bags only."""

    total_in_vault_cards: int
    active_bags_count: int
    affected_customers_count: int
    older_than_days_threshold: int
    aging_cards: tuple[CardWithDetails, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class TradeOutcome:
    """Result of a TRADE or BUYBACK ownership transfer."""

    cards: tuple[CardItem, ...]
    credit_deltas: dict[int, int]  # seller user_id -> store credit gained (BUYBACK only)


@dataclass(frozen=True)
class TradeProposal:
    """Persisted pending/resolved customer trade proposal (``trade_proposals``, T091)."""

    proposal_id: int
    from_user: User
    to_user: User
    wanted_card: BagCardDetail
    offered_cards: tuple[BagCardDetail, ...] = field(default_factory=tuple)
    status: TradeProposalStatus = TradeProposalStatus.PENDING
    created_at: datetime | None = None
    resolved_at: datetime | None = None
