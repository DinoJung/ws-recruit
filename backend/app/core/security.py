import datetime as dt
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext
from passlib.hash import bcrypt

from app.config import settings

ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bcrypt.set_backend("os_crypt")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(subject: str, expires_delta: dt.timedelta | None = None) -> str:
    expire = dt.datetime.now(dt.UTC) + (
        expires_delta or dt.timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    )
    return _create_token(subject=subject, expire=expire, token_type=ACCESS_TOKEN_TYPE)


def create_refresh_token(subject: str, expires_delta: dt.timedelta | None = None) -> str:
    expire = dt.datetime.now(dt.UTC) + (
        expires_delta or dt.timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    return _create_token(subject=subject, expire=expire, token_type=REFRESH_TOKEN_TYPE)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGORITHM],
    )


def _create_token(*, subject: str, expire: dt.datetime, token_type: str) -> str:
    payload = {"sub": subject, "exp": expire, "type": token_type}
    return jwt.encode(
        payload,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


__all__ = [
    "ACCESS_TOKEN_TYPE",
    "REFRESH_TOKEN_TYPE",
    "JWTError",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "get_password_hash",
    "verify_password",
]
