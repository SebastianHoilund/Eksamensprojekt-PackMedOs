"""``OrderSourcePort`` over HTTP against the (simulated) Shopify Admin REST API.

Any failure to obtain a usable answer - timeout, connection error, non-2xx
status or an unreadable body - becomes ``UpstreamUnavailableError`` (HTTP 502
upstream of here); there is deliberately no manual-order fallback (NFR-08).
"""

from __future__ import annotations

import logging
from datetime import datetime

import httpx

from vault.domain.errors import UpstreamUnavailableError
from vault.domain.models import IncomingLineItem, IncomingOrder

log = logging.getLogger(__name__)

ORDERS_PATH = "/admin/api/2024-10/orders.json"
DEFAULT_TIMEOUT_SECONDS = 3.0


class ShopifyHttpAdapter:
    def __init__(
        self,
        base_url: str,
        *,
        access_token: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._headers = {"Accept": "application/json"}
        if access_token:
            self._headers["X-Shopify-Access-Token"] = access_token
        self._client = client  # injectable for tests

    def fetch_orders(self) -> list[IncomingOrder]:
        url = f"{self._base_url}{ORDERS_PATH}"
        try:
            if self._client is not None:
                response = self._client.get(url, headers=self._headers, timeout=self._timeout)
            else:
                response = httpx.get(url, headers=self._headers, timeout=self._timeout)
            response.raise_for_status()
            payload = response.json()
        except httpx.TimeoutException as exc:
            log.warning("Order source timed out after %.1fs", self._timeout)
            raise UpstreamUnavailableError("Order source timed out") from exc
        except httpx.HTTPStatusError as exc:
            log.warning("Order source answered HTTP %s", exc.response.status_code)
            raise UpstreamUnavailableError(
                f"Order source answered HTTP {exc.response.status_code}"
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:  # connection errors, invalid JSON
            log.warning("Order source unreachable: %s", exc)
            raise UpstreamUnavailableError("Order source unreachable") from exc

        try:
            return [_to_incoming(raw) for raw in payload["orders"]]
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            log.warning("Order source returned an unexpected payload: %r", exc)
            raise UpstreamUnavailableError("Order source returned an invalid payload") from exc


def _to_incoming(raw: dict) -> IncomingOrder:
    customer = raw["customer"]
    twitch = next(
        (a.get("value") for a in raw.get("note_attributes") or [] if a.get("name") == "twitch_name"),
        None,
    )
    return IncomingOrder(
        shopify_order_id=int(raw["id"]),
        shopify_order_number=int(raw["order_number"]),
        created_at=datetime.fromisoformat(raw["created_at"].replace("Z", "+00:00")),
        first_name=str(customer["first_name"]),
        last_name=str(customer["last_name"]),
        email=str(customer["email"]),
        twitch_name=str(twitch).strip() if twitch and str(twitch).strip() else None,
        line_items=tuple(
            IncomingLineItem(title=str(li["title"]), quantity=int(li["quantity"]))
            for li in raw["line_items"]
        ),
    )
