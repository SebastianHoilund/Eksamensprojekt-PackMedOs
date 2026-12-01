"""Pure business rules (stdlib only)."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable

from vault.domain.errors import ValidationError
from vault.domain.models import IncomingLineItem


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
