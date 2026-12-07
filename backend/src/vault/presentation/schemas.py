"""HTTP wire DTOs (Pydantic v2) shared by the route modules.

Field names, nullability and enums mirror
specs/001-digital-card-vault/contracts/swagger.json. Pydantic is used only in
this layer; the domain stays stdlib-only.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StrictInt, model_validator

from vault.domain.rules import MAX_BULK_THRESHOLD_DKK, MAX_VAULT_AGING_DAYS

# Domain code uses Decimal for money; the contract exposes plain JSON numbers.
MoneyDKK = Annotated[
    Decimal,
    PlainSerializer(lambda value: float(value), return_type=float, when_used="json"),
]

UserRoleLiteral = Literal["CUSTOMER", "ADMIN", "SYSTEM_COMPANY", "SYSTEM_DONATION"]
BagStatusLiteral = Literal["ACTIVE", "EMPTY"]
CardStatusLiteral = Literal["IN_VAULT", "LOCKED_IN_TRADE", "PENDING_SHIPMENT", "SHIPPED"]


class WireModel(BaseModel):
    """Base for all DTOs: rejects unknown fields on input, reads attributes."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)


# --- Errors -----------------------------------------------------------------


class ErrorBody(WireModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(WireModel):
    error: ErrorBody

    @classmethod
    def of(
        cls, code: str, message: str, details: dict[str, Any] | None = None
    ) -> ErrorResponse:
        return cls(error=ErrorBody(code=code, message=message, details=details))


class HealthResponse(WireModel):
    status: str
    database: str


# --- Auth -------------------------------------------------------------------

# Deliberately a light shape check, not EmailStr: email-validator rejects
# reserved domains such as ".invalid"/".test" that synthetic data relies on.
_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class TokenRequest(WireModel):
    email: Annotated[str, Field(pattern=_EMAIL_PATTERN, max_length=255)]
    password: Annotated[str, Field(max_length=1024)]


# --- Users / orders / bags ----------------------------------------------------


class UserSummary(WireModel):
    user_id: int
    name: str
    email: str
    store_credit: int
    role: UserRoleLiteral
    twitch_name: str | None = None


class TokenResponse(WireModel):
    access_token: str
    token_type: str
    expires_in: int
    user: UserSummary


class OrderItemSummary(WireModel):
    order_item_id: int
    product_title: str
    pack_count: int
    set_code: str | None = None


class OrderResponse(WireModel):
    order_id: int
    shopify_order_id: int
    shopify_order_number: int
    pack_count: int
    line_summary: str
    created_at: datetime
    customer: UserSummary
    set_code: str | None = None
    bag_ids: list[int] | None = None
    items: list[OrderItemSummary] | None = None


class SyncResponse(WireModel):
    synced_orders: int
    skipped_existing: int
    orders: list[OrderResponse]


class _Inbound(BaseModel):
    """Third-party payloads carry many extra fields: ignore them, don't reject."""

    model_config = ConfigDict(extra="ignore")


class ShopifyCustomer(_Inbound):
    first_name: str
    last_name: str
    email: str


class ShopifyNoteAttribute(_Inbound):
    name: str
    value: str | None = None


class ShopifyLineItem(_Inbound):
    title: str
    quantity: int


class ShopifyOrderPayload(_Inbound):
    """Shape of swagger ``ShopifyOrderPayload`` (also Shopify's order webhook)."""

    id: int
    order_number: int
    created_at: datetime
    customer: ShopifyCustomer
    line_items: list[ShopifyLineItem]
    note_attributes: list[ShopifyNoteAttribute] = []


class BagCreateRequest(WireModel):
    order_id: int
    order_item_id: int | None = None
    set_code: Annotated[str, Field(max_length=32)] | None = None


class LabelDimensions(WireModel):
    width: float
    height: float


class BagLabelResponse(WireModel):
    inventar_id: int
    original_order_id: int
    shopify_order_number: int
    dimensions_mm: LabelDimensions
    qr_svg: str


class BagSummary(WireModel):
    inventar_id: int
    original_order_id: int
    shopify_order_number: int
    status: BagStatusLiteral
    created_at: datetime
    label_url: str
    order_set_code: str | None = None
    set_code: str | None = None
    order_item_id: int | None = None


# --- Catalog / settings -------------------------------------------------------


class CardSetItem(WireModel):
    set_code: str
    name: str
    series: str
    printed_total: int
    is_active: bool = True


class CardSetUpdateRequest(WireModel):
    is_active: bool


class CatalogSetImportRequest(WireModel):
    set_codes: list[str] = Field(default_factory=list)
    import_all: bool = False
    is_active: bool = False

    @model_validator(mode="after")
    def _require_target(self) -> CatalogSetImportRequest:
        if not self.import_all and not any(s.strip() for s in self.set_codes):
            raise ValueError("Provide at least one set_code or set import_all=true")
        return self


class ImportedCardSetItem(WireModel):
    set_code: str
    name: str
    series: str
    printed_total: int
    is_active: bool
    cards_imported: int


class CatalogSetImportResponse(WireModel):
    imported: list[ImportedCardSetItem]
    total_sets: int
    total_cards: int


class CardCatalogItem(WireModel):
    univ_kort_id: str
    name: str
    set_code: str
    card_number: str
    variant: str
    cardmarket_product_id: int | None = None
    image_url: str | None = None
    cached_price: MoneyDKK | None = None
    price_updated_at: datetime | None = None


class SystemSettings(WireModel):
    bulk_threshold_dkk: MoneyDKK
    vault_aging_days: int
    active_set_code: str
    updated_at: datetime
    active_bag_id: int | None = None


class SettingsUpdateRequest(WireModel):
    """``PATCH /settings``: omitted fields keep their stored value; at least one is required."""

    bulk_threshold_dkk: Annotated[
        Decimal, Field(ge=0, le=MAX_BULK_THRESHOLD_DKK, allow_inf_nan=False)
    ] | None = None
    vault_aging_days: Annotated[StrictInt, Field(ge=0, le=MAX_VAULT_AGING_DAYS)] | None = None

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> SettingsUpdateRequest:
        if self.bulk_threshold_dkk is None and self.vault_aging_days is None:
            raise ValueError("Provide bulk_threshold_dkk and/or vault_aging_days")
        return self


# --- Cards, requests, shipments, picklist ---------------------------------------

ShipmentStatusLiteral = Literal["REQUESTED", "PICKING", "SHIPPED", "CANCELLED"]
RequestTypeLiteral = Literal["SHIPMENT", "DONATION", "TRADE", "BUYBACK"]


class BagCardItem(WireModel):
    unik_kort_id: UUID
    univ_kort_id: str
    status: CardStatusLiteral
    is_hit: bool
    created_at: datetime
    owner: UserSummary
    card: CardCatalogItem


class BagDetailResponse(WireModel):
    inventar_id: int
    original_order_id: int
    shopify_order_number: int
    order_set_code: str | None = None
    set_code: str | None = None
    order_item_id: int | None = None
    original_owner: UserSummary | None = None
    status: BagStatusLiteral
    created_at: datetime
    cards: list[BagCardItem]


class StreamStateResponse(WireModel):
    active_bag_id: int | None = None
    active_set_code: str
    active_bag: BagDetailResponse | None = None


class ActivateBagRequest(WireModel):
    inventar_id: int
    set_code: str | None = None


class CloseActiveBagResponse(WireModel):
    closed_inventar_id: int | None = None


class SetActiveSetRequest(WireModel):
    set_code: str


class ManualCardPayload(WireModel):
    name: str
    set_code: str
    card_number: str
    variant: str = "NORMAL"
    image_url: str | None = None


class RegisterCardRequest(WireModel):
    univ_kort_id: str
    enforce_set_lock: bool = True
    is_hit_override: bool | None = None
    manual_card: ManualCardPayload | None = None


class RegisteredCardResponse(WireModel):
    unik_kort_id: UUID
    inventar_id: int
    univ_kort_id: str
    current_owner_id: int
    status: CardStatusLiteral
    is_hit: bool
    cached_price: MoneyDKK | None = None
    card: CardCatalogItem


class CorrectCardRequest(WireModel):
    univ_kort_id: str | None = None
    inventar_id: int | None = None
    is_hit: bool | None = None

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> CorrectCardRequest:
        if self.univ_kort_id is None and self.inventar_id is None and self.is_hit is None:
            raise ValueError("At least one field (univ_kort_id, inventar_id, is_hit) must be provided")
        return self


class RequestCreate(WireModel):
    type: RequestTypeLiteral
    user_id: int
    inventar_id: int | None = None
    unik_kort_ids: list[UUID] | None = None


class RequestResponse(WireModel):
    request_id: str
    type: RequestTypeLiteral
    affected_cards: int
    new_card_status: Literal["IN_VAULT", "LOCKED_IN_TRADE", "PENDING_SHIPMENT"]
    shipment_id: int | None = None
    new_owner_id: int | None = None


class CancelRequest(WireModel):
    shipment_id: int | None = None
    unik_kort_ids: list[UUID] | None = None


class CancelResponse(WireModel):
    released_cards: int
    cancelled_shipment_id: int | None = None


class ShipmentSummary(WireModel):
    shipment_id: int
    user_id: int
    status: ShipmentStatusLiteral
    created_at: datetime
    item_count: int
    tracking_nr: str | None = None
    shipped_at: datetime | None = None


class ShipmentStatusUpdate(WireModel):
    status: Literal["PICKING", "SHIPPED", "CANCELLED"]
    tracking_nr: Annotated[str | None, Field(max_length=100)] = None


class ShipmentUpdateResponse(WireModel):
    shipment: ShipmentSummary
    emptied_bag_ids: list[int]


class PicklistGroupResponse(WireModel):
    inventar_id: int
    take_whole_bag: bool
    instruction: str
    cards: list[BagCardItem]


class PicklistResponse(WireModel):
    shipment_id: int
    status: ShipmentStatusLiteral
    groups: list[PicklistGroupResponse]


class CardSearchItem(WireModel):
    unik_kort_id: UUID
    inventar_id: int
    bag_status: BagStatusLiteral
    status: CardStatusLiteral
    is_hit: bool
    created_at: datetime
    owner: UserSummary
    card: CardCatalogItem


class VaultOverviewResponse(WireModel):
    total_in_vault_cards: int
    active_bags_count: int
    affected_customers_count: int
    older_than_days_threshold: int
    aging_cards: list[CardSearchItem]


OwnershipEventLiteral = Literal["INIT", "TRADE", "BUYBACK", "DONATION", "SHIPMENT"]


class OwnershipLogItem(WireModel):
    log_id: int
    type: OwnershipEventLiteral
    from_user: UserSummary | None = None
    to_user: UserSummary
    reference_id: str | None = None
    actor_user_id: int | None = None
    created_at: datetime


class CardHistoryResponse(WireModel):
    unik_kort_id: UUID
    univ_kort_id: str
    inventar_id: int
    status: CardStatusLiteral
    current_owner: UserSummary
    card: CardCatalogItem
    events: list[OwnershipLogItem]


class UserPortfolioResponse(WireModel):
    user: UserSummary
    in_vault: list[CardSearchItem]
    history: list[CardSearchItem]


class TransferItem(WireModel):
    unik_kort_id: UUID
    to_user_id: int


class TradeRequest(WireModel):
    type: Literal["TRADE", "BUYBACK"]
    transfers: Annotated[list[TransferItem], Field(min_length=1)]


class TradeResponse(WireModel):
    trade_id: str
    type: Literal["TRADE", "BUYBACK"]
    transferred_cards: int
    credit_deltas: dict[str, int]


TradeProposalStatusLiteral = Literal["PENDING", "ACCEPTED", "CANCELLED"]


class TradeProposalCreateRequest(WireModel):
    from_user_id: int
    to_user_id: int
    wanted_card_id: UUID
    offered_card_ids: list[UUID] = []


class TradeProposalResponse(WireModel):
    proposal_id: int
    status: TradeProposalStatusLiteral
    from_user: UserSummary
    to_user: UserSummary
    wanted_card: BagCardItem
    offered_cards: list[BagCardItem]
    created_at: datetime
    resolved_at: datetime | None = None
