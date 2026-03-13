from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GenerationRequest(BaseModel):
    job_posting_id: UUID
    question_type: Literal["지원동기", "직무역량", "팀워크"]
    template_variant: str | None = None
    tone: Literal["formal", "balanced", "semi-formal"] = "balanced"
    char_limit: Literal[500, 800, 1000, 1500] = 800
    experience_ids: list[UUID] | None = None


class GenerationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    question_type: str
    template_variant: str | None = None
    tone: str
    char_limit: int
    result_text: str | None = None
    pipeline_metadata: dict | None = None
    created_at: datetime
    completed_at: datetime | None = None


class GenerationListResponse(BaseModel):
    items: list[GenerationResponse]
    total: int
