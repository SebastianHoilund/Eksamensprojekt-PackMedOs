"""Authentication: bcrypt password check and stateless HS256 JWTs (research.md R6).

Fail-closed: every failure path raises ``UnauthorizedError``; login failures
all use one message so callers cannot tell which accounts exist.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Protocol

import bcrypt
import jwt

from vault.domain.errors import UnauthorizedError
from vault.domain.models import User, UserRole

ALGORITHM = "HS256"
LOGIN_ROLES = frozenset({UserRole.ADMIN, UserRole.CUSTOMER})
_INVALID_LOGIN = "Invalid email or password"
_INVALID_TOKEN = "Invalid or expired token"


class UserLookup(Protocol):
    """The slice of ``UserRepository`` the service needs (keeps layers decoupled)."""

    def get_by_email(self, email: str) -> User | None: ...


@dataclass(frozen=True)
class Principal:
    """The authenticated caller, as read from a verified token."""

    user_id: int
    role: UserRole

    @property
    def is_admin(self) -> bool:
        return self.role is UserRole.ADMIN


@dataclass(frozen=True)
class IssuedToken:
    access_token: str
    expires_in: int
    user: User
    token_type: str = "bearer"


@lru_cache(maxsize=1)
def _dummy_hash() -> bytes:
    # Used when the account doesn't exist, so a login takes the same time either way.
    return bcrypt.hashpw(b"timing-equaliser", bcrypt.gensalt())


def _password_matches(password: str, stored_hash: str | None) -> bool:
    candidate = password.encode("utf-8")
    try:
        if not stored_hash:
            bcrypt.checkpw(candidate, _dummy_hash())
            return False
        return bcrypt.checkpw(candidate, stored_hash.encode("utf-8"))
    except ValueError:  # malformed hash, or password over bcrypt's 72-byte limit
        return False


class AuthService:
    def __init__(
        self,
        users: UserLookup,
        *,
        secret: str,
        expire_minutes: int = 480,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if not secret or not secret.strip():
            raise ValueError("JWT secret must not be empty")
        if expire_minutes <= 0:
            raise ValueError("expire_minutes must be positive")
        self._users = users
        self._secret = secret
        self._lifetime = timedelta(minutes=expire_minutes)
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    # -- login -----------------------------------------------------------------

    def authenticate(self, email: str, password: str) -> IssuedToken:
        """Verify credentials and issue a token.

        Rejected: unknown e-mail, wrong password, missing password hash, and
        every non-login role (``SYSTEM_COMPANY``, ``SYSTEM_DONATION``), even
        when a hash happens to be set.
        """
        user = self._users.get_by_email(email) if email and email.strip() else None
        stored_hash = user.password_hash if user is not None else None
        password_ok = _password_matches(password or "", stored_hash)

        if user is None or user.role not in LOGIN_ROLES or not password_ok:
            raise UnauthorizedError(_INVALID_LOGIN)
        return IssuedToken(
            access_token=self.issue_token(user),
            expires_in=int(self._lifetime.total_seconds()),
            user=user,
        )

    # -- tokens ----------------------------------------------------------------

    def issue_token(self, user: User) -> str:
        if user.role not in LOGIN_ROLES:
            raise UnauthorizedError("Account cannot log in")
        now = self._clock()
        claims = {
            "sub": str(user.user_id),  # RFC 7519: sub is a string
            "role": user.role.value,
            "iat": now,
            "exp": now + self._lifetime,
        }
        return jwt.encode(claims, self._secret, algorithm=ALGORITHM)

    def verify_token(self, token: str) -> Principal:
        """Decode and validate a token; raise ``UnauthorizedError`` on any problem."""
        if not token or not token.strip():
            raise UnauthorizedError(_INVALID_TOKEN)
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[ALGORITHM],  # pins HS256; rejects "none" and alg swaps
                options={"require": ["sub", "role", "iat", "exp"]},
            )
            user_id = int(claims["sub"])
            role = UserRole(claims["role"])
        except (jwt.PyJWTError, ValueError, TypeError) as exc:
            raise UnauthorizedError(_INVALID_TOKEN) from exc

        if role not in LOGIN_ROLES or user_id <= 0:
            raise UnauthorizedError(_INVALID_TOKEN)
        return Principal(user_id=user_id, role=role)
