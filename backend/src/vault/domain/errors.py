"""Domain exceptions (pure stdlib).

The presentation layer maps these to HTTP status codes; the domain and
application layers never know about HTTP.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all domain errors."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    """Requested entity does not exist (HTTP 404)."""


class ConflictError(DomainError):
    """Operation conflicts with current state, e.g. set-lock mismatch (HTTP 409)."""


class UnauthorizedError(DomainError):
    """Missing or invalid credentials (HTTP 401)."""


class ForbiddenError(DomainError):
    """Authenticated but not allowed (HTTP 403)."""


class BadRequestError(DomainError):
    """Request is structurally contradictory, e.g. both or neither of two targets (HTTP 400)."""


class ValidationError(DomainError):
    """Input violates a domain rule (HTTP 400/422)."""


class UpstreamUnavailableError(DomainError):
    """External system (Shopify, pricing API) timed out or failed (HTTP 502)."""
