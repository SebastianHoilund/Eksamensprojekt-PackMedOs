"""US6 unit tests: picklist grouping and request/shipment state guards (FR-014, FR-015).

Written test-first from spec.md (US6 scenario 3, FR-014, FR-015) and the state
machines in data-model.md §5. Expected red state until T058 adds the functions
below to ``vault.domain.rules`` (the import fails).

Interfaces assumed here (implement them as written, pure stdlib):

``build_picklist_groups(shipment_cards, bag_contents) -> list[PicklistGroup]``
    ``shipment_cards`` — the ``CardItem``s on one shipment.
    ``bag_contents``   — ``{inventar_id: [every CardItem currently in that bag]}``
                         for (at least) every bag a shipment card lies in.
    One group per bag, ordered by InventarID. A bag is "taken whole" when the
    shipment holds *every* card in it that is not already ``SHIPPED`` (cards
    shipped earlier are physically gone and do not count):
        take_whole_bag=True,  instruction ``"Tag hele pose #<id>"``
    otherwise only the listed cards are picked:
        take_whole_bag=False, instruction ``"Tag <n> kort fra pose #<id>"``
    ``cards`` always lists the shipment's cards from that bag, sorted by
    ``str(unik_kort_id)`` so the output is deterministic. A shipment card whose
    bag is missing from ``bag_contents``, or not found in it, raises
    ``ValidationError`` (inconsistent data must never yield a wrong picklist).

``assert_card_requestable(card)``   — only ``IN_VAULT`` may get a new request;
                                       anything else raises ``ConflictError`` (409).
``assert_card_cancellable(card)``   — only ``PENDING_SHIPMENT`` / ``LOCKED_IN_TRADE``
                                       can be cancelled back to ``IN_VAULT``;
                                       ``SHIPPED`` and ``IN_VAULT`` raise ``ConflictError``.
``assert_shipment_transition(current, target)`` — allowed:
    REQUESTED->PICKING, PICKING->SHIPPED, REQUESTED->CANCELLED, PICKING->CANCELLED.
    Everything else (skipping PICKING, leaving a terminal state, no-op moves,
    going backwards) raises ``ConflictError``.
"""

from __future__ import annotations

from uuid import UUID

import pytest

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import CardItem, CardStatus, PicklistGroup, ShipmentStatus
from vault.domain.rules import (
    assert_card_cancellable,
    assert_card_requestable,
    assert_shipment_transition,
    build_picklist_groups,
)

OWNER, OTHER_OWNER = 42, 43


def card(n: int, bag: int, status: CardStatus = CardStatus.PENDING_SHIPMENT,
         owner: int = OWNER) -> CardItem:
    """A card with a readable, deterministic UUID (00000000-...-<n>)."""
    return CardItem(
        unik_kort_id=UUID(int=n),
        univ_kort_id=f"sv3pt5-{n:03d}",
        inventar_id=bag,
        current_owner_id=owner,
        is_hit=False,
        status=status,
    )


def ids(cards) -> list[str]:
    return [str(c.unik_kort_id) for c in cards]


# ---------------------------------------------------------------------------
# build_picklist_groups
# ---------------------------------------------------------------------------


def test_every_remaining_card_in_the_bag_means_take_whole_bag():
    a, b = card(1, 822), card(2, 822)
    groups = build_picklist_groups([a, b], {822: [a, b]})
    assert groups == [
        PicklistGroup(inventar_id=822, take_whole_bag=True,
                      instruction="Tag hele pose #822", cards=(a, b)),
    ]


def test_single_card_bag_is_taken_whole():
    a = card(1, 900)
    (group,) = build_picklist_groups([a], {900: [a]})
    assert group.take_whole_bag and group.instruction == "Tag hele pose #900"


def test_cards_shipped_earlier_do_not_stop_a_whole_bag_pick():
    earlier = card(1, 822, CardStatus.SHIPPED)
    a, b = card(2, 822), card(3, 822)
    (group,) = build_picklist_groups([a, b], {822: [earlier, a, b]})
    assert group.take_whole_bag
    assert group.instruction == "Tag hele pose #822"
    assert group.cards == (a, b), "already-shipped cards are not on the picklist"


@pytest.mark.parametrize(
    "staying_status",
    [CardStatus.IN_VAULT, CardStatus.LOCKED_IN_TRADE, CardStatus.PENDING_SHIPMENT],
)
def test_a_card_that_stays_behind_means_itemised_pick(staying_status):
    a, b = card(1, 822), card(2, 822)
    stays = card(3, 822, staying_status)  # e.g. pending on ANOTHER shipment
    (group,) = build_picklist_groups([a, b], {822: [a, b, stays]})
    assert group.take_whole_bag is False
    assert group.instruction == "Tag 2 kort fra pose #822"
    assert group.cards == (a, b)


def test_shared_bag_with_another_owners_card_is_itemised():
    mine = card(1, 822)
    theirs = card(2, 822, CardStatus.IN_VAULT, owner=OTHER_OWNER)
    (group,) = build_picklist_groups([mine], {822: [mine, theirs]})
    assert not group.take_whole_bag
    assert group.instruction == "Tag 1 kort fra pose #822"
    assert group.cards == (mine,)


def test_groups_are_one_per_bag_and_ordered_by_inventar_id():
    whole = card(1, 822)
    part_a, part_b = card(2, 734), card(3, 734)
    stays = card(4, 734, CardStatus.IN_VAULT)
    groups = build_picklist_groups(
        [whole, part_b, part_a],
        {822: [whole], 734: [part_a, part_b, stays]},
    )
    assert [g.inventar_id for g in groups] == [734, 822]
    assert [(g.take_whole_bag, g.instruction) for g in groups] == [
        (False, "Tag 2 kort fra pose #734"),
        (True, "Tag hele pose #822"),
    ]


def test_cards_inside_a_group_are_sorted_by_unik_kort_id():
    a, b, c = card(3, 822), card(1, 822), card(2, 822)
    (group,) = build_picklist_groups([a, b, c], {822: [a, b, c]})
    assert ids(group.cards) == sorted(ids([a, b, c]))


def test_output_does_not_depend_on_input_order():
    cards = [card(1, 822), card(2, 734), card(3, 822)]
    contents = {822: [cards[0], cards[2]], 734: [cards[1]]}
    assert build_picklist_groups(cards, contents) == build_picklist_groups(
        list(reversed(cards)), {k: list(reversed(v)) for k, v in contents.items()}
    )


def test_bags_not_on_the_shipment_are_ignored():
    a = card(1, 822)
    untouched = card(2, 999, CardStatus.IN_VAULT)
    groups = build_picklist_groups([a], {822: [a], 999: [untouched]})
    assert [g.inventar_id for g in groups] == [822]


def test_empty_shipment_gives_empty_picklist():
    assert build_picklist_groups([], {}) == []


def test_shipment_card_whose_bag_contents_are_missing_is_rejected():
    with pytest.raises(ValidationError):
        build_picklist_groups([card(1, 822)], {})


def test_shipment_card_absent_from_its_bag_listing_is_rejected():
    stranger = card(1, 822)
    with pytest.raises(ValidationError):
        build_picklist_groups([stranger], {822: [card(2, 822, CardStatus.IN_VAULT)]})


def test_result_is_a_list_of_picklist_groups_with_tuple_cards():
    a = card(1, 822)
    groups = build_picklist_groups([a], {822: [a]})
    assert isinstance(groups, list) and isinstance(groups[0], PicklistGroup)
    assert isinstance(groups[0].cards, tuple)


# ---------------------------------------------------------------------------
# Request guards (FR-014)
# ---------------------------------------------------------------------------


def test_in_vault_card_can_be_requested():
    assert_card_requestable(card(1, 822, CardStatus.IN_VAULT))  # no exception


@pytest.mark.parametrize(
    "status", [CardStatus.LOCKED_IN_TRADE, CardStatus.PENDING_SHIPMENT, CardStatus.SHIPPED]
)
def test_locked_or_shipped_card_cannot_be_requested_again(status):
    with pytest.raises(ConflictError):
        assert_card_requestable(card(1, 822, status))


@pytest.mark.parametrize("status", [CardStatus.PENDING_SHIPMENT, CardStatus.LOCKED_IN_TRADE])
def test_pending_or_locked_card_can_be_cancelled(status):
    assert_card_cancellable(card(1, 822, status))  # no exception


def test_shipped_card_cannot_be_cancelled():
    with pytest.raises(ConflictError):
        assert_card_cancellable(card(1, 822, CardStatus.SHIPPED))


def test_in_vault_card_has_nothing_to_cancel():
    with pytest.raises(ConflictError):
        assert_card_cancellable(card(1, 822, CardStatus.IN_VAULT))


# ---------------------------------------------------------------------------
# Shipment status transitions (data-model.md §5)
# ---------------------------------------------------------------------------

S = ShipmentStatus
ALLOWED = {
    (S.REQUESTED, S.PICKING),
    (S.PICKING, S.SHIPPED),
    (S.REQUESTED, S.CANCELLED),
    (S.PICKING, S.CANCELLED),
}
ALL_PAIRS = [(a, b) for a in S for b in S]


@pytest.mark.parametrize(("current", "target"), sorted(ALLOWED))
def test_allowed_shipment_transitions(current, target):
    assert_shipment_transition(current, target)  # no exception


@pytest.mark.parametrize(
    ("current", "target"), [p for p in ALL_PAIRS if p not in ALLOWED]
)
def test_every_other_shipment_transition_is_a_conflict(current, target):
    with pytest.raises(ConflictError):
        assert_shipment_transition(current, target)


def test_transition_matrix_is_complete():
    # 4 statuses x 4 statuses: exactly 4 allowed, 12 rejected.
    assert len(ALL_PAIRS) == 16 and len(ALLOWED) == 4
