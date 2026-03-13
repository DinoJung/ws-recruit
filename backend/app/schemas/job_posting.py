from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class JobPostingCreate(BaseModel):
    company_name: str
    position_title: str
    raw_text: str
    source_url: str | None = None


class JobPostingUpdate(BaseModel):
    company_name: str | None = None
    position_title: str | None = None
    raw_text: str | None = None
    source_url: str | None = None


class JobPostingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    company_name: str
    position_title: str
    raw_text: str
    analyzed_requirements: dict[str, Any] | None
    source_url: str | None
    created_at: datetime
