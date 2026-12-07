"""Request endpoints (ADMIN only): register and cancel requests on bags or cards."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from vault.application.fulfillment_trade_service import FulfillmentTradeService
from vault.domain.models import BagCardDetail, RequestType, TradeProposal, TradeProposalStatus
from vault.presentation.dependencies import AdminPrincipal, get_fulfillment_service
from vault.presentation.schemas import (
    BagCardItem,
    CancelRequest,
    CancelResponse,
    CardCatalogItem,
    ErrorResponse,
    RequestCreate,
    RequestResponse,
    TradeProposalCreateRequest,
    TradeProposalResponse,
    TradeProposalStatusLiteral,
    TradeRequest,
    TradeResponse,
    UserSummary,
)

router = APIRouter(tags=["Requests & Trades"])

Service = Annotated[FulfillmentTradeService, Depends(get_fulfillment_service)]
_AUTH_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}
_ERRORS = {
    400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse},
    404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse},
}


def _to_bag_card_item(detail: BagCardDetail) -> BagCardItem:
    return BagCardItem(
        unik_kort_id=detail.item.unik_kort_id,
        univ_kort_id=detail.item.univ_kort_id,
        status=detail.item.status.value,
        is_hit=detail.item.is_hit,
        created_at=detail.item.created_at,
        owner=UserSummary.model_validate(detail.owner),
        card=CardCatalogItem.model_validate(detail.card),
    )


def _to_trade_proposal_response(proposal: TradeProposal) -> TradeProposalResponse:
    return TradeProposalResponse(
        proposal_id=proposal.proposal_id,
        status=proposal.status.value,
        from_user=UserSummary.model_validate(proposal.from_user),
        to_user=UserSummary.model_validate(proposal.to_user),
        wanted_card=_to_bag_card_item(proposal.wanted_card),
        offered_cards=[_to_bag_card_item(c) for c in proposal.offered_cards],
        created_at=proposal.created_at,
        resolved_at=proposal.resolved_at,
    )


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


@router.get(
    "/trade-proposals",
    response_model=list[TradeProposalResponse],
    responses={**_AUTH_ERRORS, 422: {"model": ErrorResponse}},
    summary="List persisterede bytteforslag med valgfrit bruger- og statusfilter (ADMIN)",
)
def list_trade_proposals(
    _: AdminPrincipal,
    service: Service,
    user_id: Annotated[int | None, Query()] = None,
    status: Annotated[TradeProposalStatusLiteral | None, Query()] = None,
) -> list[TradeProposalResponse]:
    proposals = service.list_trade_proposals(
        user_id=user_id,
        status=TradeProposalStatus(status) if status else None,
    )
    return [_to_trade_proposal_response(p) for p in proposals]


@router.post(
    "/trade-proposals",
    status_code=201,
    response_model=TradeProposalResponse,
    responses=_ERRORS,
    summary="Opret bytteforslag og lås involverede kort i LOCKED_IN_TRADE atomisk (ADMIN)",
)
def create_trade_proposal(
    body: TradeProposalCreateRequest,
    _: AdminPrincipal,
    service: Service,
) -> TradeProposalResponse:
    proposal = service.create_trade_proposal(
        from_user_id=body.from_user_id,
        to_user_id=body.to_user_id,
        wanted_card_id=body.wanted_card_id,
        offered_card_ids=body.offered_card_ids,
    )
    return _to_trade_proposal_response(proposal)


@router.post(
    "/trade-proposals/{proposal_id}/accept",
    response_model=TradeProposalResponse,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Acceptér afventende bytteforslag og overdrag ejerskab atomisk (ADMIN)",
)
def accept_trade_proposal(
    proposal_id: int,
    admin: AdminPrincipal,
    service: Service,
) -> TradeProposalResponse:
    proposal = service.accept_trade_proposal(proposal_id, actor_id=admin.user_id)
    return _to_trade_proposal_response(proposal)


@router.post(
    "/trade-proposals/{proposal_id}/cancel",
    response_model=TradeProposalResponse,
    responses={
        **_AUTH_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Annullér/afvis afventende bytteforslag og frigiv låste kort til IN_VAULT (ADMIN)",
)
def cancel_trade_proposal(
    proposal_id: int,
    _: AdminPrincipal,
    service: Service,
) -> TradeProposalResponse:
    proposal = service.cancel_trade_proposal(proposal_id)
    return _to_trade_proposal_response(proposal)
