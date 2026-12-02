"""Singleton ``system_settings`` persistence (``config_id = 1``).

Stores globally persisted stream state (``active_bag_id``, ``active_set_code``)
and vault thresholds (``bulk_threshold_dkk``, ``vault_aging_days``) across
restarts (FR-006, FR-013). Stateless: every method runs on the caller's
``psycopg.Connection`` inside an explicit ACID transaction.
"""

from __future__ import annotations

from decimal import Decimal

import psycopg
from psycopg import errors as pg_errors

from vault.domain.errors import NotFoundError, ValidationError
from vault.domain.models import SystemSettings
from vault.domain.rules import resolve_active_set_code

_COLUMNS = (
    "bulk_threshold_dkk, vault_aging_days, active_bag_id, active_set_code, updated_at"
)


def _to_settings(row: dict) -> SystemSettings:
    return SystemSettings(
        bulk_threshold_dkk=Decimal(str(row["bulk_threshold_dkk"])),
        vault_aging_days=int(row["vault_aging_days"]),
        active_bag_id=row["active_bag_id"],
        active_set_code=row["active_set_code"],
        updated_at=row["updated_at"],
    )


class SystemConfigRepository:
    def _ensure_singleton(self, conn: psycopg.Connection) -> None:
        conn.execute(
            "INSERT INTO system_settings (config_id) VALUES (1) "
            "ON CONFLICT (config_id) DO NOTHING"
        )

    def get_settings(
        self, conn: psycopg.Connection, *, for_update: bool = False
    ) -> SystemSettings:
        lock = " FOR UPDATE" if for_update else ""
        row = conn.execute(
            f"SELECT {_COLUMNS} FROM system_settings WHERE config_id = 1{lock}"
        ).fetchone()
        if row is None:
            self._ensure_singleton(conn)
            row = conn.execute(
                f"SELECT {_COLUMNS} FROM system_settings WHERE config_id = 1{lock}"
            ).fetchone()
        return _to_settings(row)

    def set_active_stream(
        self,
        conn: psycopg.Connection,
        *,
        active_bag_id: int | None,
        active_set_code: str,
    ) -> SystemSettings:
        normalised_set = resolve_active_set_code(None, override_set_code=active_set_code)
        self._ensure_singleton(conn)
        try:
            row = conn.execute(
                f"""
                UPDATE system_settings
                SET active_bag_id = %s,
                    active_set_code = %s,
                    updated_at = NOW()
                WHERE config_id = 1
                RETURNING {_COLUMNS}
                """,
                (active_bag_id, normalised_set),
            ).fetchone()
        except pg_errors.ForeignKeyViolation as exc:
            raise NotFoundError(f"Bag {active_bag_id} not found") from exc
        return _to_settings(row)

    def set_active_set_code(
        self, conn: psycopg.Connection, active_set_code: str
    ) -> SystemSettings:
        normalised_set = resolve_active_set_code(None, override_set_code=active_set_code)
        self._ensure_singleton(conn)
        row = conn.execute(
            f"""
            UPDATE system_settings
            SET active_set_code = %s,
                updated_at = NOW()
            WHERE config_id = 1
            RETURNING {_COLUMNS}
            """,
            (normalised_set,),
        ).fetchone()
        return _to_settings(row)

    def update_settings(
        self,
        conn: psycopg.Connection,
        *,
        bulk_threshold_dkk: Decimal | None = None,
        vault_aging_days: int | None = None,
    ) -> SystemSettings:
        if bulk_threshold_dkk is not None:
            if (
                isinstance(bulk_threshold_dkk, bool)
                or not isinstance(bulk_threshold_dkk, Decimal)
                or not bulk_threshold_dkk.is_finite()
                or bulk_threshold_dkk < Decimal("0")
            ):
                raise ValidationError("bulk_threshold_dkk must be a non-negative Decimal")
        if vault_aging_days is not None:
            if isinstance(vault_aging_days, bool) or not isinstance(vault_aging_days, int) or vault_aging_days < 0:
                raise ValidationError("vault_aging_days must be a non-negative integer")

        self._ensure_singleton(conn)
        try:
            row = conn.execute(
                f"""
                UPDATE system_settings
                SET bulk_threshold_dkk = COALESCE(%s, bulk_threshold_dkk),
                    vault_aging_days = COALESCE(%s, vault_aging_days),
                    updated_at = NOW()
                WHERE config_id = 1
                RETURNING {_COLUMNS}
                """,
                (bulk_threshold_dkk, vault_aging_days),
            ).fetchone()
        except pg_errors.CheckViolation as exc:
            raise ValidationError("Settings thresholds must be non-negative") from exc
        return _to_settings(row)
