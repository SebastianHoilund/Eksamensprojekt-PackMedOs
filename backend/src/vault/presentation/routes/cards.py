"""Card registration, FR-010 correction, and set-filtered catalog lookup endpoints (ADMIN only)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from vault.application.bag_stream_service import BagStreamService
from vault.presentation.dependencies import AdminPrincipal, get_bag_service
from vault.presentation.routes.stream import to_manual_input, to_registered_card
from vault.presentation.schemas import (
    CardCatalogItem,
    CorrectCardRequest,
    ErrorResponse,
    RegisterCardRequest,
    RegisteredCardResponse,
)

router = APIRouter()

BagService = Annotated[BagStreamService, Depends(get_bag_service)]
_AUTH_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


@router.post(
    "/bags/{inventar_id}/cards",
    tags=["Cards"],
    status_code=201,
    response_model=RegisteredCardResponse,
    responses={
        400: {"model": ErrorResponse},
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Registrér kort eksplicit mod et angivet InventarID (inkl. manuel fallback) (ADMIN)",
)
def register_card_in_bag(
    inventar_id: int,
    body: RegisterCardRequest,
    principal: AdminPrincipal,
    service: BagService,
) -> RegisteredCardResponse:
    registered = service.register_in_bag(
        inventar_id,
        univ_kort_id=body.univ_kort_id,
        actor_user_id=principal.user_id,
        enforce_set_lock=body.enforce_set_lock,
        is_hit_override=body.is_hit_override,
        manual_card=to_manual_input(body),
    )
    return to_registered_card(registered)


@router.patch(
    "/cards/{unik_kort_id}",
    tags=["Cards"],
    response_model=RegisteredCardResponse,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Ret fejlregistreret IN_VAULT-kort (univ_kort_id, flyt til ACTIVE pose og/eller is_hit) uden ny OwnershipLog (ADMIN)",
)
def correct_card(
    unik_kort_id: UUID,
    body: CorrectCardRequest,
    _: AdminPrincipal,
    service: BagService,
) -> RegisteredCardResponse:
    corrected = service.correct_card(
        unik_kort_id,
        univ_kort_id=body.univ_kort_id,
        inventar_id=body.inventar_id,
        is_hit=body.is_hit,
    )
    return to_registered_card(corrected)


@router.get(
    "/catalog/cards",
    tags=["Catalog"],
    response_model=list[CardCatalogItem],
    responses=_AUTH_ERRORS,
    summary="Sæt-filtreret opslag i lokalt kortkatalog til OCR-pipeline og manuel fallback (ADMIN)",
)
def search_catalog_cards(
    _: AdminPrincipal,
    service: BagService,
    q: Annotated[str | None, Query()] = None,
    set_code: Annotated[str | None, Query()] = None,
    card_number: Annotated[str | None, Query()] = None,
) -> list[CardCatalogItem]:
    entries = service.search_catalog(set_code=set_code, card_number=card_number, q=q)
    return [CardCatalogItem.model_validate(entry) for entry in entries]
