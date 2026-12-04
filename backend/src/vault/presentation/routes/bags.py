"""Inventory-bag endpoints (ADMIN only): create, list, look up, label."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from vault.application.bag_stream_service import BagStreamService
from vault.application.search_overview_service import SearchOverviewService
from vault.domain.models import BagStatus, BagWithOrder, CardStatus
from vault.presentation.dependencies import AdminPrincipal, get_bag_service, get_search_service
from vault.presentation.routes.stream import to_bag_detail
from vault.presentation.schemas import (
    BagCreateRequest,
    BagDetailResponse,
    BagLabelResponse,
    BagSummary,
    CardStatusLiteral,
    ErrorResponse,
    LabelDimensions,
)

router = APIRouter(tags=["Bags"])

BagService = Annotated[BagStreamService, Depends(get_bag_service)]
SearchService = Annotated[SearchOverviewService, Depends(get_search_service)]
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


def to_summary(item: BagWithOrder) -> BagSummary:
    bag = item.bag
    return BagSummary(
        inventar_id=bag.inventar_id,
        original_order_id=bag.original_order_id,
        shopify_order_number=item.shopify_order_number,
        order_set_code=item.order_set_code,
        set_code=bag.set_code,
        order_item_id=bag.order_item_id,
        status=bag.status.value,
        created_at=bag.created_at,
        label_url=f"/api/v1/bags/{bag.inventar_id}/label",
    )


@router.post("/bags", status_code=201, response_model=BagSummary,
             responses={**_ERRORS, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
             summary="Opret ny inventarpose med fortløbende InventarID på en ordre, evt. fra en ordrelinje (ADMIN)")
def create_bag(body: BagCreateRequest, _: AdminPrincipal, service: BagService) -> BagSummary:
    return to_summary(
        service.create_bag(body.order_id, order_item_id=body.order_item_id, set_code=body.set_code)
    )


@router.get("/bags", response_model=list[BagSummary],
            responses={**_ERRORS, 422: {"model": ErrorResponse}},
            summary="List inventarposer med valgfrit statusfilter (ADMIN)")
def list_bags(_: AdminPrincipal, service: BagService,
              status: Annotated[Literal["ACTIVE", "EMPTY"] | None, Query()] = None) -> list[BagSummary]:
    wanted = BagStatus(status) if status else None
    return [to_summary(b) for b in service.list_bags(wanted)]


@router.get("/bags/{inventar_id}", response_model=BagDetailResponse,
            responses={**_ERRORS, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
            summary="Søg pose frem via InventarID/QR-scan inkl. delt ejerskab (ADMIN)")
def get_bag_detail(
    inventar_id: int,
    _: AdminPrincipal,
    service: SearchService,
    card_status: Annotated[CardStatusLiteral | None, Query()] = None,
    donated: Annotated[bool | None, Query()] = None,
) -> BagDetailResponse:
    detail = service.get_bag_detail(
        inventar_id,
        card_status=CardStatus(card_status) if card_status else None,
        donated=donated,
    )
    return to_bag_detail(detail)


@router.get("/bags/{inventar_id}/label", response_model=BagLabelResponse,
            responses={**_ERRORS, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
            summary="Hent Zebra 50.8 x 38.1 mm QR-labeldata til pose (ADMIN)")
def get_label(inventar_id: int, _: AdminPrincipal, service: BagService) -> BagLabelResponse:
    label = service.get_label(inventar_id)
    return BagLabelResponse(
        inventar_id=label.inventar_id,
        original_order_id=label.original_order_id,
        shopify_order_number=label.shopify_order_number,
        dimensions_mm=LabelDimensions(width=label.width_mm, height=label.height_mm),
        qr_svg=label.qr_svg,
    )
