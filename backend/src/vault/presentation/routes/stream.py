"""Live-stream endpoints (ADMIN only): stream state, active bag mutex, set lock,
and set-locked card registration (FR-006, FR-007, FR-008, FR-009, SC-009).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vault.application.bag_stream_service import BagStreamService
from vault.domain.models import (
    BagCardDetail,
    BagDetail,
    ManualCardInput,
    RegisteredCard,
    StreamStateInfo,
)
from vault.presentation.dependencies import AdminPrincipal, get_bag_service
from vault.presentation.schemas import (
    ActivateBagRequest,
    BagCardItem,
    BagDetailResponse,
    CardCatalogItem,
    CloseActiveBagResponse,
    ErrorResponse,
    RegisterCardRequest,
    RegisteredCardResponse,
    SetActiveSetRequest,
    StreamStateResponse,
    UserSummary,
)

router = APIRouter(tags=["Stream"])

BagService = Annotated[BagStreamService, Depends(get_bag_service)]
_AUTH_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


def to_bag_card_item(entry: BagCardDetail) -> BagCardItem:
    return BagCardItem(
        unik_kort_id=entry.item.unik_kort_id,
        univ_kort_id=entry.item.univ_kort_id,
        status=entry.item.status.value,
        is_hit=entry.item.is_hit,
        created_at=entry.item.created_at,
        owner=UserSummary.model_validate(entry.owner),
        card=CardCatalogItem.model_validate(entry.card),
    )


def to_bag_detail(detail: BagDetail) -> BagDetailResponse:
    return BagDetailResponse(
        inventar_id=detail.bag.inventar_id,
        original_order_id=detail.bag.original_order_id,
        shopify_order_number=detail.shopify_order_number,
        order_set_code=detail.order_set_code,
        set_code=detail.bag.set_code,
        order_item_id=detail.bag.order_item_id,
        original_owner=(
            UserSummary.model_validate(detail.original_owner)
            if detail.original_owner is not None
            else None
        ),
        status=detail.bag.status.value,
        created_at=detail.bag.created_at,
        cards=[to_bag_card_item(c) for c in detail.cards],
    )


def to_stream_state(state: StreamStateInfo) -> StreamStateResponse:
    return StreamStateResponse(
        active_bag_id=state.active_bag_id,
        active_set_code=state.active_set_code,
        active_bag=to_bag_detail(state.active_bag) if state.active_bag is not None else None,
    )


def to_manual_input(body: RegisterCardRequest) -> ManualCardInput | None:
    if body.manual_card is None:
        return None
    mc = body.manual_card
    return ManualCardInput(
        name=mc.name,
        set_code=mc.set_code,
        card_number=mc.card_number,
        variant=mc.variant,
        image_url=mc.image_url,
    )


def to_registered_card(result: RegisteredCard) -> RegisteredCardResponse:
    return RegisteredCardResponse(
        unik_kort_id=result.item.unik_kort_id,
        inventar_id=result.item.inventar_id,
        univ_kort_id=result.item.univ_kort_id,
        current_owner_id=result.item.current_owner_id,
        status=result.item.status.value,
        is_hit=result.item.is_hit,
        cached_price=result.card.cached_price,
        card=CardCatalogItem.model_validate(result.card),
    )


@router.get(
    "/stream/state",
    response_model=StreamStateResponse,
    responses=_AUTH_ERRORS,
    summary="Hent server-persisteret aktiv stream-pose og aktiv sætlås (ADMIN)",
)
def get_stream_state(_: AdminPrincipal, service: BagService) -> StreamStateResponse:
    return to_stream_state(service.get_stream_state())


@router.put(
    "/stream/active-bag",
    response_model=StreamStateResponse,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Vælg én aktiv pose til live-scanning og forudvælg sætlås fra ordre (ADMIN)",
)
def activate_stream_bag(
    body: ActivateBagRequest, _: AdminPrincipal, service: BagService
) -> StreamStateResponse:
    return to_stream_state(
        service.activate_stream_bag(body.inventar_id, set_code=body.set_code)
    )


@router.delete(
    "/stream/active-bag",
    response_model=CloseActiveBagResponse,
    responses=_AUTH_ERRORS,
    summary="Luk den nuværende aktive stream-pose før næste pose vælges (ADMIN)",
)
def close_stream_bag(_: AdminPrincipal, service: BagService) -> CloseActiveBagResponse:
    closed_id = service.close_stream_bag()
    return CloseActiveBagResponse(closed_inventar_id=closed_id)


@router.put(
    "/stream/active-set",
    response_model=StreamStateResponse,
    responses={**_AUTH_ERRORS, 422: {"model": ErrorResponse}},
    summary="Overstyr eller skift aktiv sætlås (fx til andet sæt eller ALL) (ADMIN)",
)
def set_active_set(
    body: SetActiveSetRequest, _: AdminPrincipal, service: BagService
) -> StreamStateResponse:
    return to_stream_state(service.set_active_set(body.set_code))


@router.post(
    "/stream/cards",
    status_code=201,
    response_model=RegisteredCardResponse,
    responses={
        400: {"model": ErrorResponse},
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Registrér scannet kort automatisk i serverens aktuelt aktive pose med sætlås-tjek (ADMIN)",
)
def register_stream_card(
    body: RegisterCardRequest, principal: AdminPrincipal, service: BagService
) -> RegisteredCardResponse:
    registered = service.register_in_active_stream_bag(
        univ_kort_id=body.univ_kort_id,
        actor_user_id=principal.user_id,
        enforce_set_lock=body.enforce_set_lock,
        is_hit_override=body.is_hit_override,
        manual_card=to_manual_input(body),
    )
    return to_registered_card(registered)
