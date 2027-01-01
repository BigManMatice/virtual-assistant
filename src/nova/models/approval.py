"""Approval model — time-bounded authorisation for an exact proposed action."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel
from nova.models.enums import ApprovalStatus

if TYPE_CHECKING:
    from nova.models.mission import Mission
    from nova.models.task import Task
    from nova.models.user import User


class Approval(BaseModel):
    """Exact authorisation request for an action."""

    mission_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("missions.id"), nullable=False, index=True
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tasks.id"), nullable=True, index=True
    )
    proposed_by: Mapped[str] = mapped_column(String(255), nullable=False)  # agent id
    action_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action_summary: Mapped[str] = mapped_column(String(500), nullable=False)
    risk: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    expected_impact: Mapped[str] = mapped_column(Text, nullable=False)
    reversible: Mapped[bool] = mapped_column(default=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(nullable=False)
    decision: Mapped[ApprovalStatus | None] = mapped_column(
        default=ApprovalStatus.PENDING, nullable=False, index=True
    )
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )  # user id
    decided_at: Mapped[datetime | None] = mapped_column(nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    single_use: Mapped[bool] = mapped_column(default=True, nullable=False)

    # Relationships
    mission: Mapped[Mission] = relationship("Mission", back_populates="approvals")
    task: Mapped[Task | None] = relationship("Task", back_populates="approvals")
    decided_by_user: Mapped[User | None] = relationship(
        "User", back_populates="approvals", foreign_keys=[decided_by]
    )

    def __repr__(self) -> str:
        return f"<Approval(id={self.id}, decision={self.decision})>"
