"""Card and catalog SQL: raw parameterised queries.

Every method takes the caller's connection first, so one service call can span
several repositories inside a single transaction. The repository is stateless.
Later tasks add the catalog lookup, card registration and search queries here.
"""

from __future__ import annotations

import psycopg

from vault.domain.models import (
    BagStatus,
    CardCatalogEntry,
    CardItem,
    CardStatus,
    CardWithDetails,
    User,
    UserPortfolio,
    UserRole,
)

_USER_COLUMNS = "user_id, name, twitch_name, email, store_credit, role, created_at"

_CARD_DETAIL_SELECT = """
    SELECT c.unik_kort_id, c.univ_kort_id, c.inventar_id, c.current_owner_id,
           c.status, c.is_hit, c.created_at,
           b.status AS bag_status,
           cc.cardmarket_product_id, cc.name, cc.set_code, cc.card_number, cc.variant,
           cc.image_url, cc.cached_price, cc.price_updated_at
    FROM card_items c
    JOIN inventory_bags b ON b.inventar_id = c.inventar_id
    JOIN card_catalog cc ON cc.univ_kort_id = c.univ_kort_id
"""


def _to_user(row: dict) -> User:
    # password_hash is deliberately not selected: read models never carry it
    return User(
        user_id=row["user_id"],
        name=row["name"],
        email=row["email"],
        role=UserRole(row["role"]),
        twitch_name=row["twitch_name"],
        store_credit=row["store_credit"],
        created_at=row["created_at"],
    )


def _to_card_with_details(row: dict, owner: User) -> CardWithDetails:
    return CardWithDetails(
        card=CardItem(
            unik_kort_id=row["unik_kort_id"],
            univ_kort_id=row["univ_kort_id"],
            inventar_id=row["inventar_id"],
            current_owner_id=row["current_owner_id"],
            is_hit=row["is_hit"],
            status=CardStatus(row["status"]),
            created_at=row["created_at"],
        ),
        bag_status=BagStatus(row["bag_status"]),
        owner=owner,
        catalog=CardCatalogEntry(
            univ_kort_id=row["univ_kort_id"],
            name=row["name"],
            set_code=row["set_code"],
            card_number=row["card_number"],
            variant=row["variant"],
            cardmarket_product_id=row["cardmarket_product_id"],
            image_url=row["image_url"],
            cached_price=row["cached_price"],
            price_updated_at=row["price_updated_at"],
        ),
    )


class CatalogCardRepository:
    def get_user_portfolio_cards(
        self, conn: psycopg.Connection, user_id: int
    ) -> UserPortfolio | None:
        """The user plus their ``IN_VAULT`` cards and ``SHIPPED`` history (FR-017).

        Returns ``None`` if the user does not exist. Cards that are locked or
        pending are in neither list; cards owned by anyone else never appear.
        Both lists are newest first, ties broken by card id so the order is stable.
        """
        user_row = conn.execute(
            f"SELECT {_USER_COLUMNS} FROM users WHERE user_id = %s", (user_id,)
        ).fetchone()
        if user_row is None:
            return None
        user = _to_user(user_row)

        rows = conn.execute(
            f"{_CARD_DETAIL_SELECT} "
            "WHERE c.current_owner_id = %s AND c.status IN ('IN_VAULT', 'SHIPPED') "
            "ORDER BY c.created_at DESC, c.unik_kort_id",
            (user_id,),
        ).fetchall()

        in_vault: list[CardWithDetails] = []
        history: list[CardWithDetails] = []
        for row in rows:
            item = _to_card_with_details(row, user)
            (in_vault if item.card.status is CardStatus.IN_VAULT else history).append(item)
        return UserPortfolio(user, tuple(in_vault), tuple(history))
