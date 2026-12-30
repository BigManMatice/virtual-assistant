"""Artifact model — output file or report."""

import uuid
from sqlalchemy import String, ForeignKey, JSON, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel


class Artifact(BaseModel):
    """Output file or report produced by a task or mission."""

    mission_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("missions.id"), nullable=False, index=True
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tasks.id"), nullable=True, index=True
    )
    path_or_uri: Mapped[str] = mapped_column(String(1024), nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    media_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    classification: Mapped[str] = mapped_column(String(64), default="internal", nullable=False)

    # Relationships
    mission: Mapped["Mission"] = relationship("Mission", back_populates="artifacts")
    task: Mapped["Task | None"] = relationship("Task", back_populates="artifacts")

    def __repr__(self) -> str:
        return f"<Artifact(id={self.id}, path={self.path_or_uri})>"
