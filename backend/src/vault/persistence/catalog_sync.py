"""Full-set Pokémon TCG catalog loader & offline JSON snapshot generator.

Populates ``card_catalog`` with 100% of cards from the 5 sets used in the
demo/Shopify mock (``sv3pt5``, ``sv7``, ``sv8``, ``sv6``, ``sv4pt5``) from the
bundled offline snapshot ``data/catalog_sets.json`` so the Streamer card grid
has complete set coverage even without internet access.

Usage:
    # Load bundled snapshot into PostgreSQL:
    python -m vault.persistence.catalog_sync

    # Refresh the bundled snapshot from the official PokemonTCG/pokemon-tcg-data dataset:
    python -m vault.persistence.catalog_sync --fetch
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import psycopg

# The 29 active PackMedOs booster-pack sets (https://www.packmedos.dk/booster-packs, T092).
ACTIVE_PACKMEDOS_SETS: tuple[str, ...] = (
    "sv3pt5",    # 151
    "swsh12pt5", # Crown Zenith
    "zsv10pt5",  # Black Bolt
    "me2pt5",    # Ascended Heroes
    "swsh9",     # Brilliant Stars
    "rsv10pt5",  # White Flare
    "sv8pt5",    # Prismatic Evolutions
    "pgo",       # Pokémon GO
    "swsh6",     # Chilling Reign
    "swsh12",    # Silver Tempest
    "me55",      # 30th Celebration
    "me2",       # Phantasmal Flames
    "sv2",       # Paldea Evolved
    "swsh3",     # Darkness Ablaze
    "sv10",      # Destined Rivals
    "sv6",       # Twilight Masquerade
    "sv8",       # Surging Sparks
    "sv7",       # Stellar Crown
    "sv6pt5",    # Shrouded Fable
    "sv4",       # Paradox Rift
    "sv3",       # Obsidian Flames
    "me1",       # Mega Evolution
    "me5",       # Pitch Black
    "me6",       # Delta Reign
    "sv1",       # Scarlet & Violet (Base)
    "sv9",       # Journey Together
    "me4",       # Chaos Rising
    "me3",       # Perfect Order
    "sv5",       # Temporal Forces
)

# Already-seeded non-PackMedOs sets kept in PostgreSQL with is_active = FALSE (T092).
INACTIVE_LEGACY_SETS: tuple[str, ...] = ("sv4pt5",)

SUPPORTED_SETS: tuple[str, ...] = (*ACTIVE_PACKMEDOS_SETS, *INACTIVE_LEGACY_SETS)

# Collector-number zero-padding width per set (matches schema.sql and scanner_adapter).
SET_PAD_WIDTH: dict[str, int] = {code: 3 for code in SUPPORTED_SETS}

DATA_PATH = Path(__file__).with_name("data") / "catalog_sets.json"
SETS_DATA_PATH = Path(__file__).with_name("data") / "card_sets.json"

_GITHUB_SET_URL = (
    "https://raw.githubusercontent.com/PokemonTCG/pokemon-tcg-data/"
    "master/cards/en/{set_code}.json"
)
_GITHUB_SETS_INDEX_URL = (
    "https://raw.githubusercontent.com/PokemonTCG/pokemon-tcg-data/"
    "master/sets/en.json"
)

_RARITY_TO_VARIANT: dict[str, str] = {
    "special illustration rare": "SIR",
    "illustration rare": "IR",
    "hyper rare": "HYPER",
    "ultra rare": "UR",
    "double rare": "RR",
    "ace spec rare": "ACE_SPEC",
    "shiny ultra rare": "SHINY_UR",
    "shiny rare": "SHINY",
    "rare": "HOLO",
}

# Indicative offline fallback DKK prices by rarity so Bulk (<10 DKK) vs Hit (>=10 DKK)
# behaves realistically in demo mode when live pricing API is unavailable.
_RARITY_INDICATIVE_DKK: dict[str, Decimal] = {
    "common": Decimal("1.50"),
    "uncommon": Decimal("2.50"),
    "rare": Decimal("5.00"),
    "double rare": Decimal("15.00"),
    "ace spec rare": Decimal("25.00"),
    "shiny rare": Decimal("25.00"),
    "ultra rare": Decimal("45.00"),
    "shiny ultra rare": Decimal("85.00"),
    "illustration rare": Decimal("95.00"),
    "hyper rare": Decimal("180.00"),
    "special illustration rare": Decimal("350.00"),
}


def normalize_card_number(raw_number: str, set_code: str) -> str:
    """Zero-pad purely numeric collector numbers (e.g. ``'1'`` -> ``'001'``)."""
    num = raw_number.strip()
    width = SET_PAD_WIDTH.get(set_code, 3)
    if num.isdigit() and len(num) < width:
        return num.zfill(width)
    return num


def _map_variant(rarity: str | None) -> str:
    if not rarity:
        return "NORMAL"
    return _RARITY_TO_VARIANT.get(rarity.strip().lower(), "NORMAL")


def _indicative_price(rarity: str | None) -> str:
    if not rarity:
        return "2.00"
    price = _RARITY_INDICATIVE_DKK.get(rarity.strip().lower(), Decimal("2.00"))
    return f"{price:.2f}"


def normalize_tcg_set(raw: dict[str, Any]) -> dict[str, Any]:
    """Convert one ``PokemonTCG/pokemon-tcg-data`` ``sets/en.json`` object into ``card_sets`` shape."""
    raw_total = raw.get("printedTotal")
    if raw_total is None:
        raw_total = raw.get("total")
    printed_total = int(raw_total) if raw_total is not None else 0
    return {
        "set_code": str(raw["id"]).strip(),
        "name": str(raw["name"]).strip(),
        "series": str(raw.get("series") or "").strip(),
        "printed_total": printed_total,
    }


def fetch_upstream_sets_index(url: str = _GITHUB_SETS_INDEX_URL) -> list[dict[str, Any]]:
    """Download and normalise all set entries from ``PokemonTCG/pokemon-tcg-data`` ``sets/en.json``."""
    req = urllib.request.Request(url, headers={"User-Agent": "PackMedOs-CatalogSync/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_sets: list[dict[str, Any]] = json.loads(resp.read().decode("utf-8"))
    return [normalize_tcg_set(s) for s in raw_sets if s.get("id") and s.get("name")]


def fetch_card_sets_to_snapshot(
    sets: tuple[str, ...] = SUPPORTED_SETS,
    output_path: Path = SETS_DATA_PATH,
    *,
    active_sets: tuple[str, ...] = ACTIVE_PACKMEDOS_SETS,
) -> list[dict[str, Any]]:
    """Fetch ``sets/en.json``, filter to ``sets``, attach ``is_active``, and write ``output_path``."""
    wanted = set(sets)
    active = set(active_sets)
    upstream = fetch_upstream_sets_index()
    selected = sorted(
        (
            {**entry, "is_active": entry["set_code"] in active}
            for entry in upstream
            if entry["set_code"] in wanted
        ),
        key=lambda e: e["set_code"],
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(selected, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return selected


def load_bundled_sets(
    conn: psycopg.Connection,
    *,
    sets_path: Path = SETS_DATA_PATH,
    reset_active: bool = False,
) -> int:
    """Upsert set metadata from ``sets_path`` into ``card_sets``.

    By default (``reset_active=False``), an existing row's ``is_active`` flag is
    preserved so admin assortment toggles survive restarts.
    """
    if not sets_path.is_file():
        return 0

    entries: list[dict[str, Any]] = json.loads(sets_path.read_text(encoding="utf-8"))
    if not entries:
        return 0

    inactive_defaults = set(INACTIVE_LEGACY_SETS)
    rows = [
        (
            str(e["set_code"]).strip(),
            str(e["name"]).strip(),
            str(e.get("series") or "").strip(),
            int(e.get("printed_total") or 0),
            bool(e.get("is_active", str(e["set_code"]).strip() not in inactive_defaults)),
        )
        for e in entries
    ]
    active_update = ", is_active = EXCLUDED.is_active" if reset_active else ""
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO card_sets (set_code, name, series, printed_total, is_active) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (set_code) DO UPDATE "
            "SET name = EXCLUDED.name, "
            "    series = EXCLUDED.series, "
            f"    printed_total = EXCLUDED.printed_total{active_update}",
            rows,
        )
    return len(rows)


def normalize_tcg_card(raw: dict[str, Any], set_code: str) -> dict[str, Any]:
    """Convert one ``PokemonTCG/pokemon-tcg-data`` card object into our catalog shape."""
    card_number = normalize_card_number(str(raw["number"]), set_code)
    univ_kort_id = f"{set_code}-{card_number}"
    images = raw.get("images") or {}
    image_url = images.get("small") or images.get("large")
    rarity = raw.get("rarity")
    return {
        "univ_kort_id": univ_kort_id,
        "name": str(raw["name"]).strip(),
        "set_code": set_code,
        "card_number": card_number,
        "variant": _map_variant(rarity),
        "image_url": image_url,
        "cached_price": _indicative_price(rarity),
    }


def fetch_upstream_set_cards(
    set_code: str,
    *,
    url_template: str = _GITHUB_SET_URL,
) -> list[dict[str, Any]]:
    """Download and normalise all cards for one set from ``PokemonTCG/pokemon-tcg-data``."""
    url = url_template.format(set_code=set_code)
    req = urllib.request.Request(url, headers={"User-Agent": "PackMedOs-CatalogSync/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_cards: list[dict[str, Any]] = json.loads(resp.read().decode("utf-8"))

    cards: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for raw in raw_cards:
        if not raw.get("number") or not raw.get("name"):
            continue
        entry = normalize_tcg_card(raw, set_code)
        uid = entry["univ_kort_id"]
        if uid in seen_ids:
            continue
        seen_ids.add(uid)
        cards.append(entry)
    return cards


def fetch_sets_to_snapshot(
    sets: tuple[str, ...] = SUPPORTED_SETS,
    output_path: Path = DATA_PATH,
) -> dict[str, int]:
    """Download 100% of cards for ``sets`` and write ``output_path``."""
    all_cards: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    seen_ids: set[str] = set()

    for set_code in sets:
        set_cards = fetch_upstream_set_cards(set_code)
        set_count = 0
        for entry in set_cards:
            uid = entry["univ_kort_id"]
            if uid in seen_ids:
                continue
            seen_ids.add(uid)
            all_cards.append(entry)
            set_count += 1
        counts[set_code] = set_count

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(all_cards, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return counts


def load_bundled_catalog(
    conn: psycopg.Connection,
    *,
    data_path: Path = DATA_PATH,
    mark_fresh: bool = True,
) -> int:
    """Upsert all cards from the bundled JSON snapshot into ``card_catalog``.

    Uses ``ON CONFLICT (univ_kort_id) DO NOTHING`` so existing baseline seed
    rows (and their curated demo prices) are preserved while adding all
    remaining cards from every supported set.
    """
    if not data_path.is_file():
        return 0

    entries: list[dict[str, Any]] = json.loads(data_path.read_text(encoding="utf-8"))
    if not entries:
        return 0

    now = datetime.now(timezone.utc) if mark_fresh else None
    rows = [
        (
            e["univ_kort_id"],
            e["name"],
            e["set_code"],
            e["card_number"],
            e.get("variant", "NORMAL"),
            e.get("image_url"),
            Decimal(str(e["cached_price"])) if e.get("cached_price") is not None else None,
            now,
        )
        for e in entries
    ]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO card_catalog "
            "  (univ_kort_id, name, set_code, card_number, variant, "
            "   image_url, cached_price, price_updated_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (univ_kort_id) DO NOTHING",
            rows,
        )
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load or fetch full-set Pokemon TCG catalog into card_catalog."
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Download fresh JSON snapshot from PokemonTCG/pokemon-tcg-data before exit.",
    )
    args = parser.parse_args()

    if args.fetch:
        fetched_sets = fetch_card_sets_to_snapshot()
        counts = fetch_sets_to_snapshot()
        total = sum(counts.values())
        print(
            f"Fetched {len(fetched_sets)} sets into {SETS_DATA_PATH} and "
            f"{total} cards into {DATA_PATH}: {counts}"
        )
        return

    from vault.config import load_config
    from vault.persistence.db import init_database, transaction

    cfg = load_config()
    pool = init_database(cfg)
    try:
        with transaction(pool) as conn:
            sets_loaded = load_bundled_sets(conn)
            loaded = load_bundled_catalog(conn)
    finally:
        pool.close()
    print(
        f"Loaded {sets_loaded} sets from {SETS_DATA_PATH.name} and "
        f"{loaded} catalog cards from {DATA_PATH.name}."
    )


if __name__ == "__main__":
    main()
