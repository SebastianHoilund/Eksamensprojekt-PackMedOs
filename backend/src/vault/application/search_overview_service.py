"""Read-only lookups over cards: customer portfolio now; bag/card search (US4)
and the vault overview and settings (US5) are added here by their own tasks.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any, Protocol

from vault.domain.errors import NotFoundError
from vault.domain.models import UserPortfolio


class PortfolioStore(Protocol):
    def get_user_portfolio_cards(self, conn: Any, user_id: int) -> UserPortfolio | None: ...


TransactionFactory = Callable[[], AbstractContextManager[Any]]


class SearchOverviewService:
    def __init__(self, cards: PortfolioStore, transaction: TransactionFactory) -> None:
        self._cards = cards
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
