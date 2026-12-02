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

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, model_validator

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


# --- Catalog / settings -------------------------------------------------------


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


# --- Stream / cards (US3) -----------------------------------------------------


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
