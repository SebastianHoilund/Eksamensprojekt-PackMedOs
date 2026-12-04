"""User persistence: raw parameterised SQL, rows mapped to domain ``User``.

Every method takes an optional ``conn``. Pass the connection of an open
``transaction(pool)`` block to join the caller's transaction; without it the
method runs in its own short transaction.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

import psycopg
from psycopg import errors as pg_errors
from psycopg_pool import ConnectionPool

from vault.domain.errors import ConflictError, NotFoundError
from vault.domain.models import User, UserRole
from vault.domain.rules import anonymize_customer_name, sanitize_text
from vault.persistence.db import transaction

_COLUMNS = (
    "user_id, name, twitch_name, email, password_hash, store_credit, role, created_at"
)


def _to_user(row: dict) -> User:
    return User(
        user_id=row["user_id"],
        name=row["name"],
        twitch_name=row["twitch_name"],
        email=row["email"],
        password_hash=row["password_hash"],
        store_credit=row["store_credit"],
        role=UserRole(row["role"]),
        created_at=row["created_at"],
    )


class UserRepository:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    @contextmanager
    def _connection(self, conn: psycopg.Connection | None) -> Iterator[psycopg.Connection]:
        if conn is not None:
            yield conn
        else:
            with transaction(self._pool) as own:
                yield own

    def get_by_id(self, user_id: int, *, conn: psycopg.Connection | None = None) -> User | None:
        with self._connection(conn) as c:
            row = c.execute(
                f"SELECT {_COLUMNS} FROM users WHERE user_id = %s", (user_id,)
            ).fetchone()
        return _to_user(row) if row else None

    def get_by_email(self, email: str, *, conn: psycopg.Connection | None = None) -> User | None:
        """Case-insensitive lookup (e-mail addresses are not case-sensitive in practice)."""
        with self._connection(conn) as c:
            row = c.execute(
                f"SELECT {_COLUMNS} FROM users WHERE LOWER(email) = LOWER(%s)",
                (email.strip(),),
            ).fetchone()
        return _to_user(row) if row else None

    def upsert_customer(
        self,
        *,
        full_name: str,
        email: str,
        twitch_name: str | None = None,
        conn: psycopg.Connection | None = None,
    ) -> User:
        """Create or update a ``CUSTOMER`` keyed on e-mail (idempotent order import).

        GDPR (FR-002): ``full_name`` is reduced to "First L." here, so the full
        surname can never reach the database, whatever the caller passes.
        Existing ``store_credit`` is preserved; a missing ``twitch_name`` never
        erases a stored one.

        Raises ``ConflictError`` if the e-mail belongs to a non-customer
        account, or the Twitch name is already used by another user.
        """
        name = anonymize_customer_name(full_name)
        email_clean = sanitize_text(email)
        twitch_clean = sanitize_text(twitch_name) if twitch_name else None
        twitch_clean = twitch_clean or None

        try:
            with self._connection(conn) as c:
                # E-mail is matched case-insensitively: reuse the stored spelling
                # of an existing user, store new addresses in lower case.
                existing = c.execute(
                    "SELECT email FROM users WHERE LOWER(email) = LOWER(%s)", (email_clean,)
                ).fetchone()
                email_clean = existing["email"] if existing else email_clean.lower()
                row = c.execute(
                    f"""
                    INSERT INTO users (name, email, twitch_name, role)
                    VALUES (%s, %s, %s, 'CUSTOMER')
                    ON CONFLICT (email) DO UPDATE
                        SET name = EXCLUDED.name,
                            twitch_name = COALESCE(EXCLUDED.twitch_name, users.twitch_name)
                        WHERE users.role = 'CUSTOMER'
                    RETURNING {_COLUMNS}
                    """,
                    (name, email_clean, twitch_clean),
                ).fetchone()
        except pg_errors.UniqueViolation as exc:
            # email conflicts are handled by ON CONFLICT, so this is twitch_name
            raise ConflictError("Twitch name is already used by another user") from exc

        if row is None:  # conflict on an ADMIN / system account: WHERE filtered the update out
            raise ConflictError("E-mail belongs to a non-customer account")
        return _to_user(row)

    def list_users(
        self,
        *,
        q: str | None = None,
        role: UserRole | None = None,
        conn: psycopg.Connection | None = None,
    ) -> list[User]:
        """Users matching ``q`` (name, Twitch name or e-mail, case-insensitive
        substring) and ``role``, sorted by name then ``user_id``.

        ``password_hash`` is never returned. LIKE wildcards in ``q`` are literal.
        """
        clauses: list[str] = []
        params: list[object] = []
        term = sanitize_text(q) if q is not None else ""
        if term:
            escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            clauses.append(
                "(name ILIKE %s ESCAPE '\\' OR twitch_name ILIKE %s ESCAPE '\\' "
                "OR email ILIKE %s ESCAPE '\\')"
            )
            params.extend([pattern, pattern, pattern])
        if role is not None:
            clauses.append("role = %s")
            params.append(role.value)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connection(conn) as c:
            rows = c.execute(
                f"SELECT {_COLUMNS} FROM users {where_sql} ORDER BY LOWER(name), user_id",
                params,
            ).fetchall()
        return [replace(_to_user(r), password_hash=None) for r in rows]

    def get_system_account_ids(
        self, *, conn: psycopg.Connection | None = None
    ) -> dict[UserRole, int]:
        """Return ``{SYSTEM_COMPANY: id, SYSTEM_DONATION: id}``.

        Raises ``NotFoundError`` if the seed accounts are missing.
        """
        with self._connection(conn) as c:
            rows = c.execute(
                "SELECT role, user_id FROM users WHERE role IN ('SYSTEM_COMPANY', 'SYSTEM_DONATION')"
            ).fetchall()
        ids = {UserRole(r["role"]): r["user_id"] for r in rows}
        missing = {UserRole.SYSTEM_COMPANY, UserRole.SYSTEM_DONATION} - set(ids)
        if missing:
            raise NotFoundError(
                "Missing system accounts: " + ", ".join(sorted(m.value for m in missing))
            )
        return ids
