"""Fulfilment use cases (US6): requests, cancellation, donation, shipments, picklists.

Each call runs in one ACID transaction. The repository locks rows and applies
the domain state rules; this service picks the right operation, checks the
request shape, and builds the grouped picklist (FR-014 – FR-016).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID, uuid4

from vault.domain.errors import BadRequestError, NotFoundError, ValidationError
from vault.domain.models import (
    CardCatalogEntry,
    PicklistGroup,
    PicklistSource,
    RequestOutcome,
    RequestType,
    Shipment,
    ShipmentOverview,
    ShipmentStatus,
    TradeOutcome,
    TradeProposal,
    TradeProposalStatus,
    User,
)
from vault.domain.rules import build_picklist_groups


class ShipmentStore(Protocol):
    def create_shipment_or_lock_trade(self, conn: Any, *, request_type: RequestType, user_id: int,
                                      inventar_id: int | None = None,
                                      card_ids: Sequence[UUID] | None = None) -> RequestOutcome: ...
    def execute_donation(self, conn: Any, *, user_id: int, actor_id: int, reference_id: str,
                         inventar_id: int | None = None,
                         card_ids: Sequence[UUID] | None = None) -> RequestOutcome: ...
    def cancel_pending_request(self, conn: Any, *, shipment_id: int | None = None,
                               card_ids: Sequence[UUID] | None = None) -> tuple[int, int | None]: ...
    def list_shipments(self, conn: Any) -> list[ShipmentOverview]: ...
    def get_shipment(self, conn: Any, shipment_id: int) -> ShipmentOverview | None: ...
    def get_picklist_rows(self, conn: Any, shipment_id: int) -> PicklistSource | None: ...
    def execute_trade_or_buyback(self, conn: Any, *, trade_type: RequestType,
                                 transfers: Sequence[tuple[UUID, int]], actor_id: int,
                                 reference_id: str) -> TradeOutcome: ...
    def execute_buyback_request(self, conn: Any, *, user_id: int, actor_id: int, reference_id: str,
                                inventar_id: int | None = None,
                                card_ids: Sequence[UUID] | None = None) -> RequestOutcome: ...
    def mark_picking(self, conn: Any, shipment_id: int) -> ShipmentOverview: ...
    def cancel_shipment(self, conn: Any, shipment_id: int) -> ShipmentOverview: ...
    def confirm_shipment_shipped(self, conn: Any, shipment_id: int, *, actor_id: int,
                                 tracking_nr: str | None = None) -> tuple[ShipmentOverview, list[int]]: ...
    def list_trade_proposals(self, conn: Any, *, user_id: int | None = None,
                             status: TradeProposalStatus | None = None) -> list[TradeProposal]: ...
    def create_trade_proposal(self, conn: Any, *, from_user_id: int, to_user_id: int,
                              wanted_card_id: UUID,
                              offered_card_ids: Sequence[UUID]) -> TradeProposal: ...
    def accept_trade_proposal(self, conn: Any, proposal_id: int, *, actor_id: int,
                              reference_id: str) -> TradeProposal: ...
    def cancel_trade_proposal(self, conn: Any, proposal_id: int) -> TradeProposal: ...


TransactionFactory = Callable[[], AbstractContextManager[Any]]


@dataclass(frozen=True)
class RequestResult:
    request_id: str
    request_type: RequestType
    outcome: RequestOutcome


@dataclass(frozen=True)
class TradeResult:
    trade_id: str
    trade_type: RequestType
    outcome: TradeOutcome


@dataclass(frozen=True)
class CancelResult:
    released_cards: int
    cancelled_shipment_id: int | None


@dataclass(frozen=True)
class Picklist:
    shipment: Shipment
    groups: list[PicklistGroup]
    catalog: dict[str, CardCatalogEntry]
    owners: dict[int, User]


@dataclass(frozen=True)
class ShipmentUpdate:
    shipment: ShipmentOverview
    emptied_bag_ids: list[int]


def _require_exactly_one(first: object | None, second: Sequence[object] | None,
                         first_name: str, second_name: str) -> None:
    if (first is None) == (not second):
        raise BadRequestError(f"Give exactly one of {first_name} or a non-empty {second_name}")


def new_request_id() -> str:
    return f"req-{uuid4().hex[:12]}"


def new_trade_id() -> str:
    return f"trd-{uuid4().hex[:12]}"


class FulfillmentTradeService:
    def __init__(self, shipments: ShipmentStore, transaction: TransactionFactory) -> None:
        self._shipments = shipments
        self._transaction = transaction

    # -- requests ------------------------------------------------------------

    def create_request(
        self,
        *,
        request_type: RequestType,
        user_id: int,
        actor_id: int,
        inventar_id: int | None = None,
        card_ids: Sequence[UUID] | None = None,
    ) -> RequestResult:
        """SHIPMENT/TRADE lock the cards (step 1 of 2); DONATION and BUYBACK
        transfer them at once (BUYBACK adds +1 store credit per card)."""
        _require_exactly_one(inventar_id, card_ids, "inventar_id", "unik_kort_ids")
        request_id = new_request_id()
        with self._transaction() as conn:
            if request_type in (RequestType.SHIPMENT, RequestType.TRADE):
                outcome = self._shipments.create_shipment_or_lock_trade(
                    conn, request_type=request_type, user_id=user_id,
                    inventar_id=inventar_id, card_ids=card_ids,
                )
            elif request_type is RequestType.DONATION:
                outcome = self._shipments.execute_donation(
                    conn, user_id=user_id, actor_id=actor_id, reference_id=request_id,
                    inventar_id=inventar_id, card_ids=card_ids,
                )
            elif request_type is RequestType.BUYBACK:
                outcome = self._shipments.execute_buyback_request(
                    conn, user_id=user_id, actor_id=actor_id, reference_id=request_id,
                    inventar_id=inventar_id, card_ids=card_ids,
                )
            else:
                raise ValidationError(f"Unsupported request type {request_type.value}")
        return RequestResult(request_id, request_type, outcome)

    def execute_trade_or_buyback(
        self,
        *,
        trade_type: RequestType,
        transfers: Sequence[tuple[UUID, int]],
        actor_id: int,
    ) -> TradeResult:
        """FR-018: transfer ownership atomically. TRADE -> another customer;
        BUYBACK -> SYSTEM_COMPANY with +1 store credit per card to the seller."""
        if trade_type not in (RequestType.TRADE, RequestType.BUYBACK):
            raise ValidationError(f"{trade_type.value} is not a trade type")
        if not transfers:
            raise BadRequestError("At least one transfer is required")
        card_ids = [card_id for card_id, _ in transfers]
        if len(set(card_ids)) != len(card_ids):
            raise BadRequestError("The same card appears more than once")
        trade_id = new_trade_id()
        with self._transaction() as conn:
            outcome = self._shipments.execute_trade_or_buyback(
                conn, trade_type=trade_type, transfers=transfers,
                actor_id=actor_id, reference_id=trade_id,
            )
        return TradeResult(trade_id, trade_type, outcome)

    def cancel_request(
        self, *, shipment_id: int | None = None, card_ids: Sequence[UUID] | None = None,
    ) -> CancelResult:
        """FR-014: release a not-yet-shipped shipment or trade-locked cards to IN_VAULT."""
        _require_exactly_one(shipment_id, card_ids, "shipment_id", "unik_kort_ids")
        with self._transaction() as conn:
            released, cancelled = self._shipments.cancel_pending_request(
                conn, shipment_id=shipment_id, card_ids=card_ids,
            )
        return CancelResult(released, cancelled)

    # -- shipments -------------------------------------------------------------

    def list_shipments(self) -> list[ShipmentOverview]:
        with self._transaction() as conn:
            return self._shipments.list_shipments(conn)

    def get_shipment(self, shipment_id: int) -> ShipmentOverview:
        with self._transaction() as conn:
            found = self._shipments.get_shipment(conn, shipment_id)
        if found is None:
            raise NotFoundError(f"Shipment {shipment_id} not found")
        return found

    def get_picklist(self, shipment_id: int) -> Picklist:
        with self._transaction() as conn:
            source = self._shipments.get_picklist_rows(conn, shipment_id)
        if source is None:
            raise NotFoundError(f"Shipment {shipment_id} not found")
        groups = build_picklist_groups(source.shipment_cards, source.bag_contents)
        return Picklist(source.shipment, groups, source.catalog, source.owners)

    def update_shipment_status(
        self,
        shipment_id: int,
        target: ShipmentStatus,
        *,
        actor_id: int,
        tracking_nr: str | None = None,
    ) -> ShipmentUpdate:
        """PICKING, SHIPPED (logs + auto-EMPTY) or CANCELLED; illegal moves are 409."""
        with self._transaction() as conn:
            if target is ShipmentStatus.PICKING:
                return ShipmentUpdate(self._shipments.mark_picking(conn, shipment_id), [])
            if target is ShipmentStatus.CANCELLED:
                return ShipmentUpdate(self._shipments.cancel_shipment(conn, shipment_id), [])
            if target is ShipmentStatus.SHIPPED:
                shipment, emptied = self._shipments.confirm_shipment_shipped(
                    conn, shipment_id, actor_id=actor_id, tracking_nr=tracking_nr,
                )
                return ShipmentUpdate(shipment, emptied)
        raise ValidationError(f"Cannot set a shipment to {target.value}")

    # -- trade proposals (T091) ------------------------------------------------

    def list_trade_proposals(
        self,
        *,
        user_id: int | None = None,
        status: TradeProposalStatus | None = None,
    ) -> list[TradeProposal]:
        with self._transaction() as conn:
            return self._shipments.list_trade_proposals(conn, user_id=user_id, status=status)

    def create_trade_proposal(
        self,
        *,
        from_user_id: int,
        to_user_id: int,
        wanted_card_id: UUID,
        offered_card_ids: Sequence[UUID] = (),
    ) -> TradeProposal:
        if from_user_id == to_user_id:
            raise BadRequestError("Cannot create a trade proposal with yourself")
        offered = list(offered_card_ids)
        if wanted_card_id in offered:
            raise BadRequestError("wanted_card_id cannot also appear in offered_card_ids")
        if len(set(offered)) != len(offered):
            raise BadRequestError("Duplicate card in offered_card_ids")
        with self._transaction() as conn:
            return self._shipments.create_trade_proposal(
                conn,
                from_user_id=from_user_id,
                to_user_id=to_user_id,
                wanted_card_id=wanted_card_id,
                offered_card_ids=offered,
            )

    def accept_trade_proposal(self, proposal_id: int, *, actor_id: int) -> TradeProposal:
        trade_id = new_trade_id()
        with self._transaction() as conn:
            return self._shipments.accept_trade_proposal(
                conn, proposal_id, actor_id=actor_id, reference_id=trade_id
            )

    def cancel_trade_proposal(self, proposal_id: int) -> TradeProposal:
        with self._transaction() as conn:
            return self._shipments.cancel_trade_proposal(conn, proposal_id)
