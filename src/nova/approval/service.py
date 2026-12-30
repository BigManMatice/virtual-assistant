"""Approval engine — gates task execution behind human-approved authorisations.

Each approval is bound to a canonical sha256 action hash describing the exact
action to be authorised. A task may not proceed past WAITING_APPROVAL until an
APPROVED approval exists for it.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from nova.database import get_session
from nova.models.approval import Approval
from nova.models.enums import ApprovalStatus, RiskClass
from nova.models.mission import Mission
from nova.models.task import Task

logger = logging.getLogger("nova.approval")


def _as_uuid(value: Any) -> UUID:
    """Coerce a value to a UUID, handling strings returned by SQLite."""
    if isinstance(value, UUID):
        return value
    return UUID(str(value))

DEFAULT_TTL_SECONDS = 3600  # 1 hour


class ApprovalEngine:
    """Create, decide, and check approvals for tasks."""

    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = get_session()
        return self._session

    @staticmethod
    def action_hash(action_summary: str, payload: dict[str, Any] | None = None) -> str:
        """Canonical sha256 hash of the exact action to be authorised."""
        canon = json.dumps(
            {"action_summary": action_summary, "payload": payload or {}},
            sort_keys=True,
        )
        return hashlib.sha256(canon.encode("utf-8")).hexdigest()

    def create_approval(
        self,
        mission: Mission,
        task: Task,
        action_summary: str,
        payload: dict[str, Any] | None = None,
        risk: str = RiskClass.R1_REVERSIBLE_LOCAL,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
        proposed_by: str = "system",
    ) -> Approval:
        """Create a PENDING approval for a task action."""
        action_hash = self.action_hash(action_summary, payload)
        # Keep naive local time so SQLite round-trips match datetime.now()
        expires_at = datetime.now() + timedelta(seconds=ttl_seconds)

        approval = Approval(
            mission_id=_as_uuid(mission.id),
            task_id=_as_uuid(task.id),
            proposed_by=proposed_by,
            action_hash=action_hash,
            action_summary=action_summary,
            risk=risk,
            reason=f"Approval required for task '{task.title}'",
            expected_impact="Executes action: " + action_summary,
            reversible=risk == RiskClass.R1_REVERSIBLE_LOCAL,
            expires_at=expires_at,
            decision=ApprovalStatus.PENDING,
            single_use=True,
        )
        self.session.add(approval)
        self.session.commit()
        self.session.refresh(approval)
        logger.info(
            "Created approval %s for task %s (hash %s, risk %s)",
            approval.id,
            task.id,
            action_hash[:12],
            risk,
        )
        return approval

    def is_approved(self, task: Task) -> bool:
        """Return True if an APPROVED, non-expired approval exists for the task."""
        # SQLite round-trips naive datetimes; compare against naive now()
        now = datetime.now()
        approval = (
            self.session.query(Approval)
            .filter_by(task_id=_as_uuid(task.id), decision=ApprovalStatus.APPROVED)
            .first()
        )
        if approval is None:
            return False
        if approval.expires_at and approval.expires_at < now:
            return False
        return True

    def decide(
        self,
        approval_id: Any,
        decision: ApprovalStatus,
        decided_by: str | None = None,
        decision_reason: str | None = None,
    ) -> Approval | None:
        """Approve or reject an approval by id (UUID or int)."""
        approval = (
            self.session.query(Approval)
            .filter_by(id=_as_uuid(approval_id))
            .first()
        )
        if approval is None:
            return None
        if approval.decision != ApprovalStatus.PENDING:
            logger.warning(
                "Approval %s already decided (%s)", approval.id, approval.decision
            )
            return approval
        # SQLite returns naive datetimes; compare against naive now()
        if approval.expires_at and approval.expires_at < datetime.now():
            approval.decision = ApprovalStatus.EXPIRED
            self.session.add(approval)
            self.session.commit()
            return approval

        approval.decision = decision
        approval.decided_by = _as_uuid(decided_by) if decided_by else None
        approval.decided_at = datetime.now(timezone.utc)
        approval.decision_reason = decision_reason
        self.session.add(approval)
        self.session.commit()
        self.session.refresh(approval)
        logger.info(
            "Approval %s decided=%s by %s", approval.id, decision, decided_by
        )
        return approval

    def gate_task(self, task: Task) -> Approval | None:
        """If a task requires approval and isn't approved yet, create a pending
        approval and return it. Return None if already approved or no approval
        needed (low risk auto-approve)."""
        low_risk = {"low", "medium", RiskClass.R0_READ_ONLY, RiskClass.R1_REVERSIBLE_LOCAL}
        if task.risk_class in low_risk:
            # Low-risk tasks auto-approve in basic mode
            return None
        if self.is_approved(task):
            return None
        # Find the parent mission
        mission = task.mission
        if mission is None:
            return None
        return self.create_approval(
            mission=mission,
            task=task,
            action_summary=f"Execute task: {task.title}",
            payload={"task_id": str(task.id), "objective": task.objective},
            risk=task.risk_class,
            proposed_by="scheduler",
        )

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None
