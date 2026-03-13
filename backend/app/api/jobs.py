from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.job_posting import (
    JobPostingCreate,
    JobPostingResponse,
    JobPostingUpdate,
)
from app.services.job_service import (
    create_job_posting,
    delete_job_posting,
    get_job_posting_by_id,
    list_job_postings_by_user,
    update_job_posting,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/", response_model=list[JobPostingResponse])
async def list_jobs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[JobPostingResponse]:
    job_postings = await list_job_postings_by_user(db, current_user.id)
    return [JobPostingResponse.model_validate(job_posting) for job_posting in job_postings]


@router.post("/", response_model=JobPostingResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobPostingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JobPostingResponse:
    job_posting = await create_job_posting(db, user_id=current_user.id, payload=payload)
    return JobPostingResponse.model_validate(job_posting)


@router.get("/{job_posting_id}", response_model=JobPostingResponse)
async def get_job(
    job_posting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JobPostingResponse:
    job_posting = await _get_owned_job_posting(db, job_posting_id, current_user.id)
    return JobPostingResponse.model_validate(job_posting)


@router.put("/{job_posting_id}", response_model=JobPostingResponse)
async def update_job(
    job_posting_id: str,
    payload: JobPostingUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JobPostingResponse:
    job_posting = await _get_owned_job_posting(db, job_posting_id, current_user.id)
    updated_job_posting = await update_job_posting(
        db,
        job_posting=job_posting,
        payload=payload,
    )
    return JobPostingResponse.model_validate(updated_job_posting)


@router.delete("/{job_posting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_posting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    job_posting = await _get_owned_job_posting(db, job_posting_id, current_user.id)
    await delete_job_posting(db, job_posting=job_posting)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _get_owned_job_posting(
    db: AsyncSession,
    job_posting_id: str,
    user_id: str,
):
    job_posting = await get_job_posting_by_id(db, job_posting_id)
    if job_posting is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job posting not found",
        )
    if job_posting.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden",
        )
    return job_posting
