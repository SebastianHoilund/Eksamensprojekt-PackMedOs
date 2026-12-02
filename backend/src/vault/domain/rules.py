"""Pure business rules (stdlib only)."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Mapping, Sequence

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import (
    CardItem,
    CardStatus,
    IncomingLineItem,
    PicklistGroup,
    ShipmentStatus,
)


def sanitize_text(value: str) -> str:
    """Normalise free text: drop control characters, collapse whitespace, trim.

    Raises ``ValidationError`` if ``value`` is not a string.
    """
    if not isinstance(value, str):
        raise ValidationError("Expected text")
    cleaned = "".join(
        " " if ch.isspace() else ch
        for ch in value
        if ch.isspace() or unicodedata.category(ch) != "Cc"
    )
    return " ".join(cleaned.split())


def anonymize_customer_name(full_name: str) -> str:
    """GDPR data minimisation (FR-002): ``"Mads Kristensen"`` -> ``"Mads K."``.

    The last word is the surname and is reduced to its upper-cased first
    letter; everything before it is kept as the first name. A single word is
    treated as a first name and returned unchanged. Already-minimised input
    is stable. Blank input raises ``ValidationError``.
    """
    words = sanitize_text(full_name).split(" ")
    if words == [""]:
        raise ValidationError("Customer name must not be blank")
    if len(words) == 1:
        return words[0]
    first_name = " ".join(words[:-1])
    return f"{first_name} {words[-1][0].upper()}."


# --- Order -> set code (FR-001, FR-006) --------------------------------------

# Normalised keyword in a product title -> Pokémon TCG set code.
_SET_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("pokemon 151", "sv3pt5"),
    ("stellar crown", "sv7"),
)


def _normalise_title(title: str) -> str:
    """Lower-case, strip accents and collapse whitespace."""
    decomposed = unicodedata.normalize("NFKD", title)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(stripped.casefold().split())


def infer_order_set_code(line_items: Iterable[IncomingLineItem]) -> str | None:
    """Derive the set lock for an order from its product titles.

    Returns a set code only if every line item belongs to the same known set.
    An empty order, an unknown line, or lines from different sets give ``None``
    (the streamer then chooses the set manually).
    """
    found: set[str] = set()
    for item in line_items:
        title = _normalise_title(item.title)
        matches = {code for keyword, code in _SET_KEYWORDS if keyword in title}
        if len(matches) != 1:  # unknown title, or ambiguous
            return None
        found |= matches
    return found.pop() if len(found) == 1 else None


# --- Picklist (FR-015) ---------------------------------------------------------


def build_picklist_groups(
    shipment_cards: Sequence[CardItem],
    bag_contents: Mapping[int, Sequence[CardItem]],
) -> list[PicklistGroup]:
    """Group a shipment's cards by bag, ordered by InventarID.

    A bag is taken whole when the shipment holds every card in it that has not
    already been shipped; otherwise the cards are listed individually.
    Inconsistent input raises ``ValidationError`` rather than giving a wrong list.
    """
    by_bag: dict[int, list[CardItem]] = {}
    for card in shipment_cards:
        by_bag.setdefault(card.inventar_id, []).append(card)

    groups: list[PicklistGroup] = []
    for inventar_id in sorted(by_bag):
        if inventar_id not in bag_contents:
            raise ValidationError(f"Contents of bag {inventar_id} are missing")
        contents = bag_contents[inventar_id]
        in_bag = {card.unik_kort_id for card in contents}
        picked = sorted(by_bag[inventar_id], key=lambda c: str(c.unik_kort_id))
        if any(card.unik_kort_id not in in_bag for card in picked):
            raise ValidationError(f"A shipment card is not in bag {inventar_id}")

        remaining = {c.unik_kort_id for c in contents if c.status is not CardStatus.SHIPPED}
        whole = remaining == {card.unik_kort_id for card in picked}
        instruction = (
            f"Tag hele pose #{inventar_id}" if whole
            else f"Tag {len(picked)} kort fra pose #{inventar_id}"
        )
        groups.append(PicklistGroup(inventar_id, whole, instruction, tuple(picked)))
    return groups


# --- Request & shipment state guards (FR-014, data-model §5) -------------------

_CANCELLABLE = frozenset({CardStatus.PENDING_SHIPMENT, CardStatus.LOCKED_IN_TRADE})

_SHIPMENT_TRANSITIONS = frozenset({
    (ShipmentStatus.REQUESTED, ShipmentStatus.PICKING),
    (ShipmentStatus.PICKING, ShipmentStatus.SHIPPED),
    (ShipmentStatus.REQUESTED, ShipmentStatus.CANCELLED),
    (ShipmentStatus.PICKING, ShipmentStatus.CANCELLED),
})


def assert_card_requestable(card: CardItem) -> None:
    """Only ``IN_VAULT`` cards may get a new request (409 otherwise)."""
    if card.status is not CardStatus.IN_VAULT:
        raise ConflictError(f"Card {card.unik_kort_id} is {card.status.value}, not IN_VAULT")


def assert_card_cancellable(card: CardItem) -> None:
    """Only pending shipments and trade locks can be cancelled (409 otherwise)."""
    if card.status not in _CANCELLABLE:
        raise ConflictError(f"Card {card.unik_kort_id} is {card.status.value} and cannot be cancelled")


def assert_shipment_transition(current: ShipmentStatus, target: ShipmentStatus) -> None:
    """REQUESTED -> PICKING -> SHIPPED, or -> CANCELLED before shipping (409 otherwise)."""
    if (current, target) not in _SHIPMENT_TRANSITIONS:
        raise ConflictError(f"Shipment cannot go from {current.value} to {target.value}")
