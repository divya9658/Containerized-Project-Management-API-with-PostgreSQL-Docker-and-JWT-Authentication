"""
Domain-level exceptions raised by the Service layer.

Controllers/routers never build HTTP error responses themselves for business
rule violations - they let these exceptions propagate and a single set of
global exception handlers (registered in app.main) translates them into
consistent JSON responses. This keeps HTTP concerns out of the service layer.
"""


class AppError(Exception):
    """Base class for all application-raised errors."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist. Maps to 404."""


class ForbiddenError(AppError):
    """Raised when a resource exists but the caller does not own/may not act on it. Maps to 403."""


class ConflictError(AppError):
    """Raised for uniqueness violations (e.g. duplicate email). Maps to 409."""


class BadRequestError(AppError):
    """Raised for semantically invalid input that passed schema validation. Maps to 400."""


class UnauthorizedError(AppError):
    """Raised for authentication failures (bad credentials, invalid/expired token). Maps to 401."""
