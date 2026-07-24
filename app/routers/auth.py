from fastapi import APIRouter, Depends, status

from app.dependencies import get_auth_service
from app.schemas.auth import LoginRequest, Token
from app.schemas.user import UserCreate, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, auth_service: AuthService = Depends(get_auth_service)):
    user = auth_service.register(email=payload.email, password=payload.password)
    return user


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, auth_service: AuthService = Depends(get_auth_service)):
    access_token = auth_service.login(email=payload.email, password=payload.password)
    return Token(access_token=access_token, token_type="bearer")
