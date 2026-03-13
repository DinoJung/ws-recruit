from datetime import timedelta

from httpx import AsyncClient
from jose import jwt

from app.config import settings
from app.core.security import create_access_token


async def register_user(
    auth_client: AsyncClient,
    email: str = "user@example.com",
) -> dict[str, str]:
    response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "super-secret",
            "name": "Test User",
        },
    )

    assert response.status_code == 201
    return response.json()


async def test_register_returns_tokens(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "new-user@example.com",
            "password": "super-secret",
            "name": "New User",
        },
    )

    body = response.json()
    assert response.status_code == 201
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


async def test_register_duplicate_email_returns_conflict(auth_client: AsyncClient) -> None:
    await register_user(auth_client)

    response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "another-secret",
            "name": "Duplicate User",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"


async def test_login_with_valid_credentials_returns_tokens(auth_client: AsyncClient) -> None:
    await register_user(auth_client)

    response = await auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "user@example.com",
            "password": "super-secret",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


async def test_login_with_wrong_password_returns_unauthorized(
    auth_client: AsyncClient,
) -> None:
    await register_user(auth_client)

    response = await auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "user@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


async def test_login_with_unknown_email_returns_unauthorized(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": "missing@example.com",
            "password": "super-secret",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


async def test_me_with_valid_token_returns_user(auth_client: AsyncClient) -> None:
    tokens = await register_user(auth_client)

    response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["email"] == "user@example.com"
    assert body["name"] == "Test User"
    assert body["id"]


async def test_me_without_token_returns_unauthorized(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


async def test_me_with_expired_token_returns_unauthorized(auth_client: AsyncClient) -> None:
    await register_user(auth_client)
    expired_token = create_access_token(
        subject="expired-user",
        expires_delta=timedelta(minutes=-1),
    )

    response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


async def test_me_with_invalid_token_returns_unauthorized(auth_client: AsyncClient) -> None:
    response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


async def test_refresh_with_valid_refresh_token_returns_new_access_token(
    auth_client: AsyncClient,
) -> None:
    tokens = await register_user(auth_client)

    response = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["access_token"]
    assert body["refresh_token"] is None
    assert body["token_type"] == "bearer"

    payload = jwt.decode(
        body["access_token"],
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGORITHM],
    )
    assert payload["sub"]
    assert payload["type"] == "access"
