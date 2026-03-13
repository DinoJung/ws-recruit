from httpx import AsyncClient


async def register_user(
    auth_client: AsyncClient,
    *,
    email: str,
    name: str,
) -> dict[str, str]:
    response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "super-secret",
            "name": name,
        },
    )

    assert response.status_code == 201
    return response.json()


def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


async def create_job_posting(
    auth_client: AsyncClient,
    *,
    access_token: str,
    company_name: str = "Acme",
    position_title: str = "Backend Engineer",
    raw_text: str = "Build APIs and maintain backend services.",
    source_url: str | None = "https://example.com/jobs/1",
) -> dict:
    response = await auth_client.post(
        "/api/v1/jobs/",
        headers=auth_headers(access_token),
        json={
            "company_name": company_name,
            "position_title": position_title,
            "raw_text": raw_text,
            "source_url": source_url,
        },
    )

    assert response.status_code == 201
    return response.json()


async def test_list_jobs_returns_empty_list_initially(auth_client: AsyncClient) -> None:
    tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )

    response = await auth_client.get(
        "/api/v1/jobs/",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 200
    assert response.json() == []


async def test_list_jobs_returns_only_current_users_jobs(auth_client: AsyncClient) -> None:
    first_user_tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )
    second_user_tokens = await register_user(
        auth_client,
        email="other@example.com",
        name="Other User",
    )

    first_job = await create_job_posting(
        auth_client,
        access_token=first_user_tokens["access_token"],
        company_name="Acme",
    )
    await create_job_posting(
        auth_client,
        access_token=second_user_tokens["access_token"],
        company_name="Other Co",
    )

    response = await auth_client.get(
        "/api/v1/jobs/",
        headers=auth_headers(first_user_tokens["access_token"]),
    )

    body = response.json()
    assert response.status_code == 200
    assert len(body) == 1
    assert body[0]["id"] == first_job["id"]
    assert body[0]["company_name"] == "Acme"


async def test_create_job_returns_created_job_posting(auth_client: AsyncClient) -> None:
    tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )

    response = await auth_client.post(
        "/api/v1/jobs/",
        headers=auth_headers(tokens["access_token"]),
        json={
            "company_name": "Acme",
            "position_title": "Backend Engineer",
            "raw_text": "Build APIs and maintain backend services.",
            "source_url": "https://example.com/jobs/1",
        },
    )

    body = response.json()
    assert response.status_code == 201
    assert body["id"]
    assert body["user_id"]
    assert body["company_name"] == "Acme"
    assert body["position_title"] == "Backend Engineer"
    assert body["raw_text"] == "Build APIs and maintain backend services."
    assert body["source_url"] == "https://example.com/jobs/1"
    assert body["analyzed_requirements"] is None
    assert body["created_at"]


async def test_get_job_returns_current_users_job(auth_client: AsyncClient) -> None:
    tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )
    job_posting = await create_job_posting(
        auth_client,
        access_token=tokens["access_token"],
    )

    response = await auth_client.get(
        f"/api/v1/jobs/{job_posting['id']}",
        headers=auth_headers(tokens["access_token"]),
    )

    body = response.json()
    assert response.status_code == 200
    assert body["id"] == job_posting["id"]
    assert body["company_name"] == job_posting["company_name"]
    assert body["position_title"] == job_posting["position_title"]
    assert body["raw_text"] == job_posting["raw_text"]


async def test_get_job_for_another_user_returns_forbidden(auth_client: AsyncClient) -> None:
    owner_tokens = await register_user(
        auth_client,
        email="owner@example.com",
        name="Owner",
    )
    other_tokens = await register_user(
        auth_client,
        email="other@example.com",
        name="Other User",
    )
    job_posting = await create_job_posting(
        auth_client,
        access_token=owner_tokens["access_token"],
    )

    response = await auth_client.get(
        f"/api/v1/jobs/{job_posting['id']}",
        headers=auth_headers(other_tokens["access_token"]),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Forbidden"


async def test_get_missing_job_returns_not_found(auth_client: AsyncClient) -> None:
    tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )

    response = await auth_client.get(
        "/api/v1/jobs/missing-job-id",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Job posting not found"


async def test_update_job_company_name_only_preserves_other_fields(
    auth_client: AsyncClient,
) -> None:
    tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )
    job_posting = await create_job_posting(
        auth_client,
        access_token=tokens["access_token"],
        company_name="Old Co",
        position_title="Backend Engineer",
        raw_text="Original job description",
        source_url="https://example.com/jobs/old",
    )

    response = await auth_client.put(
        f"/api/v1/jobs/{job_posting['id']}",
        headers=auth_headers(tokens["access_token"]),
        json={"company_name": "New Co"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["company_name"] == "New Co"
    assert body["position_title"] == "Backend Engineer"
    assert body["raw_text"] == "Original job description"
    assert body["source_url"] == "https://example.com/jobs/old"
    assert body["analyzed_requirements"] is None


async def test_delete_job_removes_job_posting(auth_client: AsyncClient) -> None:
    tokens = await register_user(
        auth_client,
        email="user@example.com",
        name="Test User",
    )
    job_posting = await create_job_posting(
        auth_client,
        access_token=tokens["access_token"],
    )

    delete_response = await auth_client.delete(
        f"/api/v1/jobs/{job_posting['id']}",
        headers=auth_headers(tokens["access_token"]),
    )
    get_response = await auth_client.get(
        f"/api/v1/jobs/{job_posting['id']}",
        headers=auth_headers(tokens["access_token"]),
    )

    assert delete_response.status_code == 204
    assert delete_response.content == b""
    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Job posting not found"


async def test_jobs_endpoints_require_authentication(auth_client: AsyncClient) -> None:
    create_response = await auth_client.post(
        "/api/v1/jobs/",
        json={
            "company_name": "Acme",
            "position_title": "Backend Engineer",
            "raw_text": "Build APIs and maintain backend services.",
        },
    )
    list_response = await auth_client.get("/api/v1/jobs/")
    get_response = await auth_client.get("/api/v1/jobs/missing-job-id")
    update_response = await auth_client.put(
        "/api/v1/jobs/missing-job-id",
        json={"company_name": "Updated Co"},
    )
    delete_response = await auth_client.delete("/api/v1/jobs/missing-job-id")

    for response in [
        create_response,
        list_response,
        get_response,
        update_response,
        delete_response,
    ]:
        assert response.status_code == 401
        assert response.json()["detail"] == "Not authenticated"
