"""Composition Root.

The only module that knows every layer: it loads configuration, opens the
database pool, picks the port adapters, and mounts the HTTP layer.

``create_app`` takes optional overrides so tests can inject a test pool and
stub ports; uvicorn uses the module-level ``app`` (``vault.main:app``), which
loads everything from the environment on startup.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool
from starlette.exceptions import HTTPException as StarletteHTTPException

from vault.application.auth_service import AuthService
from vault.application.bag_stream_service import BagStreamService
from vault.application.fulfillment_trade_service import FulfillmentTradeService
from vault.application.order_sync_service import OrderSyncService
from vault.application.search_overview_service import SearchOverviewService
from vault.config import Config, load_config
from vault.domain.errors import (
    BadRequestError,
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    UpstreamUnavailableError,
    ValidationError,
)
from vault.domain.ports import CardPricingPort, CatalogSourcePort, OrderSourcePort
from vault.persistence.adapters.pokemon_tcg_catalog_adapter import (
    PokemonTcgCatalogAdapter,
)
from vault.persistence.adapters.pricing_adapter import PokemonTcgPricingAdapter
from vault.persistence.adapters.shopify_adapter import ShopifyHttpAdapter
from vault.persistence.db import init_database, transaction
from vault.persistence.repositories.catalog_card_repo import CatalogCardRepository
from vault.persistence.repositories.config_repo import SystemConfigRepository
from vault.persistence.repositories.order_bag_repo import OrderRepository
from vault.persistence.repositories.shipment_repo import ShipmentRepository
from vault.persistence.repositories.user_repo import UserRepository
from vault.presentation.routes import auth as auth_routes
from vault.presentation.routes import bags as bag_routes
from vault.presentation.routes import cards as card_routes
from vault.presentation.routes import orders as order_routes
from vault.presentation.routes import stream as stream_routes
from vault.presentation.routes import requests_trades as request_routes
from vault.presentation.routes import shipments as shipment_routes
from vault.presentation.routes import users as user_routes
from vault.presentation.routes import vault_settings as vault_settings_routes
from vault.presentation.schemas import ErrorResponse, HealthResponse

log = logging.getLogger(__name__)

API_PREFIX = "/api/v1"

# The browser UI (frontend container) is the only cross-origin caller.
CORS_ORIGINS = ["http://localhost:8080", "http://127.0.0.1:8080"]

# Domain exception -> (HTTP status, error code). Order matters: first match wins.
_DOMAIN_ERROR_MAP: list[tuple[type[DomainError], int, str]] = [
    (NotFoundError, 404, "NOT_FOUND"),
    (ConflictError, 409, "CONFLICT"),
    (UnauthorizedError, 401, "UNAUTHORIZED"),
    (ForbiddenError, 403, "FORBIDDEN"),
    (ValidationError, 422, "VALIDATION_ERROR"),
    (BadRequestError, 400, "BAD_REQUEST"),
    (UpstreamUnavailableError, 502, "UPSTREAM_UNAVAILABLE"),
]


def _error(status: int, code: str, message: str, details: dict | None = None,
           headers: dict[str, str] | None = None) -> JSONResponse:
    body = ErrorResponse.of(code, message, details).model_dump(mode="json")
    return JSONResponse(status_code=status, content=body, headers=headers)


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        for exc_type, status, code in _DOMAIN_ERROR_MAP:
            if isinstance(exc, exc_type):
                headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
                return _error(status, code, exc.message or HTTPStatus(status).phrase,
                              headers=headers)
        log.error("Unmapped domain error: %r", exc)
        return _error(400, "BAD_REQUEST", exc.message or "Bad request")

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {"loc": list(err.get("loc", ())), "msg": err.get("msg", ""), "type": err.get("type", "")}
            for err in exc.errors()
        ]
        return _error(422, "VALIDATION_ERROR", "Request validation failed", {"errors": errors})

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = HTTPStatus(exc.status_code).name if exc.status_code in HTTPStatus._value2member_map_ else "HTTP_ERROR"
        message = exc.detail if isinstance(exc.detail, str) else HTTPStatus(exc.status_code).phrase
        return _error(exc.status_code, code, message, headers=getattr(exc, "headers", None))

    @app.exception_handler(Exception)
    async def unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
        log.exception("Unhandled error", exc_info=exc)
        return _error(500, "INTERNAL_ERROR", "Internal server error")


def _register_system_routes(app: FastAPI) -> None:
    @app.get(
        f"{API_PREFIX}/health",
        tags=["System"],
        response_model=HealthResponse,
        responses={503: {"model": ErrorResponse}},
        summary="Healthcheck af API og PostgreSQL",
    )
    def health(request: Request):
        pool: ConnectionPool | None = getattr(request.app.state, "pool", None)
        if pool is None:
            return _error(503, "DATABASE_UNAVAILABLE", "Database pool not initialised")
        try:
            with pool.connection(timeout=2) as conn:
                conn.execute("SELECT 1")
        except Exception as exc:  # pool timeout, broken connection, ...
            log.warning("Healthcheck failed: %s", exc)
            return _error(503, "DATABASE_UNAVAILABLE", "Database unavailable")
        return HealthResponse(status="ok", database="connected")


def create_app(
    *,
    config: Config | None = None,
    pool: ConnectionPool | None = None,
    order_source: OrderSourcePort | None = None,
    pricing: CardPricingPort | None = None,
    catalog_source: CatalogSourcePort | None = None,
) -> FastAPI:
    """Build the FastAPI application.

    Anything not passed in is created from the environment at startup.
    A pool passed in by the caller is not closed by the app.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        owns_pool = False
        state = app.state
        if state.config is None:
            state.config = load_config()
        if state.pool is None:
            state.pool = init_database(state.config)
            owns_pool = True

        state.user_repo = UserRepository(state.pool)
        state.auth_service = AuthService(
            state.user_repo,
            secret=state.config.jwt_secret,
            expire_minutes=state.config.jwt_expire_minutes,
        )
        if state.order_source is None:
            state.order_source = ShopifyHttpAdapter(
                state.config.shopify_base_url,
                access_token=state.config.shopify_access_token,
            )
        if state.pricing is None:
            state.pricing = PokemonTcgPricingAdapter(
                api_key=state.config.pokemon_tcg_api_key,
                eur_to_dkk_rate=state.config.eur_to_dkk_rate,
            )
        if state.catalog_source is None:
            state.catalog_source = PokemonTcgCatalogAdapter()
        pool_ = state.pool
        order_repo = OrderRepository()
        config_repo = SystemConfigRepository()
        catalog_repo = CatalogCardRepository()
        state.config_repo = config_repo
        state.catalog_repo = catalog_repo
        state.order_service = OrderSyncService(
            state.order_source,
            order_repo,
            state.user_repo,
            lambda: transaction(pool_),
            items=order_repo,
            sets=catalog_repo,
        )
        state.bag_service = BagStreamService(
            order_repo,
            lambda: transaction(pool_),
            config_repo=config_repo,
            catalog_repo=catalog_repo,
            pricing=state.pricing,
            catalog_source=state.catalog_source,
        )
        state.search_service = SearchOverviewService(
            catalog_repo,
            lambda: transaction(pool_),
            bags=order_repo,
            settings=config_repo,
            users=state.user_repo,
        )
        state.fulfillment_service = FulfillmentTradeService(
            ShipmentRepository(), lambda: transaction(pool_)
        )
        try:
            yield
        finally:
            if owns_pool:
                state.pool.close()

    app = FastAPI(
        title="Pack Med Os – Digitalt Kortlager",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.config = config
    app.state.pool = pool
    app.state.order_source = order_source
    app.state.pricing = pricing
    app.state.catalog_source = catalog_source

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,  # JWT travels in the Authorization header
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )
    _register_exception_handlers(app)
    _register_system_routes(app)
    app.include_router(auth_routes.router, prefix=API_PREFIX)
    app.include_router(order_routes.router, prefix=API_PREFIX)
    app.include_router(bag_routes.router, prefix=API_PREFIX)
    app.include_router(stream_routes.router, prefix=API_PREFIX)
    app.include_router(card_routes.router, prefix=API_PREFIX)
    app.include_router(request_routes.router, prefix=API_PREFIX)
    app.include_router(shipment_routes.router, prefix=API_PREFIX)
    app.include_router(user_routes.router, prefix=API_PREFIX)
    app.include_router(vault_settings_routes.router, prefix=API_PREFIX)
    return app


app = create_app()
