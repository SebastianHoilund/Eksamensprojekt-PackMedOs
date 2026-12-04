"""Order import endpoints (ADMIN only): sync, webhook, list, get."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vault.application.order_sync_service import OrderDetails, OrderSyncService
from vault.domain.models import IncomingLineItem, IncomingOrder
from vault.presentation.dependencies import AdminPrincipal, get_order_service
from vault.presentation.schemas import (
    ErrorResponse,
    OrderItemSummary,
    OrderResponse,
    ShopifyOrderPayload,
    SyncResponse,
    UserSummary,
)

router = APIRouter(tags=["Orders"])

OrderService = Annotated[OrderSyncService, Depends(get_order_service)]
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


def to_response(details: OrderDetails) -> OrderResponse:
    order = details.order
    return OrderResponse(
        order_id=order.order_id,
        shopify_order_id=order.shopify_order_id,
        shopify_order_number=order.shopify_order_number,
        pack_count=order.pack_count,
        line_summary=order.line_summary,
        set_code=order.set_code,
        created_at=order.created_at,
        customer=UserSummary.model_validate(details.customer),
        bag_ids=list(details.bag_ids),
        items=[
            OrderItemSummary(
                order_item_id=i.order_item_id,
                product_title=i.product_title,
                pack_count=i.pack_count,
                set_code=i.set_code,
            )
            for i in details.items
        ],
    )


def _to_incoming(payload: ShopifyOrderPayload) -> IncomingOrder:
    twitch = next(
        (a.value.strip() for a in payload.note_attributes
         if a.name == "twitch_name" and a.value and a.value.strip()),
        None,
    )
    return IncomingOrder(
        shopify_order_id=payload.id,
        shopify_order_number=payload.order_number,
        created_at=payload.created_at,
        first_name=payload.customer.first_name,
        last_name=payload.customer.last_name,
        email=payload.customer.email,
        twitch_name=twitch,
        line_items=tuple(IncomingLineItem(i.title, i.quantity) for i in payload.line_items),
    )


@router.post("/orders/sync", response_model=SyncResponse,
             responses={**_ERRORS, 502: {"model": ErrorResponse}},
             summary="Synkronisér ordrer idempotent fra simuleret Shopify-API (ADMIN)")
def sync_orders(_: AdminPrincipal, service: OrderService) -> SyncResponse:
    result = service.sync_orders()
    return SyncResponse(
        synced_orders=result.synced_orders,
        skipped_existing=result.skipped_existing,
        orders=[to_response(d) for d in result.orders],
    )


@router.post("/webhooks/shopify/orders", response_model=OrderResponse,
             responses={**_ERRORS, 422: {"model": ErrorResponse}},
             summary="Valgfri webhook-modtager for én Shopify-ordre")
def receive_order_webhook(payload: ShopifyOrderPayload, _: AdminPrincipal,
                          service: OrderService) -> OrderResponse:
    return to_response(service.ingest_webhook_order(_to_incoming(payload)))


@router.get("/orders", response_model=list[OrderResponse], responses=_ERRORS,
            summary="List importerede ordrer (ADMIN)")
def list_orders(_: AdminPrincipal, service: OrderService) -> list[OrderResponse]:
    return [to_response(d) for d in service.list_orders()]


@router.get("/orders/{order_id}", response_model=OrderResponse,
            responses={**_ERRORS, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
            summary="Hent én ordre inkl. oprettede poser (ADMIN)")
def get_order(order_id: int, _: AdminPrincipal, service: OrderService) -> OrderResponse:
    return to_response(service.get_order(order_id))
