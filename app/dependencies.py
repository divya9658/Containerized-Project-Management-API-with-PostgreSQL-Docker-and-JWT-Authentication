"""
Central dependency-injection wiring for FastAPI's `Depends`.

Routers only ever depend on things defined here - they never construct a
Session, Repository, or Service themselves. This keeps object construction
in one place and makes it trivial to swap in mocks for testing.
"""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenError, decode_access_token
from app.database import get_db
from app.exceptions import UnauthorizedError
from app.models.user import User
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService

_bearer_scheme = HTTPBearer(auto_error=False)


# --- Repositories -----------------------------------------------------------

def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_project_repository(db: Session = Depends(get_db)) -> ProjectRepository:
    return ProjectRepository(db)


def get_task_repository(db: Session = Depends(get_db)) -> TaskRepository:
    return TaskRepository(db)


# --- Services -----------------------------------------------------------

def get_auth_service(user_repo: UserRepository = Depends(get_user_repository)) -> AuthService:
    return AuthService(user_repo)


def get_project_service(
    project_repo: ProjectRepository = Depends(get_project_repository),
) -> ProjectService:
    return ProjectService(project_repo)


def get_task_service(
    task_repo: TaskRepository = Depends(get_task_repository),
    project_repo: ProjectRepository = Depends(get_project_repository),
) -> TaskService:
    return TaskService(task_repo, project_repo)


# --- Auth middleware / current user -----------------------------------------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    user_repo: UserRepository = Depends(get_user_repository),
) -> User:
    """
    Route-protection dependency.

    1. Extract the token from the `Authorization: Bearer <token>` header.
    2. Verify its cryptographic signature and expiration.
    3. Decode the payload and load the corresponding user.
    4. Return the User so downstream handlers know exactly who is calling.

    Any failure raises UnauthorizedError, translated to 401 by the global
    exception handler registered in app.main.
    """
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Missing bearer token")

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError:
        raise UnauthorizedError("Invalid or expired token")

    user_id = payload.get("sub")
    if user_id is None:
        raise UnauthorizedError("Invalid token payload")

    user = user_repo.get_by_id(int(user_id))
    if user is None:
        raise UnauthorizedError("User no longer exists")

    return user
