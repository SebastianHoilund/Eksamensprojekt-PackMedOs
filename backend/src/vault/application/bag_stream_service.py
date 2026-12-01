"""Inventory-bag use cases: create bags on orders and build Zebra QR labels.

The label is a plain QR code of the InventarID (so a scan gives exactly the id
to look the bag up with), drawn as an inline SVG by the pure-Python ``segno``
library. Label size is fixed at 50.8 x 38.1 mm; the browser prints it with an
``@page`` rule (research.md R7).
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any, Protocol

import segno

from vault.domain.errors import NotFoundError
from vault.domain.models import BagStatus, BagWithOrder

LABEL_WIDTH_MM = 50.8
LABEL_HEIGHT_MM = 38.1
QR_ERROR_LEVEL = "m"  # ~15 % recovery: robust on thermal prints at this small size
QR_QUIET_ZONE_MODULES = 2


class BagStore(Protocol):
    def create_bag(self, conn: Any, order_id: int) -> BagWithOrder | None: ...
    def list_bags(self, conn: Any, status: BagStatus | None = None) -> list[BagWithOrder]: ...
    def get_bag_summary(self, conn: Any, inventar_id: int) -> BagWithOrder | None: ...


TransactionFactory = Callable[[], AbstractContextManager[Any]]


@dataclass(frozen=True)
class BagLabel:
    inventar_id: int
    original_order_id: int
    shopify_order_number: int
    width_mm: float
    height_mm: float
    qr_svg: str


def build_qr_svg(inventar_id: int) -> str:
    """Inline SVG QR code whose payload is the decimal InventarID.

    No fixed width/height (only a viewBox), so the page scales it to the label.
    """
    qr = segno.make_qr(str(inventar_id), error=QR_ERROR_LEVEL)
    return qr.svg_inline(border=QR_QUIET_ZONE_MODULES, omitsize=True, dark="#000", light="#fff")


class BagStreamService:
    def __init__(self, bags: BagStore, transaction: TransactionFactory) -> None:
        self._bags = bags
        self._transaction = transaction

    def create_bag(self, order_id: int) -> BagWithOrder:
        with self._transaction() as conn:
            created = self._bags.create_bag(conn, order_id)
        if created is None:
            raise NotFoundError(f"Order {order_id} not found")
        return created

    def list_bags(self, status: BagStatus | None = None) -> list[BagWithOrder]:
        with self._transaction() as conn:
            return self._bags.list_bags(conn, status)

    def get_label(self, inventar_id: int) -> BagLabel:
        with self._transaction() as conn:
            summary = self._bags.get_bag_summary(conn, inventar_id)
        if summary is None:
            raise NotFoundError(f"Bag {inventar_id} not found")
        return BagLabel(
            inventar_id=summary.bag.inventar_id,
            original_order_id=summary.bag.original_order_id,
            shopify_order_number=summary.shopify_order_number,
            width_mm=LABEL_WIDTH_MM,
            height_mm=LABEL_HEIGHT_MM,
            qr_svg=build_qr_svg(summary.bag.inventar_id),
        )
