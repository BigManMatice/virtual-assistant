"""NOVA API entry point — FastAPI application.

Endpoints:
  GET     /                          health/root message
  GET     /api/v1/health             service health check
  POST    /api/v1/missions           create a mission + root task
  GET     /api/v1/missions/{id}      get mission status, tasks, artifacts
  POST    /api/v1/tasks/{id}/approve approve or reject a task's pending approval
  POST    /api/v1/queue/process      run one queue iteration (process a task)
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from nova.agent.service import AgentService, EXECUTOR
from nova.approval.service import ApprovalEngine
from nova.config import settings
from nova.database import get_session, init_db
from nova.llm.adapter import default_adapter
from nova.models.approval import Approval as ApprovalModel
from nova.models.agent import Agent
from nova.models.artifact import Artifact
from nova.models.audit_event import AuditEvent
from nova.models.enums import ApprovalStatus, MissionStatus, TaskStatus
from nova.models.mission import Mission
from nova.models.task import Task
from nova.models.task_attempt import TaskAttempt
from nova.models.user import User
from nova.queue import QueueService
from nova.services.artifact import ArtifactService
from nova.services.audit import AuditService

logger = logging.getLogger("nova.main")

app = FastAPI(
    title="NOVA API",
    version="0.1.0",
    description="Local-first multi-agent personal AI system",
)


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------


class MissionCreate(BaseModel):
    title: str
    objective: str
    requester_id: str  # UUID as string for simplicity in basic mode
    priority: str = "normal"
    risk_class: str = "medium"


class MissionOut(BaseModel):
    id: str
    title: str
    objective: str
    status: str
    priority: str
    risk_class: str
    created_at: str | None = None


class TaskOut(BaseModel):
    id: str
    mission_id: str
    title: str
    objective: str
    status: str
    risk_class: str
    output_json: dict[str, Any] | None = None


class ApproveRequest(BaseModel):
    decision: str  # "approve" or "reject"
    decided_by: str | None = None
    reason: str | None = None


class QueueProcessOut(BaseModel):
    processed: bool
    task_id: str | None = None
    task_status: str | None = None
    output: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    message: str
    model: str | None = None
    language: str = "en"  # "en" = English (default), "nl" = Dutch


class ChatResponse(BaseModel):
    response: str
    model: str
    provider: str  # "ollama" | "mock"
    cost_eur: float


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------


@app.on_event("startup")
def _startup() -> None:
    """Create tables on startup (Phase 1 prototype path)."""
    init_db()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/", tags=["health"])
def root() -> dict:
    return {"message": "NOVA API is running", "docs": "/docs"}


@app.get("/api/v1/health", tags=["health"])
def health() -> dict:
    """Service health check."""
    return {
        "status": "ok",
        "service": "nova",
        "version": "0.1.0",
        "env": settings.nova_env,
    }


@app.post("/api/v1/missions", tags=["missions"], response_model=MissionOut)
def create_mission(payload: MissionCreate) -> MissionOut:
    """Create a new mission with a root task in DRAFT state."""
    session = get_session()
    try:
        try:
            requester_id = UUID(payload.requester_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=400, detail="requester_id must be a UUID"
            ) from exc

        mission = Mission(
            title=payload.title,
            objective=payload.objective,
            requester_id=requester_id,
            priority=payload.priority,
            risk_class=payload.risk_class,
            status=MissionStatus.DRAFT,
        )
        session.add(mission)
        session.flush()

        # Root task for the mission
        task = Task(
            mission_id=mission.id,
            title=f"Execute: {payload.title}",
            objective=payload.objective,
            status=TaskStatus.PENDING,
            risk_class=payload.risk_class,
            timeout_seconds=900,
        )
        session.add(task)
        session.commit()
        session.refresh(mission)

        # Audit log mission creation
        audit = AuditService(session=session)
        audit.log_event(
            mission_id=mission.id,
            actor_type="user",
            actor_id=str(requester_id),
            event_type="mission_created",
            target_type="mission",
            target_id=str(mission.id),
            result="ok",
            metadata_redacted={
                "title": payload.title,
                "priority": payload.priority,
                "risk_class": payload.risk_class,
            },
        )

        return MissionOut(
            id=str(mission.id),
            title=mission.title,
            objective=mission.objective,
            status=mission.status.value,
            priority=mission.priority,
            risk_class=mission.risk_class,
            created_at=mission.created_at.isoformat()
            if mission.created_at
            else None,
        )
    finally:
        session.close()


@app.get("/api/v1/missions/{mission_id}", tags=["missions"], response_model=dict)
def get_mission(mission_id: str) -> dict:
    """Get a mission with its tasks and current status."""
    try:
        uid = UUID(mission_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid mission id") from exc

    session = get_session()
    try:
        mission = session.query(Mission).filter_by(id=uid).first()
        if mission is None:
            raise HTTPException(status_code=404, detail="Mission not found")

        artifact_svc = ArtifactService(session=session)
        artifacts = artifact_svc.list_artifacts(mission.id)

        tasks = [
            {
                "id": str(t.id),
                "title": t.title,
                "objective": t.objective,
                "status": t.status.value,
                "risk_class": t.risk_class,
                "output_json": t.output_json,
                "acceptance_criteria": t.acceptance_criteria,
            }
            for t in mission.tasks
        ]
        return {
            "id": str(mission.id),
            "title": mission.title,
            "objective": mission.objective,
            "status": mission.status.value,
            "priority": mission.priority,
            "risk_class": mission.risk_class,
            "tasks": tasks,
            "artifacts": [
                {
                    "id": str(a.id),
                    "path_or_uri": a.path_or_uri,
                    "media_type": a.media_type,
                    "size_bytes": a.size_bytes,
                    "sha256": a.sha256,
                    "classification": a.classification,
                    "created_at": a.created_at.isoformat() if a.created_at else None,
                }
                for a in artifacts
            ],
        }
    finally:
        session.close()


@app.post("/api/v1/tasks/{task_id}/approve", tags=["approvals"])
def approve_task(task_id: str, payload: ApproveRequest) -> dict:
    """Approve or reject a task's pending approval."""
    try:
        uid = UUID(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid task id") from exc

    session = get_session()
    try:
        task = session.query(Task).filter_by(id=uid).first()
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")

        engine = ApprovalEngine(session=session)

        # Find pending approval for this task
        approval = (
            session.query(ApprovalModel)
            .filter_by(task_id=uid, decision=ApprovalStatus.PENDING)
            .first()
        )
        if approval is None:
            raise HTTPException(
                status_code=404, detail="No pending approval for this task"
            )

        decision = (
            ApprovalStatus.APPROVED if payload.decision == "approve"
            else ApprovalStatus.REJECTED
        )
        result = engine.decide(
            approval_id=approval.id,
            decision=decision,
            decided_by=payload.decided_by,
            decision_reason=payload.reason,
        )
        if result is None:
            raise HTTPException(status_code=409, detail="Approval could not be decided")

        # If approved, move task WAITING_APPROVAL -> READY so it can be queued
        if decision == ApprovalStatus.APPROVED:
            if task.status == TaskStatus.WAITING_APPROVAL:
                task.transition(TaskStatus.READY)
                session.add(task)
                session.commit()

        # Audit log the approval decision
        audit = AuditService(session=session)
        audit.log_approval_decision(
            mission_id=task.mission_id,
            task_id=task.id,
            decided_by=payload.decided_by or "system",
            decision=decision.value,
            reason=payload.reason,
        )

        return {
            "approval_id": str(result.id),
            "decision": result.decision.value,
            "decided_by": result.decided_by,
        }
    finally:
        session.close()


@app.post("/api/v1/queue/process", tags=["queue"], response_model=QueueProcessOut)
def process_queue() -> QueueProcessOut:
    """Run one queue iteration: dequeue a READY task and execute it via the executor agent."""
    session = get_session()
    try:
        queue = QueueService(session=session)
        agent_svc = AgentService(session=session, adapter=default_adapter)

        task = queue.dequeue()
        if task is None:
            return QueueProcessOut(processed=False)

        # LEASED -> RUNNING
        task.transition(TaskStatus.RUNNING)
        session.add(task)
        session.commit()

        # Audit: task started running
        audit = AuditService(session=session)
        audit.log_state_transition(
            mission_id=task.mission_id,
            task_id=task.id,
            actor_type="system",
            actor_id="scheduler",
            event_type="task_started",
            from_status="leased",
            to_status="running",
        )

        # Approval gate (RUNNING -> WAITING_APPROVAL is allowed)
        engine = ApprovalEngine(session=session)
        pending_approval = engine.gate_task(task)
        if pending_approval is not None:
            # Task needs approval — RUNNING -> WAITING_APPROVAL
            task.transition(TaskStatus.WAITING_APPROVAL)
            session.add(task)
            session.commit()
            audit.log_state_transition(
                mission_id=task.mission_id,
                task_id=task.id,
                actor_type="system",
                actor_id="scheduler",
                event_type="task_waiting_approval",
                from_status="running",
                to_status="waiting_approval",
            )
            return QueueProcessOut(
                processed=True,
                task_id=str(task.id),
                task_status=task.status.value,
                output={
                    "approval_required": True,
                    "approval_id": str(pending_approval.id),
                    "action_summary": pending_approval.action_summary,
                },
            )

        try:
            result = agent_svc.execute_task(task, agent=EXECUTOR)
            passes = result.get("passes", True)

            if passes:
                queue.complete(
                    task,
                    output={
                        "output": result.get("output"),
                        "model": result.get("model"),
                        "provider": result.get("provider"),
                        "latency_ms": result.get("latency_ms"),
                    },
                )
                # Store task output as an artifact
                artifact_svc = ArtifactService(session=session)
                output_text = result.get("output") or ""
                artifact_path = f"tasks/{task.id}/output.txt"
                artifact_svc.store_artifact(
                    mission_id=task.mission_id,
                    task_id=task.id,
                    path_or_uri=artifact_path,
                    media_type="text/plain",
                    classification="internal",
                )
                # Note: artifact_path is virtual; store_artifact only computes
                # sha256/size if the file exists on disk. For now we record the URI.
                return QueueProcessOut(
                    processed=True,
                    task_id=str(task.id),
                    task_status=TaskStatus.SUCCEEDED.value,
                    output=result,
                )
            else:
                queue.fail(
                    task,
                    error_code="evaluation_failed",
                    retryable=True,
                    output={
                        "reason": result.get("reason"),
                        "output": result.get("output"),
                    },
                )
                audit.log_state_transition(
                    mission_id=task.mission_id,
                    task_id=task.id,
                    actor_type="system",
                    actor_id="scheduler",
                    event_type="task_failed",
                    from_status="running",
                    to_status="retryable_failure",
                    result="evaluation_failed",
                )
                return QueueProcessOut(
                    processed=True,
                    task_id=str(task.id),
                    task_status=TaskStatus.RETRYABLE_FAILURE.value,
                    output=result,
                )
        except Exception as exc:  # noqa: BLE001
            queue.fail(task, error_code=type(exc).__name__, retryable=True)
            audit.log_state_transition(
                mission_id=task.mission_id,
                task_id=task.id,
                actor_type="system",
                actor_id="scheduler",
                event_type="task_failed",
                from_status="running",
                to_status="retryable_failure",
                result="error",
            )
            return QueueProcessOut(
                processed=True,
                task_id=str(task.id),
                task_status=TaskStatus.RETRYABLE_FAILURE.value,
                output={"error": str(exc)},
            )
    finally:
        session.close()


class PlanRequest(BaseModel):
    mission_id: str


class PlanResponse(BaseModel):
    mission_id: str
    status: str
    task_count: int
    tasks: list[dict]


@app.post("/api/v1/missions/{mission_id}/plan", tags=["missions"], response_model=PlanResponse)
def plan_mission(mission_id: str) -> PlanResponse:
    """Use the Planner agent to break a mission into concrete tasks."""
    try:
        uid = UUID(mission_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid mission id") from exc

    session = get_session()
    try:
        mission = session.query(Mission).filter_by(id=uid).first()
        if mission is None:
            raise HTTPException(status_code=404, detail="Mission not found")

        agent_svc = AgentService(session=session, adapter=default_adapter)
        tasks = agent_svc.plan_mission(
            mission_id=mission.id,
            mission_title=mission.title,
            mission_objective=mission.objective,
        )

        return PlanResponse(
            mission_id=str(mission.id),
            status=mission.status.value,
            task_count=len(tasks),
            tasks=[
                {
                    "id": str(t.id),
                    "title": t.title,
                    "objective": t.objective,
                    "status": t.status.value,
                    "acceptance_criteria": t.acceptance_criteria,
                }
                for t in tasks
            ],
        )
    finally:
        session.close()


@app.post("/api/v1/chat", tags=["chat"], response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    """Chat with NOVA — sends your message to the local model (Ollama, or mock
    fallback when Ollama is unavailable). Zero spend by default.

    Replies in English by default; set language="nl" to reply in Dutch.
    """
    if payload.language == "nl":
        system = (
            "Je bent NOVA, een lokale, op privacy gerichte persoonlijke AI-assistent. "
            "Je bent behulpzaam, bondig en draait volledig op de eigen hardware van de "
            "gebruiker. Reageer altijd in het Nederlands tenzij de gebruiker om Engels vraagt."
        )
    else:
        system = (
            "You are NOVA, a local-first personal AI assistant. You are helpful, "
            "concise, and privacy-focused. You run entirely on the user's own "
            "hardware unless they explicitly opt into paid providers. "
            "Always reply in English unless the user asks you to use Dutch."
        )
    result = default_adapter.generate(
        payload.message,
        model=payload.model,
        system=system,
        temperature=0.7,
    )
    return ChatResponse(
        response=result.text,
        model=result.model,
        provider=result.provider,
        cost_eur=result.cost_eur,
    )
