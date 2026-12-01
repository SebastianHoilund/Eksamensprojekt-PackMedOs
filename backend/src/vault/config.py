"""Environment configuration loader (fail-closed).

Required variables (DB, JWT, admin bootstrap) must be present and non-blank,
otherwise ``load_config`` raises ``ConfigError`` listing every problem at once,
so the container refuses to start with a half-configured environment.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

DEFAULT_EUR_TO_DKK_RATE = Decimal("7.46")


class ConfigError(RuntimeError):
    """Raised when required environment variables are missing or invalid."""


@dataclass(frozen=True)
class Config:
    # PostgreSQL
    postgres_user: str
    postgres_password: str = ""
    postgres_db: str = ""
    postgres_host: str = "db"
    postgres_port: int = 5432
    # Auth
    jwt_secret: str = ""
    jwt_expire_minutes: int = 480
    # Admin bootstrap
    admin_email: str = ""
    admin_password: str = ""
    admin_name: str = ""
    # Integrations
    shopify_base_url: str = ""
    shopify_access_token: str | None = None
    pokemon_tcg_api_key: str | None = None
    eur_to_dkk_rate: Decimal = DEFAULT_EUR_TO_DKK_RATE

    @property
    def database_dsn(self) -> str:
        return (
            f"host={self.postgres_host} port={self.postgres_port} "
            f"dbname={self.postgres_db} user={self.postgres_user} "
            f"password={self.postgres_password}"
        )

    def __repr__(self) -> str:  # never leak secrets into logs
        return "Config(<redacted>)"


_REQUIRED = (
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_DB",
    "JWT_SECRET",
    "ADMIN_EMAIL",
    "ADMIN_PASSWORD",
    "ADMIN_NAME",
    "SHOPIFY_BASE_URL",
)


def _optional(env: Mapping[str, str], key: str) -> str | None:
    value = env.get(key, "").strip()
    return value or None


def load_config(env: Mapping[str, str] | None = None) -> Config:
    """Build a ``Config`` from ``env`` (defaults to ``os.environ``)."""
    env = os.environ if env is None else env
    errors: list[str] = []

    values: dict[str, str] = {}
    for key in _REQUIRED:
        value = env.get(key, "").strip()
        if not value:
            errors.append(f"{key} is required but missing or empty")
        values[key] = value

    def parse_int(key: str, default: int, minimum: int = 1) -> int:
        raw = env.get(key, "").strip()
        if not raw:
            return default
        try:
            number = int(raw)
        except ValueError:
            errors.append(f"{key} must be an integer, got {raw!r}")
            return default
        if number < minimum:
            errors.append(f"{key} must be >= {minimum}, got {number}")
            return default
        return number

    port = parse_int("POSTGRES_PORT", 5432)
    expire = parse_int("JWT_EXPIRE_MINUTES", 480)

    rate = DEFAULT_EUR_TO_DKK_RATE
    raw_rate = env.get("EUR_TO_DKK_RATE", "").strip()
    if raw_rate:
        try:
            rate = Decimal(raw_rate)
            if not rate.is_finite() or rate <= 0:
                raise InvalidOperation
        except InvalidOperation:
            errors.append(f"EUR_TO_DKK_RATE must be a positive number, got {raw_rate!r}")
            rate = DEFAULT_EUR_TO_DKK_RATE

    if errors:
        raise ConfigError("Invalid environment configuration:\n- " + "\n- ".join(errors))

    return Config(
        postgres_user=values["POSTGRES_USER"],
        postgres_password=values["POSTGRES_PASSWORD"],
        postgres_db=values["POSTGRES_DB"],
        postgres_host=env.get("POSTGRES_HOST", "").strip() or "db",
        postgres_port=port,
        jwt_secret=values["JWT_SECRET"],
        jwt_expire_minutes=expire,
        admin_email=values["ADMIN_EMAIL"],
        admin_password=values["ADMIN_PASSWORD"],
        admin_name=values["ADMIN_NAME"],
        shopify_base_url=values["SHOPIFY_BASE_URL"].rstrip("/"),
        shopify_access_token=_optional(env, "SHOPIFY_ACCESS_TOKEN"),
        pokemon_tcg_api_key=_optional(env, "POKEMON_TCG_API_KEY"),
        eur_to_dkk_rate=rate,
    )
