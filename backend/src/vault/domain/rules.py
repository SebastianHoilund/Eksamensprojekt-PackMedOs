"""Pure business rules (stdlib only)."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import ALL_SETS, IncomingLineItem

PRICE_CACHE_TTL_SECONDS = 1800
DEFAULT_BULK_THRESHOLD_DKK = Decimal("10.00")
DEFAULT_EUR_TO_DKK_RATE = Decimal("7.46")
_TWO_PLACES = Decimal("0.01")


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


# --- US3: Decimal bulk/hit, 30-min price cache TTL & set-lock rules ----------


def _require_decimal(value: object, name: str, *, allow_zero: bool = True) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal) or not value.is_finite():
        raise ValidationError(f"{name} must be a finite Decimal")
    if allow_zero:
        if value < Decimal("0"):
            raise ValidationError(f"{name} must be >= 0")
    elif value <= Decimal("0"):
        raise ValidationError(f"{name} must be > 0")
    return value


def _require_aware_datetime(value: object, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError(f"{name} must be a timezone-aware datetime")
    return value


def classify_is_hit(
    price_dkk: Decimal | None,
    threshold_dkk: Decimal = DEFAULT_BULK_THRESHOLD_DKK,
    *,
    is_hit_override: bool | None = None,
) -> bool:
    """Classify a card as hit (``True``) or bulk (``False``) using exact ``Decimal``s.

    * ``price_dkk`` (when not ``None``) and ``threshold_dkk`` must be finite,
      non-negative ``Decimal`` instances (never ``float`` or ``bool``).
    * An explicit boolean ``is_hit_override`` wins over price comparison.
    * ``price_dkk is None`` without an override defaults to bulk (``False``).
    """
    _require_decimal(threshold_dkk, "threshold_dkk", allow_zero=True)
    if price_dkk is not None:
        _require_decimal(price_dkk, "price_dkk", allow_zero=True)
    if is_hit_override is not None:
        if not isinstance(is_hit_override, bool):
            raise ValidationError("is_hit_override must be a boolean")
        return is_hit_override
    if price_dkk is None:
        return False
    return price_dkk >= threshold_dkk


def is_price_cache_fresh(
    price_updated_at: datetime | None,
    now: datetime | None = None,
    *,
    ttl_seconds: int = PRICE_CACHE_TTL_SECONDS,
) -> bool:
    """Return ``True`` iff ``price_updated_at`` is within ``ttl_seconds`` of ``now``."""
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise ValidationError("ttl_seconds must be a positive integer")
    current = datetime.now(timezone.utc) if now is None else now
    _require_aware_datetime(current, "now")
    if price_updated_at is None:
        return False
    _require_aware_datetime(price_updated_at, "price_updated_at")
    return (current - price_updated_at) <= timedelta(seconds=ttl_seconds)


def convert_eur_to_dkk(
    eur_amount: Decimal,
    rate: Decimal = DEFAULT_EUR_TO_DKK_RATE,
) -> Decimal:
    """Convert EUR to DKK using exact ``Decimal`` arithmetic and ``ROUND_HALF_UP``."""
    eur = _require_decimal(eur_amount, "eur_amount", allow_zero=True)
    fx = _require_decimal(rate, "rate", allow_zero=False)
    return (eur * fx).quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def resolve_active_set_code(
    order_set_code: str | None,
    override_set_code: str | None = None,
) -> str:
    """Determine the active set lock from an order's ``set_code`` and optional override."""
    if override_set_code is not None:
        cleaned = sanitize_text(override_set_code)
        if not cleaned:
            raise ValidationError("Active set code must not be blank")
        return ALL_SETS if cleaned.casefold() == ALL_SETS.casefold() else cleaned

    if order_set_code is None:
        return ALL_SETS
    cleaned_order = sanitize_text(order_set_code)
    if not cleaned_order or cleaned_order.casefold() == ALL_SETS.casefold():
        return ALL_SETS
    return cleaned_order


def enforce_set_lock(
    card_set_code: str,
    active_set_code: str,
    *,
    enforce: bool = True,
) -> None:
    """Raise ``ConflictError`` if ``card_set_code`` violates ``active_set_code``."""
    if not isinstance(enforce, bool):
        raise ValidationError("enforce must be a boolean")
    card_clean = sanitize_text(card_set_code)
    active_clean = sanitize_text(active_set_code)
    if not card_clean or not active_clean:
        raise ValidationError("Set codes must not be blank")
    if not enforce or active_clean.casefold() == ALL_SETS.casefold():
        return
    if card_clean != active_clean:
        raise ConflictError(
            f"Card set '{card_clean}' does not match active set lock '{active_clean}'"
        )
