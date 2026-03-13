from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.experience import Experience
from app.models.user import User
from app.schemas.experience import ExperienceCreate, ExperienceUpdate


async def create(
    db: AsyncSession,
    user: User,
    payload: ExperienceCreate,
) -> Experience:
    experience = Experience(
        user_id=user.id,
        title=payload.title,
        description=payload.description or "",
        three_c=payload.three_c.model_dump() if payload.three_c is not None else None,
        four_p=payload.four_p.model_dump() if payload.four_p is not None else None,
        tags=payload.tags,
    )
    db.add(experience)
    await db.commit()
    await db.refresh(experience)
    return experience


async def get_by_id(
    db: AsyncSession,
    experience_id: str,
    user: User,
) -> Experience:
    experience = await _get_existing_experience(db, experience_id)
    _ensure_owner(experience, user)
    return experience


async def list_by_user(db: AsyncSession, user: User) -> list[Experience]:
    result = await db.execute(
        select(Experience)
        .where(Experience.user_id == user.id, Experience.deleted_at.is_(None))
        .order_by(Experience.created_at.desc())
    )
    return list(result.scalars().all())


async def update(
    db: AsyncSession,
    experience_id: str,
    user: User,
    payload: ExperienceUpdate,
) -> Experience:
    experience = await _get_existing_experience(db, experience_id)
    _ensure_owner(experience, user)

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates and updates["title"] is not None:
        experience.title = updates["title"]
    if "description" in updates:
        experience.description = updates["description"] or ""
    if "three_c" in updates:
        experience.three_c = updates["three_c"]
    if "four_p" in updates:
        experience.four_p = updates["four_p"]
    if "tags" in updates:
        experience.tags = updates["tags"] or []

    await db.commit()
    await db.refresh(experience)
    return experience


async def soft_delete(db: AsyncSession, experience_id: str, user: User) -> None:
    experience = await _get_existing_experience(db, experience_id)
    _ensure_owner(experience, user)
    experience.deleted_at = datetime.now(UTC)
    await db.commit()


async def _get_existing_experience(db: AsyncSession, experience_id: str) -> Experience:
    result = await db.execute(select(Experience).where(Experience.id == experience_id))
    experience = result.scalar_one_or_none()
    if experience is None or experience.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experience not found",
        )
    return experience


def _ensure_owner(experience: Experience, user: User) -> None:
    if experience.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden",
        )
