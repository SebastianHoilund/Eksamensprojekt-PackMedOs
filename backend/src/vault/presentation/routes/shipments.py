"""Shipment endpoints (ADMIN only): list, get, picklist, status updates."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vault.application.fulfillment_trade_service import FulfillmentTradeService, Picklist
from vault.domain.models import CardItem, ShipmentOverview, ShipmentStatus
from vault.presentation.dependencies import AdminPrincipal, get_fulfillment_service
from vault.presentation.schemas import (
    BagCardItem,
    CardCatalogItem,
    ErrorResponse,
    PicklistGroupResponse,
    PicklistResponse,
    ShipmentStatusUpdate,
    ShipmentSummary,
    ShipmentUpdateResponse,
    UserSummary,
)

router = APIRouter(tags=["Shipments"])

Service = Annotated[FulfillmentTradeService, Depends(get_fulfillment_service)]
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}
_NOT_FOUND = {404: {"model": ErrorResponse}}


def to_summary(overview: ShipmentOverview) -> ShipmentSummary:
    shipment = overview.shipment
    return ShipmentSummary(
        shipment_id=shipment.shipment_id,
        user_id=shipment.user_id,
        status=shipment.status.value,
        tracking_nr=shipment.tracking_nr,
        created_at=shipment.created_at,
        shipped_at=shipment.shipped_at,
        item_count=overview.item_count,
    )


def _card(card: CardItem, picklist: Picklist) -> BagCardItem:
    return BagCardItem(
        unik_kort_id=card.unik_kort_id,
        univ_kort_id=card.univ_kort_id,
        status=card.status.value,
        is_hit=card.is_hit,
        created_at=card.created_at,
        owner=UserSummary.model_validate(picklist.owners[card.current_owner_id]),
        card=CardCatalogItem.model_validate(picklist.catalog[card.univ_kort_id]),
    )


@router.get("/shipments", response_model=list[ShipmentSummary], responses=_ERRORS,
            summary="List alle forsendelser (ADMIN)")
def list_shipments(_: AdminPrincipal, service: Service) -> list[ShipmentSummary]:
    return [to_summary(s) for s in service.list_shipments()]


@router.get("/shipments/{shipment_id}", response_model=ShipmentSummary,
            responses={**_ERRORS, **_NOT_FOUND, 422: {"model": ErrorResponse}},
            summary="Hent én forsendelse (ADMIN)")
def get_shipment(shipment_id: int, _: AdminPrincipal, service: Service) -> ShipmentSummary:
    return to_summary(service.get_shipment(shipment_id))


@router.get("/shipments/{shipment_id}/picklist", response_model=PicklistResponse,
            responses={**_ERRORS, **_NOT_FOUND, 422: {"model": ErrorResponse}},
            summary="Hent plukliste grupperet efter InventarID (ADMIN)")
def get_picklist(shipment_id: int, _: AdminPrincipal, service: Service) -> PicklistResponse:
    picklist = service.get_picklist(shipment_id)
    return PicklistResponse(
        shipment_id=picklist.shipment.shipment_id,
        status=picklist.shipment.status.value,
        groups=[
            PicklistGroupResponse(
                inventar_id=group.inventar_id,
                take_whole_bag=group.take_whole_bag,
                instruction=group.instruction,
                cards=[_card(card, picklist) for card in group.cards],
            )
            for group in picklist.groups
        ],
    )


@router.patch("/shipments/{shipment_id}", response_model=ShipmentUpdateResponse,
              responses={**_ERRORS, **_NOT_FOUND, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
              summary="Opdatér forsendelsesstatus og markér tomme poser EMPTY (ADMIN)")
def update_shipment(shipment_id: int, body: ShipmentStatusUpdate, admin: AdminPrincipal,
                    service: Service) -> ShipmentUpdateResponse:
    update = service.update_shipment_status(
        shipment_id, ShipmentStatus(body.status),
        actor_id=admin.user_id, tracking_nr=body.tracking_nr,
    )
    return ShipmentUpdateResponse(
        shipment=to_summary(update.shipment), emptied_bag_ids=update.emptied_bag_ids,
    )
