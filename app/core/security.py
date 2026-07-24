"""
Cryptographic helpers: password hashing (bcrypt via passlib) and JWT
encode/decode (python-jose). Kept isolated from business logic so the
signing/hashing strategy can change without touching services.
"""
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """One-way hash a plain-text password using bcrypt (salted automatically)."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Check a plain-text password against a stored bcrypt hash."""
    return pwd_context.verify(plain_password, password_hash)


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    """
    Build a signed JWT.

    The payload only carries non-sensitive claims: `sub` (user id),
    `iat` (issued at) and `exp` (expiration).
    """
    now = datetime.now(timezone.utc)
    expire_delta = timedelta(minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": now,
        "exp": now + expire_delta,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


class TokenError(Exception):
    """Raised when a JWT is missing, malformed, expired, or has a bad signature."""


def decode_access_token(token: str) -> dict:
    """Verify signature + expiration and return the decoded payload, or raise TokenError."""
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as exc:
        raise TokenError(str(exc)) from exc
