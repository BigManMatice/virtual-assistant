"""AuditEvent model — security and action history."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel

if TYPE_CHECKING:
    from nova.models.mission import Mission
    from nova.models.task import Task


class AuditEvent(BaseModel):
    """Security-relevant action history — append-only."""

    mission_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("missions.id"), nullable=True, index=True
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tasks.id"), nullable=True, index=True
    )
    actor_type: Mapped[str] = mapped_column(String(64), nullable=False)  # agent, user, system
    actor_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    target_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    policy_decision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result: Mapped[str] = mapped_column(String(64), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    metadata_redacted: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Relationships
    mission: Mapped[Mission | None] = relationship("Mission", back_populates="audit_events")
    task: Mapped[Task | None] = relationship("Task", back_populates="audit_events")

    __table_args__ = (
        {"sqlite_autoincrement": True},
    )

    def __repr__(self) -> str:
        return f"<AuditEvent(id={self.id}, event_type={self.event_type}, result={self.result})>"
