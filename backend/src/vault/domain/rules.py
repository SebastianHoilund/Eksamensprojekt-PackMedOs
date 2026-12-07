"""Pure business rules (stdlib only)."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from vault.domain.errors import ConflictError, ValidationError
from vault.domain.models import (
    ALL_SETS,
    ENERGY_SET_CODE,
    CardItem,
    CardSet,
    CardStatus,
    IncomingLineItem,
    OrderLine,
    PicklistGroup,
    ShipmentStatus,
    TradeProposalStatus,
)

PRICE_CACHE_TTL_SECONDS = 1800
DEFAULT_BULK_THRESHOLD_DKK = Decimal("10.00")
DEFAULT_EUR_TO_DKK_RATE = Decimal("7.46")
DEFAULT_VAULT_AGING_DAYS = 60
# Upper bounds that keep values within their PostgreSQL columns (FR-013):
MAX_VAULT_AGING_DAYS = 36_500                       # 100 years of "liggetid"
MAX_BULK_THRESHOLD_DKK = Decimal("99999999.99")     # NUMERIC(10,2)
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


# --- Order -> set code (FR-001, FR-006, T088) --------------------------------

# Fallback used ONLY when pure unit-test callers omit ``known_sets``.
# In production ``OrderSyncService`` always passes the persisted ``card_sets`` rows.
_DEFAULT_UNIT_SETS: tuple[CardSet, ...] = (
    CardSet("sv3pt5", "151", "Scarlet & Violet", 165),
    CardSet("sv4pt5", "Paldean Fates", "Scarlet & Violet", 91),
    CardSet("sv6", "Twilight Masquerade", "Scarlet & Violet", 167),
    CardSet("sv7", "Stellar Crown", "Scarlet & Violet", 142),
    CardSet("sv8", "Surging Sparks", "Scarlet & Violet", 191),
)
MAX_SET_CODE_LENGTH = 32        # VARCHAR(32)
MAX_PRODUCT_TITLE_LENGTH = 200  # order_items.product_title VARCHAR(200)


def _tokenize_title(title: str) -> tuple[str, ...]:
    """Lower-case, strip accents and split into alphanumeric word tokens."""
    decomposed = unicodedata.normalize("NFKD", title)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    folded = stripped.casefold()
    cleaned = "".join(ch if ch.isalnum() else " " for ch in folded)
    return tuple(cleaned.split())


def _contains_phrase(haystack: tuple[str, ...], needle: tuple[str, ...]) -> bool:
    """Return ``True`` iff non-empty ``needle`` appears contiguously in ``haystack``."""
    if not needle or len(needle) > len(haystack):
        return False
    span = len(needle)
    return any(haystack[i : i + span] == needle for i in range(len(haystack) - span + 1))


def infer_line_set_code(
    title: str,
    known_sets: Iterable[CardSet] | None = None,
) -> str | None:
    """Set code of one product title against ``known_sets``; ``None`` if unknown or ambiguous."""
    if not isinstance(title, str):
        return None
    title_tokens = _tokenize_title(title)
    if not title_tokens:
        return None

    candidates = _DEFAULT_UNIT_SETS if known_sets is None else tuple(known_sets)
    if not candidates:
        return None

    matched: list[tuple[CardSet, tuple[str, ...], tuple[str, ...]]] = []
    for card_set in candidates:
        name_tokens = _tokenize_title(card_set.name)
        if name_tokens and _contains_phrase(title_tokens, name_tokens):
            matched.append((card_set, name_tokens, _tokenize_title(card_set.series)))

    if not matched:
        return None

    # Disambiguate series-prefix and sub-phrase titles:
    # 1. Drop sets whose name is a strict sub-phrase of another matched set's name.
    pruned = [
        (cs, n_tok, s_tok)
        for cs, n_tok, s_tok in matched
        if not any(
            len(n_tok) < len(other_n) and _contains_phrase(other_n, n_tok)
            for _, other_n, _ in matched
        )
    ]
    # 2. Drop base sets named identically to their series (e.g. "Scarlet & Violet" or
    #    "Mega Evolution") when a specific expansion of that series also matched.
    specific = [
        (cs, n_tok, s_tok)
        for cs, n_tok, s_tok in pruned
        if not (
            n_tok == s_tok
            and any(other_cs.set_code != cs.set_code and other_s == s_tok for other_cs, _, other_s in pruned)
        )
    ]
    codes = {cs.set_code for cs, _, _ in specific}
    return codes.pop() if len(codes) == 1 else None


def infer_order_set_code(
    line_items: Iterable[IncomingLineItem],
    known_sets: Iterable[CardSet] | None = None,
) -> str | None:
    """Derive the set lock for an order from its product titles and ``known_sets``.

    Returns a set code only if every line item belongs to the same known set.
    An empty order, an unknown line, or lines from different sets give ``None``
    (the streamer then chooses the set manually).
    """
    sets_seq = None if known_sets is None else tuple(known_sets)
    found: set[str] = set()
    for item in line_items:
        code = infer_line_set_code(item.title, known_sets=sets_seq)
        if code is None:  # unknown title, or ambiguous
            return None
        found.add(code)
    return found.pop() if len(found) == 1 else None


def parse_order_line_items(
    line_items: Iterable[IncomingLineItem],
    known_sets: Iterable[CardSet] | None = None,
) -> tuple[OrderLine, ...]:
    """One ``OrderLine`` per line item, in the order given, each with its own set code.

    Raises ``ValidationError`` for an empty order, a blank title or a
    non-positive quantity.
    """
    sets_seq = None if known_sets is None else tuple(known_sets)
    lines: list[OrderLine] = []
    for item in line_items:
        title = sanitize_text(item.title)[:MAX_PRODUCT_TITLE_LENGTH]
        if not title:
            raise ValidationError("Order line title must not be blank")
        if isinstance(item.quantity, bool) or not isinstance(item.quantity, int) or item.quantity <= 0:
            raise ValidationError(f"Order line '{title}' must have a positive quantity")
        lines.append(OrderLine(title, infer_line_set_code(title, known_sets=sets_seq), item.quantity))
    if not lines:
        raise ValidationError("Order contains no lines")
    return tuple(lines)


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
    *,
    bag_set_code: str | None = None,
) -> str:
    """Determine the active set lock.

    Precedence: explicit override, then the bag's own ``set_code``, then the
    order's ``set_code``, else ``ALL``. A blank bag set code counts as unset;
    a bag set to ``ALL`` (mystery/custom bag) locks to ``ALL``.
    """
    if override_set_code is not None:
        cleaned = sanitize_text(override_set_code)
        if not cleaned:
            raise ValidationError("Active set code must not be blank")
        return ALL_SETS if cleaned.casefold() == ALL_SETS.casefold() else cleaned

    if bag_set_code is not None:
        cleaned_bag = sanitize_text(bag_set_code)
        if cleaned_bag:
            return ALL_SETS if cleaned_bag.casefold() == ALL_SETS.casefold() else cleaned_bag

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
    """Raise ``ConflictError`` if ``card_set_code`` violates ``active_set_code``.

    Basic Energy cards (``set_code == "ENERGY"``) are allowed under every lock (D2).
    """
    if not isinstance(enforce, bool):
        raise ValidationError("enforce must be a boolean")
    card_clean = sanitize_text(card_set_code)
    active_clean = sanitize_text(active_set_code)
    if not card_clean or not active_clean:
        raise ValidationError("Set codes must not be blank")
    if not enforce or active_clean.casefold() == ALL_SETS.casefold():
        return
    if card_clean.casefold() == ENERGY_SET_CODE.casefold():
        return
    if card_clean != active_clean:
        raise ConflictError(
            f"Card set '{card_clean}' does not match active set lock '{active_clean}'"
        )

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

_TRADE_PROPOSAL_TRANSITIONS = frozenset({
    (TradeProposalStatus.PENDING, TradeProposalStatus.ACCEPTED),
    (TradeProposalStatus.PENDING, TradeProposalStatus.CANCELLED),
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


def assert_trade_proposal_transition(
    current: TradeProposalStatus, target: TradeProposalStatus
) -> None:
    """PENDING -> ACCEPTED or CANCELLED only (409 otherwise)."""
    if (current, target) not in _TRADE_PROPOSAL_TRANSITIONS:
        raise ConflictError(f"Trade proposal cannot go from {current.value} to {target.value}")


def validate_aging_days(days: int) -> int:
    """``vault_aging_days`` / ``older_than_days``: an integer in ``0..MAX_VAULT_AGING_DAYS``."""
    if isinstance(days, bool) or not isinstance(days, int):
        raise ValidationError("Aging days must be an integer")
    if not 0 <= days <= MAX_VAULT_AGING_DAYS:
        raise ValidationError(f"Aging days must be between 0 and {MAX_VAULT_AGING_DAYS}")
    return days


def validate_bulk_threshold(threshold_dkk: Decimal) -> Decimal:
    """``bulk_threshold_dkk``: a finite ``Decimal`` in ``0..MAX_BULK_THRESHOLD_DKK``,
    rounded half-up to whole øre."""
    if (
        isinstance(threshold_dkk, bool)
        or not isinstance(threshold_dkk, Decimal)
        or not threshold_dkk.is_finite()
    ):
        raise ValidationError("bulk_threshold_dkk must be a finite Decimal")
    rounded = threshold_dkk.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)
    if not Decimal("0") <= rounded <= MAX_BULK_THRESHOLD_DKK:
        raise ValidationError(
            f"bulk_threshold_dkk must be between 0 and {MAX_BULK_THRESHOLD_DKK}"
        )
    return rounded
