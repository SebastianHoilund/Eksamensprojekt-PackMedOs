"""T091 unit tests: ``TradeProposalStatus`` transitions and service validation (US8).

Written test-first (Constitution Principle IX).
"""

from __future__ import annotations

from contextlib import contextmanager
from uuid import uuid4

import pytest

from vault.application.fulfillment_trade_service import FulfillmentTradeService
from vault.domain.errors import BadRequestError, ConflictError
from vault.domain.models import TradeProposalStatus
from vault.domain.rules import assert_trade_proposal_transition


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (TradeProposalStatus.PENDING, TradeProposalStatus.ACCEPTED),
        (TradeProposalStatus.PENDING, TradeProposalStatus.CANCELLED),
    ],
)
def test_allowed_trade_proposal_transitions(current, target):
    assert_trade_proposal_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (TradeProposalStatus.PENDING, TradeProposalStatus.PENDING),
        (TradeProposalStatus.ACCEPTED, TradeProposalStatus.PENDING),
        (TradeProposalStatus.ACCEPTED, TradeProposalStatus.ACCEPTED),
        (TradeProposalStatus.ACCEPTED, TradeProposalStatus.CANCELLED),
        (TradeProposalStatus.CANCELLED, TradeProposalStatus.PENDING),
        (TradeProposalStatus.CANCELLED, TradeProposalStatus.ACCEPTED),
        (TradeProposalStatus.CANCELLED, TradeProposalStatus.CANCELLED),
    ],
)
def test_invalid_trade_proposal_transitions_raise_conflict(current, target):
    with pytest.raises(ConflictError):
        assert_trade_proposal_transition(current, target)


class _DummyStore:
    pass


def test_create_trade_proposal_rejects_self_trade_and_duplicate_cards():
    @contextmanager
    def tx():
        yield object()

    svc = FulfillmentTradeService(_DummyStore(), tx)
    wanted = uuid4()
    offered = uuid4()

    with pytest.raises(BadRequestError):
        svc.create_trade_proposal(
            from_user_id=10,
            to_user_id=10,
            wanted_card_id=wanted,
            offered_card_ids=[],
        )

    with pytest.raises(BadRequestError):
        svc.create_trade_proposal(
            from_user_id=10,
            to_user_id=11,
            wanted_card_id=wanted,
            offered_card_ids=[wanted],
        )

    with pytest.raises(BadRequestError):
        svc.create_trade_proposal(
            from_user_id=10,
            to_user_id=11,
            wanted_card_id=wanted,
            offered_card_ids=[offered, offered],
        )
