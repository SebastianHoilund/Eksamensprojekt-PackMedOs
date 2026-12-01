"""POST /api/v1/auth/tokens — log in and receive a stateless bearer JWT."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from vault.application.auth_service import AuthService
from vault.presentation.dependencies import get_auth_service
from vault.presentation.schemas import ErrorResponse, TokenRequest, TokenResponse, UserSummary

router = APIRouter(tags=["Auth"])


@router.post(
    "/auth/tokens",
    status_code=201,
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Log ind og udsted stateless Bearer JWT",
)
def create_token(
    body: TokenRequest,
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    # Plain `def`: bcrypt is CPU-bound, so FastAPI runs it in the threadpool.
    issued = auth.authenticate(body.email, body.password)
    return TokenResponse(
        access_token=issued.access_token,
        token_type=issued.token_type,
        expires_in=issued.expires_in,
        user=UserSummary.model_validate(issued.user),
    )
