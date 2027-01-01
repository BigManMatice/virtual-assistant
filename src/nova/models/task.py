"""Task model with state machine."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nova.models.base import BaseModel, utc_now
from nova.models.enums import TaskStatus

if TYPE_CHECKING:
    from nova.models.approval import Approval
    from nova.models.artifact import Artifact
    from nova.models.audit_event import AuditEvent
    from nova.models.mission import Mission
    from nova.models.task_attempt import TaskAttempt


class Task(BaseModel):
    """Unit of work assigned to an agent or deterministic worker."""

    mission_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("missions.id"), nullable=False, index=True
    )
    parent_task_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tasks.id"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    assigned_agent_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    status: Mapped[TaskStatus] = mapped_column(
        default=TaskStatus.PENDING, nullable=False, index=True
    )
    risk_class: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)
    input_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    required_capabilities: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    permission_scope: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    acceptance_criteria: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    timeout_seconds: Mapped[int] = mapped_column(default=900, nullable=False)

    # Relationships
    mission: Mapped[Mission] = relationship("Mission", back_populates="tasks")
    parent_task: Mapped[Task | None] = relationship(
        "Task",
        foreign_keys=[parent_task_id],
        remote_side=lambda: [Task.id],
        back_populates="subtasks",
    )
    subtasks: Mapped[list[Task]] = relationship(
        "Task", back_populates="parent_task", cascade="all, delete-orphan"
    )
    attempts: Mapped[list[TaskAttempt]] = relationship(
        "TaskAttempt", back_populates="task", cascade="all, delete-orphan"
    )
    artifacts: Mapped[list[Artifact]] = relationship(
        "Artifact", back_populates="task", cascade="all, delete-orphan"
    )
    approvals: Mapped[list[Approval]] = relationship(
        "Approval", back_populates="task", cascade="all, delete-orphan"
    )
    audit_events: Mapped[list[AuditEvent]] = relationship(
        "AuditEvent", back_populates="task", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_tasks_mission_status", "mission_id", "status"),
        Index("ix_tasks_status_assigned", "status", "assigned_agent_id"),
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title={self.title}, status={self.status})>"

    # State machine transitions per component architecture v1 section 7.2
    ALLOWED_TRANSITIONS: dict[TaskStatus, list[TaskStatus]] = {
        TaskStatus.PENDING: [TaskStatus.READY, TaskStatus.CANCELLED],
        TaskStatus.READY: [TaskStatus.LEASED, TaskStatus.CANCELLED],
        TaskStatus.LEASED: [TaskStatus.RUNNING, TaskStatus.CANCELLED],
        TaskStatus.RUNNING: [
            TaskStatus.SUCCEEDED,
            TaskStatus.RETRYABLE_FAILURE,
            TaskStatus.PERMANENT_FAILURE,
            TaskStatus.WAITING_APPROVAL,
            TaskStatus.PAUSED,
        ],
        TaskStatus.RETRYABLE_FAILURE: [TaskStatus.READY],
        TaskStatus.PERMANENT_FAILURE: [],  # terminal
        TaskStatus.WAITING_APPROVAL: [TaskStatus.READY, TaskStatus.CANCELLED],
        TaskStatus.CANCELLED: [],  # terminal
        TaskStatus.PAUSED: [TaskStatus.READY],
        TaskStatus.SUCCEEDED: [],  # terminal
    }

    def can_transition(self, new_status: TaskStatus) -> bool:
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, [])

    def transition(self, new_status: TaskStatus) -> None:
        if not self.can_transition(new_status):
            raise ValueError(
                f"Cannot transition task {self.id} from {self.status} to {new_status}"
            )
        self.status = new_status
        self.updated_at = utc_now()
