"""Read-only lookups over bags and cards: customer portfolio (US7) and bag/card
search (US4); the vault overview and settings (US5) are added here by their own tasks.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any, Protocol

from vault.domain.errors import NotFoundError
from vault.domain.models import BagDetail, BagStatus, CardStatus, CardWithDetails, UserPortfolio


class CardSearchStore(Protocol):
    def get_user_portfolio_cards(self, conn: Any, user_id: int) -> UserPortfolio | None: ...

    def search_cards(
        self,
        conn: Any,
        *,
        customer: str | None = None,
        inventar_id: int | None = None,
        bag_status: BagStatus | None = None,
        card_status: CardStatus | None = None,
        donated: bool | None = None,
    ) -> list[CardWithDetails]: ...


class BagDetailStore(Protocol):
    def get_bag_detail(
        self,
        conn: Any,
        inventar_id: int,
        *,
        card_status: CardStatus | None = None,
        donated: bool | None = None,
    ) -> BagDetail | None: ...


TransactionFactory = Callable[[], AbstractContextManager[Any]]


class SearchOverviewService:
    def __init__(
        self,
        cards: CardSearchStore,
        transaction: TransactionFactory,
        *,
        bags: BagDetailStore,
    ) -> None:
        self._cards = cards
        self._bags = bags
        self._transaction = transaction

    def get_user_portfolio(self, user_id: int) -> UserPortfolio:
        """The user's ``IN_VAULT`` cards and ``SHIPPED`` history (FR-017).

        Authorisation (own data or ADMIN) is enforced by the route before this runs.
        Raises ``NotFoundError`` for an unknown user.
        """
        with self._transaction() as conn:
            portfolio = self._cards.get_user_portfolio_cards(conn, user_id)
        if portfolio is None:
            raise NotFoundError(f"User {user_id} not found")
        return portfolio

    def get_bag_detail(
        self,
        inventar_id: int,
        *,
        card_status: CardStatus | None = None,
        donated: bool | None = None,
    ) -> BagDetail:
        """Bag lookup by InventarID / QR scan (FR-011): status, original order and
        every card with its current owner, optionally narrowed (FR-012).

        Raises ``NotFoundError`` for an unknown bag.
        """
        with self._transaction() as conn:
            detail = self._bags.get_bag_detail(
                conn, inventar_id, card_status=card_status, donated=donated
            )
        if detail is None:
            raise NotFoundError(f"Bag {inventar_id} not found")
        return detail

    def search_cards(
        self,
        *,
        customer: str | None = None,
        inventar_id: int | None = None,
        bag_status: BagStatus | None = None,
        card_status: CardStatus | None = None,
        donated: bool | None = None,
    ) -> list[CardWithDetails]:
        """Cards matching every given filter (FR-011, FR-012).

        A customer search returns only cards that customer currently owns, each
        with its InventarID. No match is an empty list, never an error.
        """
        with self._transaction() as conn:
            return self._cards.search_cards(
                conn,
                customer=customer,
                inventar_id=inventar_id,
                bag_status=bag_status,
                card_status=card_status,
                donated=donated,
            )
