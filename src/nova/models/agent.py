"""Agent model — specialist definition and runtime identity."""

import uuid
from sqlalchemy import String, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel


class Agent(BaseModel):
    """Specialist definition and runtime identity."""

    department_id: Mapped[uuid.UUID | None] = mapped_column(
        nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(128), nullable=False)
    system_profile_version: Mapped[str] = mapped_column(String(64), default="1.0", nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    concurrency_limit: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    def __repr__(self) -> str:
        return f"<Agent(id={self.id}, name={self.name}, role={self.role})>"
