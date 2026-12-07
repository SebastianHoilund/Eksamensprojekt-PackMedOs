"""PostgreSQL access: connection pool, startup retry, schema runner,
admin bootstrap and ACID transaction helper.

Raw parameterised SQL only (no ORM). Rows are returned as dicts.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import bcrypt
import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from vault.config import Config
from vault.persistence.catalog_sync import load_bundled_sets

log = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

# Arbitrary constant so concurrent starters don't run the DDL at the same time.
_SCHEMA_LOCK_ID = 7_001_001


class DatabaseUnavailableError(RuntimeError):
    """Raised when the database cannot be reached within the retry budget."""


class AdminBootstrapError(RuntimeError):
    """Raised when the configured admin e-mail belongs to a non-admin user."""


def wait_for_database(
    dsn: str,
    *,
    attempts: int = 30,
    delay_seconds: float = 2.0,
    connect_timeout: int = 3,
) -> None:
    """Block until PostgreSQL accepts connections, or raise after ``attempts``."""
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with psycopg.connect(dsn, connect_timeout=connect_timeout) as conn:
                conn.execute("SELECT 1")
            if attempt > 1:
                log.info("Database reachable after %d attempts", attempt)
            return
        except psycopg.OperationalError as exc:
            last_error = exc
            log.warning("Database not ready (attempt %d/%d): %s", attempt, attempts, exc)
            if attempt < attempts:
                time.sleep(delay_seconds)
    raise DatabaseUnavailableError(
        f"Database unreachable after {attempts} attempts"
    ) from last_error


def create_pool(
    config: Config,
    *,
    min_size: int = 1,
    max_size: int = 10,
    attempts: int = 30,
    delay_seconds: float = 2.0,
) -> ConnectionPool:
    """Wait for the database, then open a pool whose connections return dict rows."""
    wait_for_database(config.database_dsn, attempts=attempts, delay_seconds=delay_seconds)
    pool = ConnectionPool(
        config.database_dsn,
        min_size=min_size,
        max_size=max_size,
        kwargs={"row_factory": dict_row},
        open=False,
    )
    pool.open(wait=True, timeout=30)
    return pool


@contextmanager
def transaction(pool: ConnectionPool) -> Iterator[psycopg.Connection]:
    """Borrow a connection and run the block in one ACID transaction.

    Commits on normal exit, rolls back on any exception (which is re-raised).
    Use ``SELECT ... FOR UPDATE`` inside the block to lock rows.
    """
    with pool.connection() as conn:
        with conn.transaction():
            yield conn


def run_schema(pool: ConnectionPool, schema_path: Path = SCHEMA_PATH) -> None:
    """Apply the idempotent DDL + seed script in a single transaction."""
    sql = schema_path.read_text(encoding="utf-8")
    with transaction(pool) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (_SCHEMA_LOCK_ID,))
        conn.execute(sql)
        load_bundled_sets(conn)
    log.info("Schema applied from %s", schema_path.name)


def bootstrap_admin(pool: ConnectionPool, config: Config) -> int:
    """Ensure the ``.env`` admin exists with the configured name and password.

    Idempotent: re-hashes only when the stored hash no longer matches
    ``ADMIN_PASSWORD``. Refuses (fail-closed) if the e-mail is already used by
    a non-admin account. Returns the admin's ``user_id``.
    """
    password = config.admin_password.encode("utf-8")
    with transaction(pool) as conn:
        row = conn.execute(
            "SELECT user_id, role, password_hash FROM users WHERE email = %s FOR UPDATE",
            (config.admin_email,),
        ).fetchone()

        if row is None:
            new_hash = bcrypt.hashpw(password, bcrypt.gensalt()).decode("ascii")
            created = conn.execute(
                "INSERT INTO users (name, email, password_hash, role) "
                "VALUES (%s, %s, %s, 'ADMIN') RETURNING user_id",
                (config.admin_name, config.admin_email, new_hash),
            ).fetchone()
            log.info("Admin account created")
            return created["user_id"]

        if row["role"] != "ADMIN":
            raise AdminBootstrapError(
                "ADMIN_EMAIL is already used by a non-admin account"
            )

        stored = row["password_hash"]
        if stored and bcrypt.checkpw(password, stored.encode("ascii")):
            conn.execute(
                "UPDATE users SET name = %s WHERE user_id = %s",
                (config.admin_name, row["user_id"]),
            )
        else:
            new_hash = bcrypt.hashpw(password, bcrypt.gensalt()).decode("ascii")
            conn.execute(
                "UPDATE users SET name = %s, password_hash = %s WHERE user_id = %s",
                (config.admin_name, new_hash, row["user_id"]),
            )
            log.info("Admin password updated from environment")
        return row["user_id"]


def init_database(config: Config) -> ConnectionPool:
    """Startup sequence for the Composition Root: wait, pool, schema, admin."""
    pool = create_pool(config)
    try:
        run_schema(pool)
        bootstrap_admin(pool, config)
    except Exception:
        pool.close()
        raise
    return pool
