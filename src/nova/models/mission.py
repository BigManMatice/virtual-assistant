"""Mission model with state machine."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel, utc_now
from nova.models.enums import MissionStatus

if TYPE_CHECKING:
    from nova.models.approval import Approval
    from nova.models.artifact import Artifact
    from nova.models.audit_event import AuditEvent
    from nova.models.task import Task
    from nova.models.user import User


class Mission(BaseModel):
    """Durable objective that can contain many tasks."""

    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    requester_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    priority: Mapped[str] = mapped_column(String(32), default="normal", nullable=False)
    risk_class: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)
    status: Mapped[MissionStatus] = mapped_column(
        default=MissionStatus.DRAFT, nullable=False, index=True
    )
    deadline_at: Mapped[str | None] = mapped_column(String, nullable=True)  # stored as ISO string

    # Relationships
    requester: Mapped[User] = relationship("User", back_populates="missions")
    tasks: Mapped[list[Task]] = relationship(
        "Task", back_populates="mission", cascade="all, delete-orphan"
    )
    approvals: Mapped[list[Approval]] = relationship(
        "Approval", back_populates="mission", cascade="all, delete-orphan"
    )
    artifacts: Mapped[list[Artifact]] = relationship(
        "Artifact", back_populates="mission", cascade="all, delete-orphan"
    )
    audit_events: Mapped[list[AuditEvent]] = relationship(
        "AuditEvent", back_populates="mission", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_missions_status_created", "status", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Mission(id={self.id}, title={self.title}, status={self.status})>"

    # State machine transitions per component architecture v1 section 7.1
    ALLOWED_TRANSITIONS: dict[MissionStatus, list[MissionStatus]] = {
        MissionStatus.DRAFT: [MissionStatus.PLANNED, MissionStatus.CANCELLED],
        MissionStatus.PLANNED: [
            MissionStatus.AWAITING_APPROVAL,
            MissionStatus.QUEUED,
            MissionStatus.CANCELLED,
        ],
        MissionStatus.AWAITING_APPROVAL: [
            MissionStatus.QUEUED,
            MissionStatus.REJECTED,
            MissionStatus.CANCELLED,
        ],
        MissionStatus.QUEUED: [
            MissionStatus.RUNNING,
            MissionStatus.CANCELLED,
        ],
        MissionStatus.RUNNING: [
            MissionStatus.VERIFYING,
            MissionStatus.BLOCKED,
            MissionStatus.FAILED,
            MissionStatus.PAUSING,
        ],
        MissionStatus.VERIFYING: [
            MissionStatus.COMPLETED,
            MissionStatus.QUEUED,
            MissionStatus.FAILED,
        ],
        MissionStatus.BLOCKED: [MissionStatus.QUEUED],
        MissionStatus.FAILED: [MissionStatus.QUEUED],  # retry authorised
        MissionStatus.PAUSING: [MissionStatus.PAUSED],
        MissionStatus.PAUSED: [MissionStatus.QUEUED],  # resume
        MissionStatus.COMPLETED: [],
        MissionStatus.REJECTED: [],
        MissionStatus.CANCELLED: [],
    }

    def can_transition(self, new_status: MissionStatus) -> bool:
        """Check if a transition to new_status is allowed."""
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, [])

    def transition(self, new_status: MissionStatus) -> None:
        """Transition to a new status, raising if not allowed."""
        if not self.can_transition(new_status):
            raise ValueError(
                f"Cannot transition mission {self.id} from {self.status} to {new_status}"
            )
        self.status = new_status
        self.updated_at = utc_now()
