"""Fail-closed JWT/RBAC dependencies for FastAPI routes.

* ``get_current_principal`` — 401 unless a valid ``Authorization: Bearer`` JWT is sent.
* ``require_admin``         — 401 as above, 403 for any non-ADMIN principal.
* ``require_self_or_admin`` — 401 as above; ADMIN passes, a CUSTOMER passes only
  for the ``user_id`` path parameter that is their own, otherwise 403.

Errors are raised as domain exceptions; the handlers in ``vault.main`` turn
them into ``ErrorResponse`` bodies (401 also carries ``WWW-Authenticate: Bearer``).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Path, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from vault.application.auth_service import AuthService, Principal
from vault.application.bag_stream_service import BagStreamService
from vault.application.fulfillment_trade_service import FulfillmentTradeService
from vault.application.order_sync_service import OrderSyncService
from vault.application.search_overview_service import SearchOverviewService
from vault.domain.errors import ForbiddenError, UnauthorizedError

# auto_error=False: we raise our own errors so every response uses ErrorResponse.
_bearer = HTTPBearer(auto_error=False, description="JWT from POST /api/v1/auth/tokens")


def get_auth_service(request: Request) -> AuthService:
    service = getattr(request.app.state, "auth_service", None)
    if service is None:  # mis-wired app: refuse rather than let requests through
        raise UnauthorizedError("Authentication is not available")
    return service


def get_order_service(request: Request) -> OrderSyncService:
    return request.app.state.order_service


def get_bag_service(request: Request) -> BagStreamService:
    return request.app.state.bag_service


def get_fulfillment_service(request: Request) -> FulfillmentTradeService:
    return request.app.state.fulfillment_service


def get_search_service(request: Request) -> SearchOverviewService:
    return request.app.state.search_service


def get_current_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    if credentials is None or not credentials.credentials.strip():
        raise UnauthorizedError("Missing bearer token")
    return get_auth_service(request).verify_token(credentials.credentials)


CurrentPrincipal = Annotated[Principal, Depends(get_current_principal)]


def require_admin(principal: CurrentPrincipal) -> Principal:
    if not principal.is_admin:
        raise ForbiddenError("ADMIN role required")
    return principal


def require_self_or_admin(
    principal: CurrentPrincipal,
    user_id: Annotated[int, Path()],
) -> Principal:
    if principal.is_admin or principal.user_id == user_id:
        return principal
    raise ForbiddenError("Access to another user's data is not allowed")


AdminPrincipal = Annotated[Principal, Depends(require_admin)]
SelfOrAdminPrincipal = Annotated[Principal, Depends(require_self_or_admin)]
