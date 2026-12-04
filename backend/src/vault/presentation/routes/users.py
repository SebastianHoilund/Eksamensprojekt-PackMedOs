"""User endpoints: searchable user list (ADMIN) and portfolio data for a user
(own data, or ADMIN)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from vault.application.search_overview_service import SearchOverviewService
from vault.domain.models import CardWithDetails, UserRole
from vault.presentation.dependencies import (
    AdminPrincipal,
    SelfOrAdminPrincipal,
    get_search_service,
)
from vault.presentation.schemas import (
    CardCatalogItem,
    CardSearchItem,
    ErrorResponse,
    UserPortfolioResponse,
    UserRoleLiteral,
    UserSummary,
)

router = APIRouter(tags=["Users"])

Service = Annotated[SearchOverviewService, Depends(get_search_service)]


def to_card_search_item(item: CardWithDetails) -> CardSearchItem:
    card = item.card
    return CardSearchItem(
        unik_kort_id=card.unik_kort_id,
        inventar_id=card.inventar_id,
        bag_status=item.bag_status.value,
        status=card.status.value,
        is_hit=card.is_hit,
        created_at=card.created_at,
        owner=UserSummary.model_validate(item.owner),
        card=CardCatalogItem.model_validate(item.catalog),
    )


@router.get(
    "/users",
    response_model=list[UserSummary],
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Søg brugere på navn, Twitch-navn eller e-mail med valgfrit rollefilter (ADMIN)",
)
def list_users(
    _: AdminPrincipal,
    service: Service,
    q: Annotated[str | None, Query(max_length=120)] = None,
    role: Annotated[UserRoleLiteral | None, Query()] = None,
) -> list[UserSummary]:
    users = service.list_users(q=q, role=UserRole(role) if role else None)
    return [UserSummary.model_validate(u) for u in users]


@router.get(
    "/users/{user_id}/cards",
    response_model=UserPortfolioResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Hent kundens kort på lager (IN_VAULT) og historik (SHIPPED) med CardCatalog-værdi",
)
def get_user_cards(user_id: int, _: SelfOrAdminPrincipal, service: Service) -> UserPortfolioResponse:
    # The dependency has already refused other customers' ids (403), so only
    # ADMIN can reach the 404 for an unknown user.
    portfolio = service.get_user_portfolio(user_id)
    return UserPortfolioResponse(
        user=UserSummary.model_validate(portfolio.user),
        in_vault=[to_card_search_item(i) for i in portfolio.in_vault],
        history=[to_card_search_item(i) for i in portfolio.history],
    )
