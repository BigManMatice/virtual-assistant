"""Enums for NOVA domain model."""

from enum import Enum


class MissionStatus(str, Enum):
    """Mission state machine states per the component architecture."""

    DRAFT = "draft"
    PLANNED = "planned"
    AWAITING_APPROVAL = "awaiting_approval"
    REJECTED = "rejected"
    QUEUED = "queued"
    RUNNING = "running"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"
    PAUSING = "pausing"
    PAUSED = "paused"


class TaskStatus(str, Enum):
    """Task state machine states."""

    PENDING = "pending"
    READY = "ready"
    LEASED = "leased"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    RETRYABLE_FAILURE = "retryable_failure"
    PERMANENT_FAILURE = "permanent_failure"
    WAITING_APPROVAL = "waiting_approval"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class ApprovalStatus(str, Enum):
    """Approval decision states."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class RiskClass(str, Enum):
    """Action risk classes per the implementation specification."""

    R0_READ_ONLY = "r0_read_only"
    R1_REVERSIBLE_LOCAL = "r1_reversible_local"
    R2_SENSITIVE_EXTERNAL = "r2_sensitive_external"
    R3_DESTRUCTIVE_PRODUCTION = "r3_destructive_production"


class TaskAttemptOutcome(str, Enum):
    """Outcome of a task attempt."""

    SUCCESS = "success"
    FAILURE = "failure"
    RETRYABLE = "retryable"
