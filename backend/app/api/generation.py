from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.experience import Experience
from app.models.generation import Generation, GenerationStatus
from app.models.job_posting import JobPosting
from app.models.user import User
from app.schemas.generation import (
    GenerationListResponse,
    GenerationRequest,
    GenerationResponse,
)
from app.services.pipeline import CoverLetterPipeline

router = APIRouter()


@router.post("/", response_model=GenerationResponse, status_code=status.HTTP_201_CREATED)
async def create_generation(
    payload: GenerationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GenerationResponse:
    await _get_owned_job_posting(db, payload.job_posting_id, current_user.id)
    selected_experience_ids = await _resolve_selected_experience_ids(db, payload, current_user.id)

    generation = Generation(
        user_id=current_user.id,
        job_posting_id=str(payload.job_posting_id),
        question_type=payload.question_type,
        template_variant=payload.template_variant or "auto",
        tone=payload.tone,
        char_limit=payload.char_limit,
        selected_experience_ids=selected_experience_ids,
        status=GenerationStatus.PENDING,
    )
    db.add(generation)
    await db.commit()
    await db.refresh(generation)

    await CoverLetterPipeline().run(str(generation.id), db)
    await db.refresh(generation)
    return GenerationResponse.model_validate(generation)


@router.get("/", response_model=GenerationListResponse)
async def list_generations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GenerationListResponse:
    result = await db.execute(
        select(Generation)
        .where(Generation.user_id == current_user.id)
        .order_by(Generation.created_at.desc())
    )
    generations = list(result.scalars().all())
    return GenerationListResponse(
        items=[GenerationResponse.model_validate(item) for item in generations],
        total=len(generations),
    )


@router.get("/{generation_id}", response_model=GenerationResponse)
async def get_generation(
    generation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GenerationResponse:
    generation = await _get_owned_generation(db, generation_id, current_user.id)
    return GenerationResponse.model_validate(generation)


@router.delete("/{generation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_generation(
    generation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    generation = await _get_owned_generation(db, generation_id, current_user.id)
    await db.delete(generation)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _get_owned_job_posting(
    db: AsyncSession,
    job_posting_id: UUID,
    user_id: str,
) -> JobPosting:
    result = await db.execute(
        select(JobPosting).where(
            JobPosting.id == str(job_posting_id),
            JobPosting.user_id == user_id,
        )
    )
    job_posting = result.scalar_one_or_none()
    if job_posting is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job posting not found",
        )
    return job_posting


async def _resolve_selected_experience_ids(
    db: AsyncSession,
    payload: GenerationRequest,
    user_id: str,
) -> list[str]:
    if payload.experience_ids is not None:
        requested_ids = [str(experience_id) for experience_id in payload.experience_ids]
        unique_ids = set(requested_ids)
        result = await db.execute(
            select(Experience.id).where(
                Experience.user_id == user_id,
                Experience.deleted_at.is_(None),
                Experience.id.in_(unique_ids),
            )
        )
        found_ids = {experience_id for experience_id in result.scalars().all()}
        if len(found_ids) != len(unique_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Experience not found",
            )
        return requested_ids

    result = await db.execute(
        select(Experience.id)
        .where(Experience.user_id == user_id, Experience.deleted_at.is_(None))
        .order_by(Experience.created_at.desc())
        .limit(3)
    )
    return [experience_id for experience_id in result.scalars().all()]


async def _get_owned_generation(
    db: AsyncSession,
    generation_id: UUID,
    user_id: str,
) -> Generation:
    result = await db.execute(
        select(Generation).where(
            Generation.id == str(generation_id),
            Generation.user_id == user_id,
        )
    )
    generation = result.scalar_one_or_none()
    if generation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation not found",
        )
    return generation
