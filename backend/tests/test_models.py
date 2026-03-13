from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models import Base, GenerationStatus, ToneType
from tests.factories import (
    ExperienceFactory,
    GenerationFactory,
    JobPostingFactory,
    UserFactory,
)


@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_create_user(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    assert user.id is not None
    assert user.email is not None
    assert user.is_deleted is False


@pytest.mark.asyncio
async def test_user_soft_delete(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()

    user.deleted_at = datetime.now(UTC)
    await db_session.commit()

    assert user.is_deleted is True


@pytest.mark.asyncio
async def test_create_experience_with_3c4p(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()

    exp = ExperienceFactory.build(user_id=user.id)
    db_session.add(exp)
    await db_session.commit()
    await db_session.refresh(exp)

    assert exp.three_c is not None
    assert "customer" in exp.three_c
    assert "company" in exp.three_c
    assert "competitor" in exp.three_c
    assert exp.four_p is not None
    assert "product" in exp.four_p


@pytest.mark.asyncio
async def test_experience_soft_delete(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()

    exp = ExperienceFactory.build(user_id=user.id)
    db_session.add(exp)
    await db_session.commit()

    exp.deleted_at = datetime.now(UTC)
    await db_session.commit()

    assert exp.is_deleted is True


@pytest.mark.asyncio
async def test_create_job_posting(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()

    job = JobPostingFactory.build(user_id=user.id)
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)

    assert job.id is not None
    assert job.analyzed_requirements is None


@pytest.mark.asyncio
async def test_create_generation(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()

    job = JobPostingFactory.build(user_id=user.id)
    db_session.add(job)
    await db_session.commit()

    gen = GenerationFactory.build(user_id=user.id, job_posting_id=job.id)
    db_session.add(gen)
    await db_session.commit()
    await db_session.refresh(gen)

    assert gen.status == GenerationStatus.PENDING
    assert gen.tone == ToneType.BALANCED
    assert gen.result_text is None


@pytest.mark.asyncio
async def test_generation_status_transitions(db_session: AsyncSession) -> None:
    user = UserFactory.build()
    db_session.add(user)
    await db_session.commit()

    job = JobPostingFactory.build(user_id=user.id)
    db_session.add(job)
    await db_session.commit()

    gen = GenerationFactory.build(user_id=user.id, job_posting_id=job.id)
    db_session.add(gen)
    await db_session.commit()

    gen.status = GenerationStatus.PROCESSING
    await db_session.commit()
    assert gen.status == GenerationStatus.PROCESSING

    gen.status = GenerationStatus.COMPLETED
    gen.result_text = "생성된 자소서 내용"
    gen.completed_at = datetime.now(UTC)
    await db_session.commit()

    assert gen.status == GenerationStatus.COMPLETED
    assert gen.result_text is not None
