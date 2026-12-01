"""Inventory-bag endpoints (ADMIN only): create, list, label."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from vault.application.bag_stream_service import BagStreamService
from vault.domain.models import BagStatus, BagWithOrder
from vault.presentation.dependencies import AdminPrincipal, get_bag_service
from vault.presentation.schemas import (
    BagCreateRequest,
    BagLabelResponse,
    BagSummary,
    ErrorResponse,
    LabelDimensions,
)

router = APIRouter(tags=["Bags"])

BagService = Annotated[BagStreamService, Depends(get_bag_service)]
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


def to_summary(item: BagWithOrder) -> BagSummary:
    bag = item.bag
    return BagSummary(
        inventar_id=bag.inventar_id,
        original_order_id=bag.original_order_id,
        shopify_order_number=item.shopify_order_number,
        order_set_code=item.order_set_code,
        status=bag.status.value,
        created_at=bag.created_at,
        label_url=f"/api/v1/bags/{bag.inventar_id}/label",
    )


@router.post("/bags", status_code=201, response_model=BagSummary,
             responses={**_ERRORS, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
             summary="Opret ny inventarpose med fortløbende InventarID på en ordre (ADMIN)")
def create_bag(body: BagCreateRequest, _: AdminPrincipal, service: BagService) -> BagSummary:
    return to_summary(service.create_bag(body.order_id))


@router.get("/bags", response_model=list[BagSummary], responses=_ERRORS,
            summary="List inventarposer med valgfrit statusfilter (ADMIN)")
def list_bags(_: AdminPrincipal, service: BagService,
              status: Annotated[Literal["ACTIVE", "EMPTY"] | None, Query()] = None) -> list[BagSummary]:
    wanted = BagStatus(status) if status else None
    return [to_summary(b) for b in service.list_bags(wanted)]


@router.get("/bags/{inventar_id}/label", response_model=BagLabelResponse,
            responses={**_ERRORS, 404: {"model": ErrorResponse}},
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
