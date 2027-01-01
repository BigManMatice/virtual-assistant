"""TaskAttempt model — one execution attempt of a task."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel
from nova.models.enums import TaskAttemptOutcome

if TYPE_CHECKING:
    from nova.models.task import Task


class TaskAttempt(BaseModel):
    """One execution attempt of a task."""

    task_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tasks.id"), nullable=False, index=True
    )
    agent_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    outcome: Mapped[TaskAttemptOutcome | None] = mapped_column(nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    token_in: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    token_out: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_eur: Mapped[float] = mapped_column(default=0.0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Relationships
    task: Mapped[Task] = relationship("Task", back_populates="attempts")

    def __repr__(self) -> str:
        return f"<TaskAttempt(id={self.id}, task_id={self.task_id}, outcome={self.outcome})>"
