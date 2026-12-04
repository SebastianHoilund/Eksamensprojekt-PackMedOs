"""Lookups over bags and cards — customer portfolio (US7), bag/card search (US4),
the graph-free vault overview (US5) — and the persisted vault thresholds (US5).
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from vault.domain.errors import NotFoundError, ValidationError
from vault.domain.models import (
    BagDetail,
    BagStatus,
    CardHistory,
    CardStatus,
    CardWithDetails,
    SystemSettings,
    User,
    UserPortfolio,
    UserRole,
    VaultOverview,
)
from vault.domain.rules import validate_aging_days, validate_bulk_threshold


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

    def get_vault_overview_metrics(self, conn: Any, *, older_than_days: int) -> VaultOverview: ...

    def get_card_history(self, conn: Any, unik_kort_id: UUID) -> CardHistory | None: ...


class UserDirectory(Protocol):
    def list_users(
        self, *, q: str | None = None, role: UserRole | None = None, conn: Any = None
    ) -> list[User]: ...


class SettingsStore(Protocol):
    def get_settings(self, conn: Any, *, for_update: bool = False) -> SystemSettings: ...

    def update_settings(
        self,
        conn: Any,
        *,
        bulk_threshold_dkk: Decimal | None = None,
        vault_aging_days: int | None = None,
    ) -> SystemSettings: ...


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
        settings: SettingsStore,
        users: UserDirectory | None = None,
    ) -> None:
        self._cards = cards
        self._bags = bags
        self._settings = settings
        self._users = users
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

    def get_card_history(self, unik_kort_id: UUID) -> CardHistory:
        """Every ownership event of one card, oldest first (Phase 13, US4).

        Raises ``NotFoundError`` for an unknown card.
        """
        with self._transaction() as conn:
            history = self._cards.get_card_history(conn, unik_kort_id)
        if history is None:
            raise NotFoundError(f"Card {unik_kort_id} not found")
        return history

    def list_users(self, *, q: str | None = None, role: UserRole | None = None) -> list[User]:
        """Searchable user list for the request UI's customer picker (Phase 13, D4).

        Authorisation (ADMIN) is enforced by the route.
        """
        if self._users is None:
            raise RuntimeError("UserRepository is not wired on SearchOverviewService")
        with self._transaction() as conn:
            return self._users.list_users(q=q, role=role, conn=conn)

    # -- US5: vault overview & persisted thresholds ------------------------------

    def get_vault_overview(self, *, older_than_days: int | None = None) -> VaultOverview:
        """Key figures plus ``IN_VAULT`` cards older than the aging threshold (FR-013).

        ``older_than_days`` overrides the persisted ``vault_aging_days`` for this
        view only; the stored default is never changed here.
        """
        if older_than_days is not None:
            validate_aging_days(older_than_days)
        with self._transaction() as conn:
            days = (
                older_than_days
                if older_than_days is not None
                else self._settings.get_settings(conn).vault_aging_days
            )
            return self._cards.get_vault_overview_metrics(conn, older_than_days=days)

    def get_settings(self) -> SystemSettings:
        with self._transaction() as conn:
            return self._settings.get_settings(conn)

    def update_settings(
        self,
        *,
        bulk_threshold_dkk: Decimal | None = None,
        vault_aging_days: int | None = None,
    ) -> SystemSettings:
        """Persist new global thresholds (FR-013); omitted fields keep their value.

        Raises ``ValidationError`` if neither field is given or a value is out of range.
        """
        if bulk_threshold_dkk is None and vault_aging_days is None:
            raise ValidationError("Provide bulk_threshold_dkk and/or vault_aging_days")
        threshold = (
            validate_bulk_threshold(bulk_threshold_dkk) if bulk_threshold_dkk is not None else None
        )
        days = validate_aging_days(vault_aging_days) if vault_aging_days is not None else None
        with self._transaction() as conn:
            return self._settings.update_settings(
                conn, bulk_threshold_dkk=threshold, vault_aging_days=days
            )
