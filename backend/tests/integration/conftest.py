from __future__ import annotations

from collections.abc import AsyncGenerator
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


def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


@pytest_asyncio.fixture
async def integration_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    def make_override(session: AsyncSession):
        async def _override() -> AsyncGenerator[AsyncSession, None]:
            yield session

        return _override

    app.dependency_overrides[get_db] = make_override(db_session)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
    app.dependency_overrides.clear()


async def register_and_login(
    client: AsyncClient,
    email: str | None = None,
    password: str = "Test1234!",
) -> dict[str, str]:
    """Helper: register user + return tokens dict"""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email or f"{uuid4()}@example.com",
            "password": password,
            "name": "Integration User",
        },
    )
    assert response.status_code == 201
    body = response.json()
    return {
        "access_token": body["access_token"],
        "refresh_token": body["refresh_token"],
        "token_type": body["token_type"],
    }


async def create_experiences(
    client: AsyncClient,
    access_token: str,
    count: int = 3,
) -> list[dict]:
    """Helper: create N experiences with 3C4P data, return list of dicts"""
    created: list[dict] = []
    headers = auth_headers(access_token)
    for index in range(count):
        response = await client.post(
            "/api/v1/experiences/",
            headers=headers,
            json={
                "title": f"통합 테스트 경험 {index + 1}",
                "description": f"지원 직무 연관 경험 설명 {index + 1}",
                "three_c": {
                    "customer": f"고객 문제 정의 {index + 1}",
                    "company": f"조직 과제 정리 {index + 1}",
                    "competitor": f"경쟁사 비교 분석 {index + 1}",
                },
                "four_p": {
                    "product": f"제품 개선 실행 {index + 1}",
                    "price": f"자원 효율화 {index + 1}",
                    "place": f"적용 맥락 {index + 1}",
                    "promotion": f"확산 전략 {index + 1}",
                },
                "tags": ["integration", f"exp-{index + 1}"],
            },
        )
        assert response.status_code == 201
        created.append(response.json())
    return created


async def create_job_posting(
    client: AsyncClient,
    access_token: str,
    company_name: str = "삼성전자",
    position_title: str = "Backend Engineer",
    raw_text: str = "백엔드 API 개발 및 서비스 안정화 담당",
) -> dict:
    """Helper: create a job posting, return dict"""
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


async def mock_pipeline_run(generation_id: str, db: AsyncSession) -> None:
    result = await db.execute(select(Generation).where(Generation.id == generation_id))
    generation = result.scalar_one()
    generation.status = "completed"
    generation.result_text = "삼성전자에 지원하게 된 동기는..."
    generation.pipeline_metadata = {
        "stages": {
            "analyze_job": 100,
            "match_experience": 50,
            "generate_draft": 200,
            "polish": 80,
        },
        "total_timing_ms": 430,
    }
    generation.completed_at = datetime.now(UTC)
    await db.commit()


async def trigger_generation(
    client: AsyncClient,
    access_token: str,
    job_posting_id: str,
    question_type: str,
    char_limit: int = 800,
    experience_ids: list[str] | None = None,
) -> dict:
    """Helper: trigger generation with mocked pipeline, return dict"""
    payload: dict[str, object] = {
        "job_posting_id": job_posting_id,
        "question_type": question_type,
        "char_limit": char_limit,
    }
    if experience_ids is not None:
        payload["experience_ids"] = experience_ids

    with patch(
        "app.api.generation.CoverLetterPipeline.run",
        new=AsyncMock(side_effect=mock_pipeline_run),
    ):
        response = await client.post(
            "/api/v1/generate/",
            headers=auth_headers(access_token),
            json=payload,
        )

    assert response.status_code == 201
    return response.json()
