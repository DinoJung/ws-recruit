from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.experience import ExperienceCreate, ExperienceResponse, ExperienceUpdate
from app.services import experience_service

router = APIRouter(prefix="/experiences", tags=["experiences"])


@router.get("/", response_model=list[ExperienceResponse])
async def list_experiences(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ExperienceResponse]:
    experiences = await experience_service.list_by_user(db, current_user)
    return [ExperienceResponse.model_validate(experience) for experience in experiences]


@router.post("/", response_model=ExperienceResponse, status_code=status.HTTP_201_CREATED)
async def create_experience(
    payload: ExperienceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExperienceResponse:
    experience = await experience_service.create(db, current_user, payload)
    return ExperienceResponse.model_validate(experience)


@router.get("/{experience_id}", response_model=ExperienceResponse)
async def get_experience(
    experience_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExperienceResponse:
    experience = await experience_service.get_by_id(db, experience_id, current_user)
    return ExperienceResponse.model_validate(experience)


@router.put("/{experience_id}", response_model=ExperienceResponse)
async def update_experience(
    experience_id: str,
    payload: ExperienceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExperienceResponse:
    experience = await experience_service.update(db, experience_id, current_user, payload)
    return ExperienceResponse.model_validate(experience)


@router.delete("/{experience_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(
    experience_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    await experience_service.soft_delete(db, experience_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
