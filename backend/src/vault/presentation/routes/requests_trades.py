"""Request endpoints (ADMIN only): register and cancel requests on bags or cards."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vault.application.fulfillment_trade_service import FulfillmentTradeService
from vault.domain.models import RequestType
from vault.presentation.dependencies import AdminPrincipal, get_fulfillment_service
from vault.presentation.schemas import (
    CancelRequest,
    CancelResponse,
    ErrorResponse,
    RequestCreate,
    RequestResponse,
    TradeRequest,
    TradeResponse,
)

router = APIRouter(tags=["Requests & Trades"])

Service = Annotated[FulfillmentTradeService, Depends(get_fulfillment_service)]
_ERRORS = {
    400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse},
    404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse},
}


@router.post("/requests", status_code=201, response_model=RequestResponse, responses=_ERRORS,
             summary="Registrér anmodning på pose eller udvalgte kort (ADMIN)")
def create_request(body: RequestCreate, admin: AdminPrincipal, service: Service) -> RequestResponse:
    result = service.create_request(
        request_type=RequestType(body.type),
        user_id=body.user_id,
        actor_id=admin.user_id,
        inventar_id=body.inventar_id,
        card_ids=body.unik_kort_ids,
    )
    outcome = result.outcome
    return RequestResponse(
        request_id=result.request_id,
        type=result.request_type.value,
        affected_cards=len(outcome.cards),
        new_card_status=outcome.new_status.value,
        shipment_id=outcome.shipment_id,
        new_owner_id=outcome.new_owner_id,
    )


@router.post("/requests/cancel", response_model=CancelResponse, responses=_ERRORS,
             summary="Annullér ikke-afsendt SHIPMENT eller uafsluttet LOCKED_IN_TRADE (ADMIN)")
def cancel_request(body: CancelRequest, _: AdminPrincipal, service: Service) -> CancelResponse:
    result = service.cancel_request(shipment_id=body.shipment_id, card_ids=body.unik_kort_ids)
    return CancelResponse(
        released_cards=result.released_cards,
        cancelled_shipment_id=result.cancelled_shipment_id,
    )


@router.post("/trades", response_model=TradeResponse, responses=_ERRORS,
             summary="Gennemfør atomisk ejerskabsoverdragelse (bytte) eller store-credit-opkøb (ADMIN)")
def execute_trade(body: TradeRequest, admin: AdminPrincipal, service: Service) -> TradeResponse:
    result = service.execute_trade_or_buyback(
        trade_type=RequestType(body.type),
        transfers=[(t.unik_kort_id, t.to_user_id) for t in body.transfers],
        actor_id=admin.user_id,
    )
    return TradeResponse(
        trade_id=result.trade_id,
        type=result.trade_type.value,
        transferred_cards=len(result.outcome.cards),
        credit_deltas={str(user_id): delta for user_id, delta in result.outcome.credit_deltas.items()},
    )
