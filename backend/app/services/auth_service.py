import asyncio

from fastapi import HTTPException, status
from jose import ExpiredSignatureError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    ACCESS_TOKEN_TYPE,
    REFRESH_TOKEN_TYPE,
    JWTError,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import TokenResponse, UserCreate, UserLogin

INVALID_CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid email or password",
)
UNAUTHORIZED_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
)


async def register(db: AsyncSession, payload: UserCreate) -> TokenResponse:
    existing_user = await _get_user_by_email(db, payload.email)
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    hashed_password = await asyncio.to_thread(get_password_hash, payload.password)
    user = User(
        email=payload.email,
        hashed_password=hashed_password,
        name=payload.name,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


async def login(db: AsyncSession, payload: UserLogin) -> TokenResponse:
    user = await _get_user_by_email(db, payload.email)
    if user is None:
        raise INVALID_CREDENTIALS_ERROR

    password_is_valid = await asyncio.to_thread(
        verify_password,
        payload.password,
        user.hashed_password,
    )
    if not password_is_valid:
        raise INVALID_CREDENTIALS_ERROR

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


async def get_current_user(db: AsyncSession, token: str) -> User:
    subject = _decode_subject(token, expected_token_type=ACCESS_TOKEN_TYPE)
    user = await _get_user_by_id(db, subject)
    if user is None or user.deleted_at is not None:
        raise UNAUTHORIZED_ERROR
    return user


async def refresh_token(db: AsyncSession, token: str) -> TokenResponse:
    subject = _decode_subject(token, expected_token_type=REFRESH_TOKEN_TYPE)
    user = await _get_user_by_id(db, subject)
    if user is None or user.deleted_at is not None:
        raise UNAUTHORIZED_ERROR

    return TokenResponse(access_token=create_access_token(user.id))


async def _get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def _get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


def _decode_subject(token: str, *, expected_token_type: str) -> str:
    try:
        payload = decode_token(token)
    except ExpiredSignatureError as exc:
        raise UNAUTHORIZED_ERROR from exc
    except JWTError as exc:
        raise UNAUTHORIZED_ERROR from exc

    subject = payload.get("sub")
    token_type = payload.get("type")
    if not isinstance(subject, str) or token_type != expected_token_type:
        raise UNAUTHORIZED_ERROR

    return subject
