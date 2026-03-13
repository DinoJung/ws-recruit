from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, generate_uuid

if TYPE_CHECKING:
    from app.models.experience import Experience
    from app.models.generation import Generation
    from app.models.job_posting import JobPosting


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    experiences: Mapped[list[Experience]] = relationship(
        "Experience", back_populates="user", cascade="all, delete-orphan"
    )
    job_postings: Mapped[list[JobPosting]] = relationship(
        "JobPosting", back_populates="user", cascade="all, delete-orphan"
    )
    generations: Mapped[list[Generation]] = relationship(
        "Generation", back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
