"""Vault overview and persisted thresholds (ADMIN only, US5 / FR-013)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from vault.application.search_overview_service import SearchOverviewService
from vault.domain.models import SystemSettings as DomainSettings
from vault.domain.rules import MAX_VAULT_AGING_DAYS
from vault.presentation.dependencies import AdminPrincipal, get_search_service
from vault.presentation.routes.users import to_card_search_item
from vault.presentation.schemas import (
    ErrorResponse,
    SettingsUpdateRequest,
    SystemSettings,
    VaultOverviewResponse,
)

router = APIRouter(tags=["Vault"])

Service = Annotated[SearchOverviewService, Depends(get_search_service)]
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


def to_settings(settings: DomainSettings) -> SystemSettings:
    return SystemSettings.model_validate(settings)


@router.get(
    "/vault/overview",
    response_model=VaultOverviewResponse,
    responses={**_ERRORS, 422: {"model": ErrorResponse}},
    summary="Enkelt graf-frit lageroverblik og liggetidsfilter med ad-hoc override (ADMIN)",
)
def get_vault_overview(
    _: AdminPrincipal,
    service: Service,
    older_than_days: Annotated[int | None, Query(ge=0, le=MAX_VAULT_AGING_DAYS)] = None,
) -> VaultOverviewResponse:
    overview = service.get_vault_overview(older_than_days=older_than_days)
    return VaultOverviewResponse(
        total_in_vault_cards=overview.total_in_vault_cards,
        active_bags_count=overview.active_bags_count,
        affected_customers_count=overview.affected_customers_count,
        older_than_days_threshold=overview.older_than_days_threshold,
        aging_cards=[to_card_search_item(item) for item in overview.aging_cards],
    )


@router.get(
    "/settings",
    response_model=SystemSettings,
    responses=_ERRORS,
    summary="Hent globalt persisterede grænser og stream-tilstand (ADMIN)",
)
def get_settings(_: AdminPrincipal, service: Service) -> SystemSettings:
    return to_settings(service.get_settings())


@router.patch(
    "/settings",
    response_model=SystemSettings,
    responses={**_ERRORS, 422: {"model": ErrorResponse}},
    summary="Opdatér bulk-værdigrænse og standard liggetid globalt (ADMIN)",
)
def update_settings(
    body: SettingsUpdateRequest, _: AdminPrincipal, service: Service
) -> SystemSettings:
    return to_settings(
        service.update_settings(
            bulk_threshold_dkk=body.bulk_threshold_dkk,
            vault_aging_days=body.vault_aging_days,
        )
    )
