"""Card registration, FR-010 correction, card search, and set-filtered catalog lookup
endpoints (ADMIN only)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from vault.application.bag_stream_service import BagStreamService
from vault.application.search_overview_service import SearchOverviewService
from vault.domain.models import BagStatus, CardStatus
from vault.presentation.dependencies import AdminPrincipal, get_bag_service, get_search_service
from vault.presentation.routes.stream import to_manual_input, to_registered_card
from vault.presentation.routes.users import to_card_search_item
from vault.presentation.schemas import (
    BagStatusLiteral,
    CardCatalogItem,
    CardHistoryResponse,
    CardSearchItem,
    CardSetItem,
    CardSetUpdateRequest,
    CardStatusLiteral,
    CatalogSetImportRequest,
    CatalogSetImportResponse,
    CorrectCardRequest,
    ErrorResponse,
    ImportedCardSetItem,
    OwnershipLogItem,
    RegisterCardRequest,
    RegisteredCardResponse,
    UserSummary,
)

router = APIRouter()

BagService = Annotated[BagStreamService, Depends(get_bag_service)]
SearchService = Annotated[SearchOverviewService, Depends(get_search_service)]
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


@router.get(
    "/cards",
    tags=["Cards"],
    response_model=list[CardSearchItem],
    responses={**_AUTH_ERRORS, 422: {"model": ErrorResponse}},
    summary="Søg og filtrér kort på kunde, InventarID og status (ADMIN)",
)
def search_cards(
    _: AdminPrincipal,
    service: SearchService,
    customer: Annotated[str | None, Query()] = None,
    inventar_id: Annotated[int | None, Query()] = None,
    bag_status: Annotated[BagStatusLiteral | None, Query()] = None,
    card_status: Annotated[CardStatusLiteral | None, Query()] = None,
    donated: Annotated[bool | None, Query()] = None,
) -> list[CardSearchItem]:
    results = service.search_cards(
        customer=customer,
        inventar_id=inventar_id,
        bag_status=BagStatus(bag_status) if bag_status else None,
        card_status=CardStatus(card_status) if card_status else None,
        donated=donated,
    )
    return [to_card_search_item(item) for item in results]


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


@router.delete(
    "/cards/{unik_kort_id}",
    tags=["Cards"],
    status_code=204,
    response_class=Response,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Slet fejlscannet IN_VAULT-kort helt mens posen stadig er aktiv på streamen (ADMIN)",
)
def delete_active_stream_card(
    unik_kort_id: UUID,
    _: AdminPrincipal,
    service: BagService,
) -> Response:
    service.delete_active_stream_card(unik_kort_id)
    return Response(status_code=204)


@router.get(
    "/cards/{unik_kort_id}/history",
    tags=["Cards"],
    response_model=CardHistoryResponse,
    responses={**_AUTH_ERRORS, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Hent kortets fulde, uforanderlige ejerskabshistorik (OwnershipLog) (ADMIN)",
)
def get_card_history(
    unik_kort_id: UUID,
    _: AdminPrincipal,
    service: SearchService,
) -> CardHistoryResponse:
    history = service.get_card_history(unik_kort_id)
    return CardHistoryResponse(
        unik_kort_id=history.card.unik_kort_id,
        univ_kort_id=history.card.univ_kort_id,
        inventar_id=history.card.inventar_id,
        status=history.card.status.value,
        current_owner=UserSummary.model_validate(history.owner),
        card=CardCatalogItem.model_validate(history.catalog),
        events=[
            OwnershipLogItem(
                log_id=e.entry.log_id,
                type=e.entry.type.value,
                from_user=UserSummary.model_validate(e.from_user) if e.from_user else None,
                to_user=UserSummary.model_validate(e.to_user),
                reference_id=e.entry.reference_id,
                actor_user_id=e.entry.actor_user_id,
                created_at=e.entry.created_at,
            )
            for e in history.events
        ],
    )


@router.get(
    "/catalog/sets",
    tags=["Catalog"],
    response_model=list[CardSetItem],
    responses={**_AUTH_ERRORS, 422: {"model": ErrorResponse}},
    summary="List understøttede Pokémon TCG-udvidelser i kortkataloget (evt. kun aktive) (ADMIN)",
)
def list_catalog_sets(
    _: AdminPrincipal,
    service: BagService,
    active_only: Annotated[bool, Query()] = False,
) -> list[CardSetItem]:
    sets = service.list_catalog_sets(active_only=active_only)
    return [CardSetItem.model_validate(entry) for entry in sets]


@router.get(
    "/catalog/sets/upstream",
    tags=["Catalog"],
    response_model=list[CardSetItem],
    responses={
        **_AUTH_ERRORS,
        502: {"model": ErrorResponse},
    },
    summary="Søg efter nye Pokémon TCG-sæt i PokemonTCG/pokemon-tcg-data som endnu ikke findes i PostgreSQL (ADMIN)",
)
def list_upstream_catalog_sets(
    _: AdminPrincipal,
    service: BagService,
) -> list[CardSetItem]:
    sets = service.list_upstream_catalog_sets()
    return [CardSetItem.model_validate(entry) for entry in sets]


@router.post(
    "/catalog/sets/import",
    tags=["Catalog"],
    status_code=201,
    response_model=CatalogSetImportResponse,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Hent og importér ét, flere eller alle nye Pokémon TCG-sæt og deres kort til PostgreSQL (ADMIN)",
)
def import_upstream_catalog_sets(
    body: CatalogSetImportRequest,
    _: AdminPrincipal,
    service: BagService,
) -> CatalogSetImportResponse:
    results = service.import_upstream_catalog_sets(
        set_codes=body.set_codes,
        import_all=body.import_all,
        is_active=body.is_active,
    )
    items = [
        ImportedCardSetItem(
            set_code=r.card_set.set_code,
            name=r.card_set.name,
            series=r.card_set.series,
            printed_total=r.card_set.printed_total,
            is_active=r.card_set.is_active,
            cards_imported=r.cards_imported,
        )
        for r in results
    ]
    return CatalogSetImportResponse(
        imported=items,
        total_sets=len(items),
        total_cards=sum(item.cards_imported for item in items),
    )


@router.patch(
    "/catalog/sets/{set_code}",
    tags=["Catalog"],
    response_model=CardSetItem,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Aktivér eller deaktivér et Pokémon TCG-sæt i sortimentet uden at slette kort (ADMIN)",
)
def update_catalog_set(
    set_code: str,
    body: CardSetUpdateRequest,
    _: AdminPrincipal,
    service: BagService,
) -> CardSetItem:
    updated = service.set_catalog_set_active(set_code, is_active=body.is_active)
    return CardSetItem.model_validate(updated)


@router.get(
    "/catalog/cards",
    tags=["Catalog"],
    response_model=list[CardCatalogItem],
    responses={**_AUTH_ERRORS, 422: {"model": ErrorResponse}},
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
