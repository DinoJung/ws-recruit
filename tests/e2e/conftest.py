from __future__ import annotations

# pyright: reportMissingImports=false

import sys
from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from app.models.generation import Generation, GenerationStatus  # noqa: E402


def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _build_korean_text(question_type: str) -> str:
    templates = {
        "지원동기": (
            "귀사의 직무 목표를 분석하고 우선순위를 수립한 뒤 실행 가능한 계획으로 연결해 성과를 만든 경험을 바탕으로"
            " 지원했습니다."
        ),
        "직무역량": (
            "데이터를 구조화해 문제를 정의하고 가설을 검증하며 이해관계자와 기준을 정렬해 실행 완성도를 높였습니다."
        ),
        "팀워크": (
            "팀원과 역할을 조율하고 진행 상황을 공유하며 이슈를 빠르게 해결해 일정과 품질을 함께 지켰습니다."
        ),
    }
    target_lengths = {"지원동기": 760, "직무역량": 650, "팀워크": 550}

    base = templates[question_type]
    target = target_lengths[question_type]
    text = ""
    while len(text) < target:
        text += base
    return text[:target]


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def e2e_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    def make_override(session: AsyncSession):
        async def _override() -> AsyncGenerator[AsyncSession, None]:
            yield session

        return _override

    app.dependency_overrides[get_db] = make_override(db_session)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def register_and_login() -> Callable[[AsyncClient], Awaitable[dict[str, str]]]:
    async def _register_and_login(client: AsyncClient) -> dict[str, str]:
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": f"{uuid4()}@example.com",
                "password": "Test1234!",
                "name": "E2E User",
            },
        )
        assert response.status_code == 201
        body = response.json()
        return {
            "access_token": body["access_token"],
            "refresh_token": body["refresh_token"],
            "token_type": body["token_type"],
        }

    return _register_and_login


@pytest_asyncio.fixture
async def create_experience() -> (
    Callable[[AsyncClient, str, dict[str, object]], Awaitable[dict[str, object]]]
):
    async def _create_experience(
        client: AsyncClient,
        access_token: str,
        payload: dict[str, object],
    ) -> dict[str, object]:
        response = await client.post(
            "/api/v1/experiences/",
            headers=auth_headers(access_token),
            json=payload,
        )
        assert response.status_code == 201
        return response.json()

    return _create_experience


@pytest_asyncio.fixture
async def create_job_posting() -> (
    Callable[[AsyncClient, str, dict[str, str]], Awaitable[dict[str, object]]]
):
    async def _create_job_posting(
        client: AsyncClient,
        access_token: str,
        payload: dict[str, str],
    ) -> dict[str, object]:
        response = await client.post(
            "/api/v1/jobs/",
            headers=auth_headers(access_token),
            json=payload,
        )
        assert response.status_code == 201
        return response.json()

    return _create_job_posting


@pytest_asyncio.fixture
async def trigger_generation() -> (
    Callable[[AsyncClient, str, str, str, int, str | None], Awaitable[dict[str, object]]]
):
    async def mock_pipeline_run(
        generation_id: str,
        db: AsyncSession,
        forced_text: str | None,
    ) -> None:
        result = await db.execute(select(Generation).where(Generation.id == generation_id))
        generation = result.scalar_one()
        generation.status = GenerationStatus.COMPLETED
        generation.result_text = forced_text or _build_korean_text(generation.question_type)
        generation.pipeline_metadata = {
            "stages": {
                "analyze_job": 20,
                "match_experience": 20,
                "generate_draft": 30,
                "polish": 30,
            },
            "total_timing_ms": 100,
            "experiences_used": len(generation.selected_experience_ids or []),
        }
        generation.completed_at = datetime.now(timezone.utc)
        await db.commit()

    async def _trigger_generation(
        client: AsyncClient,
        access_token: str,
        job_posting_id: str,
        question_type: str,
        char_limit: int = 800,
        result_text_override: str | None = None,
    ) -> dict[str, object]:
        async def _mock_run(generation_id: str, db: AsyncSession) -> None:
            await mock_pipeline_run(generation_id, db, result_text_override)

        with patch(
            "app.api.generation.CoverLetterPipeline.run",
            new=AsyncMock(side_effect=_mock_run),
        ):
            response = await client.post(
                "/api/v1/generate/",
                headers=auth_headers(access_token),
                json={
                    "job_posting_id": job_posting_id,
                    "question_type": question_type,
                    "char_limit": char_limit,
                },
            )

        assert response.status_code == 201
        return response.json()

    return _trigger_generation
