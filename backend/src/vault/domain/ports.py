"""Ports to external systems (pure stdlib ``Protocol``s).

Adapters live in ``vault.persistence.adapters`` and implement these
structurally; the domain never imports them.
See specs/001-digital-card-vault/contracts/external-integrations.md.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol, runtime_checkable

from vault.domain.models import IncomingOrder


@runtime_checkable
class OrderSourcePort(Protocol):
    def fetch_orders(self) -> list[IncomingOrder]:
        """Return all orders from the webshop.

        Raises ``UpstreamUnavailableError`` on timeout (> 3.0 s) or HTTP 5xx.
        """
        ...


@runtime_checkable
class CardPricingPort(Protocol):
    def fetch_price_dkk(self, univ_kort_id: str, variant: str) -> Decimal | None:
        """Return the current market price in DKK, or ``None`` if unknown.

        Raises ``UpstreamUnavailableError`` on timeout (> 2.5 s), HTTP 429 or 5xx.
        """
        ...
