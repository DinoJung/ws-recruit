from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job_posting import JobPosting
from app.schemas.job_posting import JobPostingCreate, JobPostingUpdate


async def create_job_posting(
    db: AsyncSession,
    *,
    user_id: str,
    payload: JobPostingCreate,
) -> JobPosting:
    job_posting = JobPosting(
        user_id=user_id,
        company_name=payload.company_name,
        position_title=payload.position_title,
        raw_text=payload.raw_text,
        analyzed_requirements=None,
        source_url=payload.source_url,
    )
    db.add(job_posting)
    await db.commit()
    await db.refresh(job_posting)
    return job_posting


async def get_job_posting_by_id(db: AsyncSession, job_posting_id: str) -> JobPosting | None:
    result = await db.execute(
        select(JobPosting).where(JobPosting.id == job_posting_id)
    )
    return result.scalar_one_or_none()


async def list_job_postings_by_user(db: AsyncSession, user_id: str) -> list[JobPosting]:
    result = await db.execute(
        select(JobPosting)
        .where(JobPosting.user_id == user_id)
        .order_by(JobPosting.created_at.desc())
    )
    return list(result.scalars().all())


async def update_job_posting(
    db: AsyncSession,
    *,
    job_posting: JobPosting,
    payload: JobPostingUpdate,
) -> JobPosting:
    updates = payload.model_dump(exclude_unset=True)
    for field_name, value in updates.items():
        setattr(job_posting, field_name, value)

    await db.commit()
    await db.refresh(job_posting)
    return job_posting


async def delete_job_posting(db: AsyncSession, *, job_posting: JobPosting) -> None:
    await db.delete(job_posting)
    await db.commit()
