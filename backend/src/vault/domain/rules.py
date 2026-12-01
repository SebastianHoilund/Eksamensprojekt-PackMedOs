"""Pure business rules (stdlib only)."""

from __future__ import annotations

import unicodedata

from vault.domain.errors import ValidationError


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
