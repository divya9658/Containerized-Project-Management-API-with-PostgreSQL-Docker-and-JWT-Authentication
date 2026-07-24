import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.database import Base, SessionLocal, engine
import app.models  # noqa: F401 - ensures all models are registered on Base.metadata
from app.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.routers import auth, projects, tasks, users
from app.seed import seed_demo_data

logger = logging.getLogger("pm_api")

app = FastAPI(title=settings.PROJECT_NAME)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(tasks.project_tasks_router)
app.include_router(tasks.tasks_router)


# ---------------------------------------------------------------------------
# Centralized exception handling: business-rule exceptions raised anywhere in
# the Service layer are translated here into consistent JSON error bodies.
# Routers/controllers never build these responses themselves.
# ---------------------------------------------------------------------------

def _error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": message})


@app.exception_handler(NotFoundError)
async def handle_not_found(request: Request, exc: NotFoundError):
    return _error_response(status.HTTP_404_NOT_FOUND, exc.message)


@app.exception_handler(ForbiddenError)
async def handle_forbidden(request: Request, exc: ForbiddenError):
    return _error_response(status.HTTP_403_FORBIDDEN, exc.message)


@app.exception_handler(ConflictError)
async def handle_conflict(request: Request, exc: ConflictError):
    return _error_response(status.HTTP_409_CONFLICT, exc.message)


@app.exception_handler(BadRequestError)
async def handle_bad_request(request: Request, exc: BadRequestError):
    return _error_response(status.HTTP_400_BAD_REQUEST, exc.message)


@app.exception_handler(UnauthorizedError)
async def handle_unauthorized(request: Request, exc: UnauthorizedError):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"error": exc.message},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    # Structured 400 detailing which fields failed validation, instead of
    # FastAPI's default 422, per the task's explicit contract.
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "Validation failed", "details": exc.errors()},
    )


@app.exception_handler(IntegrityError)
async def handle_integrity_error(request: Request, exc: IntegrityError):
    # Catch-all safety net for DB-level constraint violations (e.g. a
    # uniqueness/FK violation that slipped past service-layer checks) so we
    # never leak a raw stack trace / SQL text to the client.
    logger.warning("Database integrity error: %s", exc)
    return _error_response(status.HTTP_409_CONFLICT, "The request conflicts with existing data")


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    logger.exception("Unhandled server error")
    return _error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, "Internal server error")


@app.on_event("startup")
def on_startup() -> None:
    # For this project's scope, tables are created automatically rather than
    # via versioned migrations (see README for the migration note).
    Base.metadata.create_all(bind=engine)

    if settings.SEED_DEMO_DATA:
        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}
