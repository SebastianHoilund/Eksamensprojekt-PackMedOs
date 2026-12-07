"""Shared pytest fixtures.

DB-backed fixtures use a separate database, ``<POSTGRES_DB>_test`` (override
with ``TEST_POSTGRES_DB``), on the same server, so tests never touch real data.
Run inside the backend container: ``docker compose exec backend pytest -v``.

Fixtures are lazy: pure unit tests that request none of them need neither
environment variables nor a database.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg_pool import ConnectionPool

from vault.config import Config, ConfigError, load_config
from vault.domain.errors import UpstreamUnavailableError
from vault.domain.models import IncomingOrder
from vault.main import create_app
from vault.persistence import db

APP_TABLES = (
    "trade_proposal_offers",
    "trade_proposals",
    "shipment_items",
    "shipments",
    "ownership_logs",
    "card_items",
    "system_settings",
    "inventory_bags",
    "orders",
    "card_catalog",
    "card_sets",
    "users",
)


# ---------------------------------------------------------------------------
# Configuration & database
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def test_config() -> Config:
    env = dict(os.environ)
    base_db = env.get("POSTGRES_DB", "").strip()
    env["POSTGRES_DB"] = env.get("TEST_POSTGRES_DB", "").strip() or (
        f"{base_db}_test" if base_db else ""
    )
    try:
        return load_config(env)
    except ConfigError as exc:
        pytest.skip(f"DB-backed test skipped, environment not configured: {exc}")


def _ensure_test_database(config: Config) -> None:
    """Create the test database if missing (connects to the maintenance DB)."""
    maintenance_dsn = (
        f"host={config.postgres_host} port={config.postgres_port} dbname=postgres "
        f"user={config.postgres_user} password={config.postgres_password}"
    )
    db.wait_for_database(maintenance_dsn, attempts=10, delay_seconds=1.0)
    with psycopg.connect(maintenance_dsn, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (config.postgres_db,)
        ).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(config.postgres_db)))


@pytest.fixture(scope="session")
def db_pool(test_config: Config) -> Iterator[ConnectionPool]:
    _ensure_test_database(test_config)
    pool = db.create_pool(test_config, max_size=5, attempts=10, delay_seconds=1.0)
    db.run_schema(pool)
    yield pool
    pool.close()


@pytest.fixture
def clean_db(db_pool: ConnectionPool, test_config: Config) -> int:
    """Reset to a freshly seeded state; returns the bootstrapped admin's user_id.

    TRUNCATE bypasses the row-level append-only/no-delete triggers by design.
    """
    with db.transaction(db_pool) as conn:
        conn.execute(
            sql.SQL("TRUNCATE {} RESTART IDENTITY CASCADE").format(
                sql.SQL(", ").join(sql.Identifier(t) for t in APP_TABLES)
            )
        )
    db.run_schema(db_pool)
    return db.bootstrap_admin(db_pool, test_config)


# ---------------------------------------------------------------------------
# Stub ports
# ---------------------------------------------------------------------------


class StubOrderSource:
    """In-memory ``OrderSourcePort``. Set ``fail = True`` to simulate an outage."""

    def __init__(self) -> None:
        self.orders: list[IncomingOrder] = []
        self.fail = False
        self.calls = 0

    def fetch_orders(self) -> list[IncomingOrder]:
        self.calls += 1
        if self.fail:
            raise UpstreamUnavailableError("Order source unavailable (stub)")
        return list(self.orders)


class StubPricing:
    """In-memory ``CardPricingPort`` keyed by ``univ_kort_id``.

    Unknown cards return ``None``; set ``fail = True`` to simulate timeout/429.
    """

    def __init__(self) -> None:
        self.prices: dict[str, Decimal] = {}
        self.fail = False
        self.calls: list[tuple[str, str]] = []

    def fetch_price_dkk(self, univ_kort_id: str, variant: str) -> Decimal | None:
        self.calls.append((univ_kort_id, variant))
        if self.fail:
            raise UpstreamUnavailableError("Pricing source unavailable (stub)")
        return self.prices.get(univ_kort_id)


@pytest.fixture
def stub_order_source() -> StubOrderSource:
    return StubOrderSource()


@pytest.fixture
def stub_pricing() -> StubPricing:
    return StubPricing()


# ---------------------------------------------------------------------------
# Application & HTTP client
# ---------------------------------------------------------------------------


@pytest.fixture
def app(test_config, db_pool, clean_db, stub_order_source, stub_pricing):
    return create_app(
        config=test_config,
        pool=db_pool,
        order_source=stub_order_source,
        pricing=stub_pricing,
    )


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


# ---------------------------------------------------------------------------
# Users & JWT helpers
# ---------------------------------------------------------------------------


@pytest.fixture
def token_factory(test_config: Config) -> Callable[..., str]:
    """Build HS256 tokens with the claims of research.md R6 (sub, role, iat, exp).

    ``expires_in`` may be negative to produce an expired token; ``secret``
    overrides the signing key to produce an invalid signature.
    """

    def make(
        user_id: int,
        role: str,
        *,
        expires_in: timedelta | None = None,
        secret: str | None = None,
        **extra_claims,
    ) -> str:
        now = datetime.now(timezone.utc)
        lifetime = expires_in if expires_in is not None else timedelta(
            minutes=test_config.jwt_expire_minutes
        )
        claims = {
            "sub": str(user_id),  # RFC 7519: sub is a string
            "role": role,
            "iat": now,
            "exp": now + lifetime,
            **extra_claims,
        }
        return jwt.encode(claims, secret or test_config.jwt_secret, algorithm="HS256")

    return make


@pytest.fixture
def auth_header() -> Callable[[str], dict[str, str]]:
    """``client.get(url, headers=auth_header(token))``."""
    return lambda token: {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_id(clean_db: int) -> int:
    return clean_db


@pytest.fixture
def admin_token(admin_id: int, token_factory) -> str:
    return token_factory(admin_id, "ADMIN")


@pytest.fixture
def customer_factory(db_pool: ConnectionPool, clean_db: int) -> Callable[..., int]:
    """Insert a synthetic, GDPR-minimised CUSTOMER and return its user_id."""
    counter = {"n": 0}

    def make(name: str | None = None, *, email: str | None = None,
             twitch_name: str | None = None, store_credit: int = 0) -> int:
        counter["n"] += 1
        n = counter["n"]
        with db.transaction(db_pool) as conn:
            row = conn.execute(
                "INSERT INTO users (name, email, twitch_name, store_credit, role) "
                "VALUES (%s, %s, %s, %s, 'CUSTOMER') RETURNING user_id",
                (
                    name or f"Kunde{n} T.",
                    email or f"kunde{n}@example.invalid",
                    twitch_name,
                    store_credit,
                ),
            ).fetchone()
        return row["user_id"]

    return make


@pytest.fixture
def customer_id(customer_factory) -> int:
    return customer_factory("Mads K.", email="mads@example.invalid", twitch_name="MadsTCG")


@pytest.fixture
def customer_token(customer_id: int, token_factory) -> str:
    return token_factory(customer_id, "CUSTOMER")
