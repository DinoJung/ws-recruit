from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ThreeCData(BaseModel):
    customer: str
    company: str
    competitor: str


class FourPData(BaseModel):
    product: str
    price: str
    place: str
    promotion: str


class ExperienceCreate(BaseModel):
    title: str
    description: str | None = None
    three_c: ThreeCData | None = None
    four_p: FourPData | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value: str | None) -> str:
        return value or ""


class ExperienceUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    three_c: ThreeCData | None = None
    four_p: FourPData | None = None
    tags: list[str] | None = None


class ExperienceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    description: str
    three_c: ThreeCData | None = None
    four_p: FourPData | None = None
    tags: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    @field_validator("description", mode="before")
    @classmethod
    def default_description(cls, value: str | None) -> str:
        return value or ""

    @field_validator("tags", mode="before")
    @classmethod
    def default_tags(cls, value: list[str] | None) -> list[str]:
        return value or []
