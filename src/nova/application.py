"""Application orchestration for NOVA."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from nova.agent.service import AgentService, SupervisorTeam
from nova.approval.service import ApprovalEngine
from nova.dashboard import dashboard_runtime
from nova.llm.adapter import default_adapter
from nova.models.approval import Approval
from nova.models.enums import ApprovalStatus, MissionStatus, TaskStatus
from nova.models.mission import Mission
from nova.models.task import Task
from nova.queue import QueueService
from nova.services.artifact import ArtifactService
from nova.services.audit import AuditService
from nova.services.base import BaseService


class NovaNotFoundError(ValueError):
    """Raised when a referenced NOVA resource does not exist."""


class NovaConflictError(ValueError):
    """Raised when an operation is not allowed in the current state."""


class NovaApplication(BaseService):
    """Coordinates missions, approvals, queue processing, chat and artifacts."""

    def __init__(self, session: Session) -> None:
        super().__init__(session)
        self.agents = AgentService(session=session, adapter=default_adapter)
        self.approvals = ApprovalEngine(session=session)
        self.artifacts = ArtifactService(session=session)
        self.audit = AuditService(session=session)
        self.queue = QueueService(session=session)
        self.supervisor = SupervisorTeam(adapter=default_adapter)

    def create_mission(
        self,
        title: str,
        objective: str,
        requester_id: str,
        priority: str = "normal",
        risk_class: str = "medium",
        auto_plan: bool = True,
    ) -> Mission:
        try:
            parsed_requester_id = UUID(requester_id)
        except ValueError as exc:
            raise NovaConflictError("requester_id must be a UUID") from exc

        mission = Mission(
            title=title,
            objective=objective,
            requester_id=parsed_requester_id,
            priority=priority,
            risk_class=risk_class,
            status=MissionStatus.DRAFT,
        )
        self.session.add(mission)
        self.session.flush()

        task = Task(
            mission_id=mission.id,
            title=f"Execute: {title}",
            objective=objective,
            status=TaskStatus.PENDING,
            risk_class=risk_class,
            timeout_seconds=900,
        )
        self.session.add(task)
        self.audit.log_event(
            mission_id=mission.id,
            actor_type="user",
            actor_id=str(parsed_requester_id),
            event_type="mission_created",
            target_type="mission",
            target_id=str(mission.id),
            result="ok",
            metadata_redacted={
                "title": title,
                "priority": priority,
                "risk_class": risk_class,
            },
        )
        self.session.commit()
        self.session.refresh(mission)
        if auto_plan:
            self.plan_mission(str(mission.id))
            self.start_mission(str(mission.id))
        return mission

    def get_mission(self, mission_id: str) -> dict[str, Any]:
        try:
            uid = UUID(mission_id)
        except ValueError as exc:
            raise NovaConflictError("Invalid mission id") from exc

        mission = self.session.query(Mission).filter_by(id=uid).first()
        if mission is None:
            raise NovaNotFoundError("Mission not found")

        artifacts = self.artifacts.list_artifacts(mission.id)
        return {
            "id": str(mission.id),
            "title": mission.title,
            "objective": mission.objective,
            "status": mission.status.value,
            "priority": mission.priority,
            "risk_class": mission.risk_class,
            "tasks": [
                {
                    "id": str(task.id),
                    "title": task.title,
                    "objective": task.objective,
                    "status": task.status.value,
                    "risk_class": task.risk_class,
                    "output_json": task.output_json,
                    "acceptance_criteria": task.acceptance_criteria,
                }
                for task in mission.tasks
            ],
            "artifacts": [
                {
                    "id": str(artifact.id),
                    "path_or_uri": artifact.path_or_uri,
                    "media_type": artifact.media_type,
                    "size_bytes": artifact.size_bytes,
                    "sha256": artifact.sha256,
                    "classification": artifact.classification,
                    "created_at": (
                        artifact.created_at.isoformat()
                        if artifact.created_at
                        else None
                    ),
                }
                for artifact in artifacts
            ],
        }

    def decide_task_approval(
        self,
        task_id: str,
        decision: str,
        decided_by: str | None,
        reason: str | None,
    ) -> dict[str, Any]:
        try:
            uid = UUID(task_id)
        except ValueError as exc:
            raise NovaConflictError("Invalid task id") from exc

        task = self.session.query(Task).filter_by(id=uid).first()
        if task is None:
            raise NovaNotFoundError("Task not found")

        approval = (
            self.session.query(Approval)
            .filter_by(task_id=uid, decision=ApprovalStatus.PENDING)
            .first()
        )
        if approval is None:
            raise NovaNotFoundError("No pending approval for this task")

        if decision not in {"approve", "reject"}:
            raise NovaConflictError("decision must be 'approve' or 'reject'")

        approval_status = (
            ApprovalStatus.APPROVED
            if decision == "approve"
            else ApprovalStatus.REJECTED
        )
        result = self.approvals.decide(
            approval_id=approval.id,
            decision=approval_status,
            decided_by=decided_by,
            decision_reason=reason,
        )
        if result is None:
            raise NovaConflictError("Approval could not be decided")

        if approval_status == ApprovalStatus.APPROVED:
            if task.status == TaskStatus.WAITING_APPROVAL:
                task.transition(TaskStatus.READY)
                self.session.add(task)
                self.session.commit()

        self.audit.log_approval_decision(
            mission_id=task.mission_id,
            task_id=task.id,
            decided_by=decided_by or "system",
            decision=approval_status.value,
            reason=reason,
        )
        return {
            "approval_id": str(result.id),
            "decision": result.decision.value,
            "decided_by": result.decided_by,
        }

    def process_queue(self) -> dict[str, Any]:
        runtime = dashboard_runtime.status()
        if runtime["paused"] or runtime["emergency_stopped"]:
            return {
                "processed": False,
                "task_status": "paused",
                "output": {
                    "paused": True,
                    "reason": "Emergency stop" if runtime["emergency_stopped"] else "NOVA paused",
                },
            }
        task = self.queue.dequeue()
        if task is None:
            return {"processed": False}

        task.transition(TaskStatus.RUNNING)
        self.session.add(task)
        self.session.commit()
        mission = task.mission
        if mission and mission.status == MissionStatus.QUEUED:
            mission.transition(MissionStatus.RUNNING)
            self.session.add(mission)
            self.session.commit()
        self.audit.log_state_transition(
            mission_id=task.mission_id,
            task_id=task.id,
            actor_type="system",
            actor_id="scheduler",
            event_type="task_started",
            from_status="leased",
            to_status="running",
        )

        pending_approval = self.approvals.gate_task(task)
        if pending_approval is not None:
            task.transition(TaskStatus.WAITING_APPROVAL)
            self.session.add(task)
            self.session.commit()
            self.audit.log_state_transition(
                mission_id=task.mission_id,
                task_id=task.id,
                actor_type="system",
                actor_id="scheduler",
                event_type="task_waiting_approval",
                from_status="running",
                to_status="waiting_approval",
            )
            return {
                "processed": True,
                "task_id": str(task.id),
                "task_status": task.status.value,
                "output": {
                    "approval_required": True,
                    "approval_id": str(pending_approval.id),
                    "action_summary": pending_approval.action_summary,
                },
            }

        try:
            result = self.agents.execute_task(
                task,
                agent=self.agents.agent_for_task(task),
            )
            if result.get("passes", True):
                self.queue.complete(task, output=result)
                mission = task.mission
                if mission:
                    remaining = [
                        item
                        for item in mission.tasks
                        if item.status not in (
                            TaskStatus.SUCCEEDED,
                            TaskStatus.PERMANENT_FAILURE,
                            TaskStatus.CANCELLED,
                        )
                    ]
                    if not remaining and mission.status in (
                        MissionStatus.RUNNING,
                        MissionStatus.VERIFYING,
                    ):
                        mission.transition(MissionStatus.COMPLETED)
                        self.session.add(mission)
                        self.session.commit()
                self.artifacts.store_artifact(
                    mission_id=task.mission_id,
                    task_id=task.id,
                    path_or_uri=f"tasks/{task.id}/output.txt",
                    media_type="text/plain",
                    classification="internal",
                )
                return {
                    "processed": True,
                    "task_id": str(task.id),
                    "task_status": TaskStatus.SUCCEEDED.value,
                    "output": result,
                }

            self.queue.fail(
                task,
                error_code="evaluation_failed",
                retryable=True,
                output=result,
            )
            self.audit.log_state_transition(
                mission_id=task.mission_id,
                task_id=task.id,
                actor_type="system",
                actor_id="scheduler",
                event_type="task_failed",
                from_status="running",
                to_status="retryable_failure",
                result="evaluation_failed",
            )
            return {
                "processed": True,
                "task_id": str(task.id),
                "task_status": TaskStatus.RETRYABLE_FAILURE.value,
                "output": result,
            }
        except Exception as exc:  # noqa: BLE001
            self.queue.fail(
                task,
                error_code=type(exc).__name__,
                retryable=True,
            )
            self.audit.log_state_transition(
                mission_id=task.mission_id,
                task_id=task.id,
                actor_type="system",
                actor_id="scheduler",
                event_type="task_failed",
                from_status="running",
                to_status="retryable_failure",
                result="error",
            )
            return {
                "processed": True,
                "task_id": str(task.id),
                "task_status": TaskStatus.RETRYABLE_FAILURE.value,
                "output": {"error": str(exc)},
            }

    def plan_mission(self, mission_id: str) -> dict[str, Any]:
        try:
            uid = UUID(mission_id)
        except ValueError as exc:
            raise NovaConflictError("Invalid mission id") from exc

        mission = self.session.query(Mission).filter_by(id=uid).first()
        if mission is None:
            raise NovaNotFoundError("Mission not found")

        tasks = self.agents.plan_mission(
            mission_id=mission.id,
            mission_title=mission.title,
            mission_objective=mission.objective,
        )
        return {
            "mission_id": str(mission.id),
            "status": mission.status.value,
            "task_count": len(tasks),
            "tasks": [
                {
                    "id": str(task.id),
                    "title": task.title,
                    "objective": task.objective,
                    "status": task.status.value,
                    "acceptance_criteria": task.acceptance_criteria,
                }
                for task in tasks
            ],
        }

    def start_mission(self, mission_id: str) -> dict[str, Any]:
        try:
            uid = UUID(mission_id)
        except ValueError as exc:
            raise NovaConflictError("Invalid mission id") from exc
        mission = self.session.query(Mission).filter_by(id=uid).first()
        if mission is None:
            raise NovaNotFoundError("Mission not found")
        if mission.status not in (
            MissionStatus.DRAFT,
            MissionStatus.PLANNED,
            MissionStatus.QUEUED,
        ):
            raise NovaConflictError(
                f"Mission cannot be started from {mission.status.value}"
            )

        if mission.status == MissionStatus.DRAFT:
            mission.transition(MissionStatus.PLANNED)
        if mission.status == MissionStatus.PLANNED:
            mission.transition(MissionStatus.QUEUED)
        elif mission.status != MissionStatus.QUEUED:
            return {
                "mission_id": str(mission.id),
                "status": mission.status.value,
                "started_tasks": 0,
            }

        root_tasks = [
            task
            for task in mission.tasks
            if task.parent_task_id is None
        ]
        started_tasks = 0
        for task in root_tasks:
            if task.status == TaskStatus.PENDING:
                self.queue.enqueue(task)
                started_tasks += 1

        self.session.add(mission)
        self.session.commit()
        self.audit.log_event(
            mission_id=mission.id,
            actor_type="user",
            actor_id="system",
            event_type="mission_started",
            target_type="mission",
            target_id=str(mission.id),
            result="ok",
            metadata_redacted={"started_tasks": started_tasks},
        )
        return {
            "mission_id": str(mission.id),
            "status": mission.status.value,
            "started_tasks": started_tasks,
        }

    def chat(
        self,
        message: str,
        model: str | None,
        language: str,
    ) -> dict[str, Any]:
        del model
        result = self.supervisor.answer(message, language)
        return {
            "response": result["response"],
            "model": result["model"],
            "provider": result["provider"],
            "cost_eur": 0.0,
        }
