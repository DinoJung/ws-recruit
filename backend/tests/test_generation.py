from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.main import app
from app.models.generation import Generation


@pytest_asyncio.fixture
async def generation_client(db_session: AsyncSession):
    def make_override(session: AsyncSession):
        async def _override():
            yield session

        return _override

    app.dependency_overrides[get_db] = make_override(db_session)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
    app.dependency_overrides.clear()


def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


async def register_user(
    client: AsyncClient,
    *,
    email: str | None = None,
    name: str = "Test User",
) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email or f"{uuid4()}@example.com",
            "password": "super-secret",
            "name": name,
        },
    )

    assert response.status_code == 201
    return response.json()


async def create_job_posting(
    client: AsyncClient,
    *,
    access_token: str,
    company_name: str = "Acme",
    position_title: str = "Backend Engineer",
    raw_text: str = "Build APIs and maintain backend services.",
) -> dict:
    response = await client.post(
        "/api/v1/jobs/",
        headers=auth_headers(access_token),
        json={
            "company_name": company_name,
            "position_title": position_title,
            "raw_text": raw_text,
        },
    )

    assert response.status_code == 201
    return response.json()


async def create_experience(
    client: AsyncClient,
    *,
    access_token: str,
    title: str = "성과 개선 프로젝트",
) -> dict:
    response = await client.post(
        "/api/v1/experiences/",
        headers=auth_headers(access_token),
        json={
            "title": title,
            "description": "지원 직무와 맞닿은 경험입니다.",
            "three_c": {
                "customer": "고객 불편을 분석했습니다.",
                "company": "핵심 KPI 개선이 필요했습니다.",
                "competitor": "경쟁사 기능을 비교했습니다.",
            },
            "four_p": {
                "product": "핵심 기능을 개선했습니다.",
                "price": "2주 내 구현했습니다.",
                "place": "주요 사용자 여정에서 적용했습니다.",
                "promotion": "팀에 공유하고 확산했습니다.",
            },
            "tags": ["성과", "협업"],
        },
    )

    assert response.status_code == 201
    return response.json()


async def mock_pipeline_run(generation_id: str, db: AsyncSession) -> None:
    result = await db.execute(select(Generation).where(Generation.id == generation_id))
    generation = result.scalar_one()
    generation.status = "completed"
    generation.result_text = "저는 이 직무에 지원하게 된 동기는..."
    generation.pipeline_metadata = {"mocked": True}
    generation.completed_at = datetime.now(UTC)
    await db.commit()


async def test_create_generation_success(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)
    job_posting = await create_job_posting(
        generation_client,
        access_token=tokens["access_token"],
    )
    experience = await create_experience(
        generation_client,
        access_token=tokens["access_token"],
    )

    with patch(
        "app.api.generation.CoverLetterPipeline.run",
        new=AsyncMock(side_effect=mock_pipeline_run),
    ):
        response = await generation_client.post(
            "/api/v1/generate/",
            headers=auth_headers(tokens["access_token"]),
            json={
                "job_posting_id": job_posting["id"],
                "question_type": "지원동기",
                "tone": "balanced",
                "char_limit": 800,
                "experience_ids": [experience["id"]],
            },
        )

    body = response.json()
    assert response.status_code == 201
    assert body["id"]
    assert body["status"] == "completed"
    assert body["question_type"] == "지원동기"
    assert body["tone"] == "balanced"
    assert body["char_limit"] == 800
    assert body["result_text"] == "저는 이 직무에 지원하게 된 동기는..."
    assert body["pipeline_metadata"] == {"mocked": True}
    assert body["completed_at"] is not None


async def test_create_generation_invalid_question_type(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)
    job_posting = await create_job_posting(
        generation_client,
        access_token=tokens["access_token"],
    )

    response = await generation_client.post(
        "/api/v1/generate/",
        headers=auth_headers(tokens["access_token"]),
        json={
            "job_posting_id": job_posting["id"],
            "question_type": "성장과정",
        },
    )

    assert response.status_code == 422


async def test_create_generation_job_not_found(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)

    response = await generation_client.post(
        "/api/v1/generate/",
        headers=auth_headers(tokens["access_token"]),
        json={
            "job_posting_id": str(uuid4()),
            "question_type": "지원동기",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Job posting not found"


async def test_create_generation_job_belongs_to_other_user(
    generation_client: AsyncClient,
) -> None:
    owner_tokens = await register_user(generation_client, email="owner@example.com")
    other_tokens = await register_user(generation_client, email="other@example.com")
    other_job = await create_job_posting(
        generation_client,
        access_token=other_tokens["access_token"],
    )

    response = await generation_client.post(
        "/api/v1/generate/",
        headers=auth_headers(owner_tokens["access_token"]),
        json={
            "job_posting_id": other_job["id"],
            "question_type": "지원동기",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Job posting not found"


async def test_create_generation_experience_belongs_to_other_user(
    generation_client: AsyncClient,
) -> None:
    owner_tokens = await register_user(generation_client, email="owner2@example.com")
    other_tokens = await register_user(generation_client, email="other2@example.com")
    owner_job = await create_job_posting(
        generation_client,
        access_token=owner_tokens["access_token"],
    )
    other_experience = await create_experience(
        generation_client,
        access_token=other_tokens["access_token"],
    )

    response = await generation_client.post(
        "/api/v1/generate/",
        headers=auth_headers(owner_tokens["access_token"]),
        json={
            "job_posting_id": owner_job["id"],
            "question_type": "지원동기",
            "experience_ids": [other_experience["id"]],
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experience not found"


async def test_list_generations(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)
    job_posting = await create_job_posting(
        generation_client,
        access_token=tokens["access_token"],
    )

    with patch(
        "app.api.generation.CoverLetterPipeline.run",
        new=AsyncMock(side_effect=mock_pipeline_run),
    ):
        first_response = await generation_client.post(
            "/api/v1/generate/",
            headers=auth_headers(tokens["access_token"]),
            json={
                "job_posting_id": job_posting["id"],
                "question_type": "지원동기",
            },
        )
        second_response = await generation_client.post(
            "/api/v1/generate/",
            headers=auth_headers(tokens["access_token"]),
            json={
                "job_posting_id": job_posting["id"],
                "question_type": "직무역량",
            },
        )

    list_response = await generation_client.get(
        "/api/v1/generate/",
        headers=auth_headers(tokens["access_token"]),
    )

    first_generation = first_response.json()
    second_generation = second_response.json()
    body = list_response.json()
    assert list_response.status_code == 200
    assert body["total"] == 2
    assert len(body["items"]) == 2
    assert body["items"][0]["id"] == second_generation["id"]
    assert body["items"][1]["id"] == first_generation["id"]


async def test_get_generation_by_id(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)
    job_posting = await create_job_posting(
        generation_client,
        access_token=tokens["access_token"],
    )

    with patch(
        "app.api.generation.CoverLetterPipeline.run",
        new=AsyncMock(side_effect=mock_pipeline_run),
    ):
        create_response = await generation_client.post(
            "/api/v1/generate/",
            headers=auth_headers(tokens["access_token"]),
            json={
                "job_posting_id": job_posting["id"],
                "question_type": "팀워크",
            },
        )

    generation = create_response.json()
    response = await generation_client.get(
        f"/api/v1/generate/{generation['id']}",
        headers=auth_headers(tokens["access_token"]),
    )

    body = response.json()
    assert response.status_code == 200
    assert body["id"] == generation["id"]
    assert body["question_type"] == "팀워크"
    assert body["status"] == "completed"


async def test_get_generation_not_found(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)

    response = await generation_client.get(
        f"/api/v1/generate/{uuid4()}",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Generation not found"


async def test_delete_generation(generation_client: AsyncClient) -> None:
    tokens = await register_user(generation_client)
    job_posting = await create_job_posting(
        generation_client,
        access_token=tokens["access_token"],
    )

    with patch(
        "app.api.generation.CoverLetterPipeline.run",
        new=AsyncMock(side_effect=mock_pipeline_run),
    ):
        create_response = await generation_client.post(
            "/api/v1/generate/",
            headers=auth_headers(tokens["access_token"]),
            json={
                "job_posting_id": job_posting["id"],
                "question_type": "지원동기",
            },
        )

    generation = create_response.json()
    delete_response = await generation_client.delete(
        f"/api/v1/generate/{generation['id']}",
        headers=auth_headers(tokens["access_token"]),
    )
    get_response = await generation_client.get(
        f"/api/v1/generate/{generation['id']}",
        headers=auth_headers(tokens["access_token"]),
    )

    assert delete_response.status_code == 204
    assert delete_response.content == b""
    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Generation not found"
