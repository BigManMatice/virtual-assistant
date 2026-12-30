"""Audit trail service — append-only security and action history.

Every state transition, approval decision, tool execution, and agent action is
recorded as an AuditEvent so NOVA remains fully auditable.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from nova.database import get_session
from nova.models.audit_event import AuditEvent


class AuditService:
    """Append-only audit event logger."""

    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = get_session()
        return self._session

    def log_event(
        self,
        *,
        mission_id: UUID | None = None,
        task_id: UUID | None = None,
        actor_type: str,
        actor_id: str,
        event_type: str,
        target_type: str | None = None,
        target_id: str | None = None,
        policy_decision: str | None = None,
        result: str,
        metadata_redacted: dict[str, Any] | None = None,
    ) -> AuditEvent:
        """Create and persist an audit event."""
        event = AuditEvent(
            mission_id=mission_id,
            task_id=task_id,
            actor_type=actor_type,
            actor_id=actor_id,
            event_type=event_type,
            target_type=target_type,
            target_id=target_id,
            policy_decision=policy_decision,
            result=result,
            metadata_redacted=metadata_redacted,
        )
        self.session.add(event)
        self.session.commit()
        self.session.refresh(event)
        return event

    def log_state_transition(
        self,
        *,
        mission_id: UUID | None = None,
        task_id: UUID | None = None,
        actor_type: str,
        actor_id: str,
        event_type: str,
        from_status: str | None,
        to_status: str,
        result: str = "ok",
    ) -> AuditEvent:
        """Log a state machine transition."""
        return self.log_event(
            mission_id=mission_id,
            task_id=task_id,
            actor_type=actor_type,
            actor_id=actor_id,
            event_type=event_type,
            target_type="status_transition",
            target_id=f"{from_status}->{to_status}" if from_status else to_status,
            policy_decision=None,
            result=result,
            metadata_redacted={
                "from_status": from_status,
                "to_status": to_status,
            },
        )

    def log_approval_decision(
        self,
        *,
        mission_id: UUID | None = None,
        task_id: UUID | None = None,
        decided_by: str,
        decision: str,
        reason: str | None = None,
    ) -> AuditEvent:
        """Log an approval decision."""
        return self.log_event(
            mission_id=mission_id,
            task_id=task_id,
            actor_type="user",
            actor_id=decided_by,
            event_type="approval_decision",
            target_type="approval",
            target_id=str(task_id) if task_id else None,
            policy_decision=decision,
            result="ok",
            metadata_redacted={"decision": decision, "reason": reason},
        )

    def log_tool_execution(
        self,
        *,
        mission_id: UUID | None = None,
        task_id: UUID | None = None,
        actor_type: str = "agent",
        actor_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        ok: bool,
        output: Any = None,
        error: str | None = None,
    ) -> AuditEvent:
        """Log a tool execution."""
        return self.log_event(
            mission_id=mission_id,
            task_id=task_id,
            actor_type=actor_type,
            actor_id=actor_id,
            event_type="tool_execution",
            target_type="tool",
            target_id=tool_name,
            policy_decision=None,
            result="ok" if ok else "error",
            metadata_redacted={
                "tool": tool_name,
                "arguments": arguments,
                "ok": ok,
                "output": str(output)[:500] if output is not None else None,
                "error": error,
            },
        )

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None
