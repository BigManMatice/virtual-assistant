"""Live dashboard state and WebSocket snapshot support."""

from __future__ import annotations

from datetime import UTC, datetime
from threading import Lock
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from nova.config import settings
from nova.models.agent import Agent
from nova.models.approval import Approval
from nova.models.artifact import Artifact
from nova.models.audit_event import AuditEvent
from nova.models.enums import ApprovalStatus, MissionStatus, TaskStatus
from nova.models.mission import Mission
from nova.models.task import Task
from nova.models.task_attempt import TaskAttempt


class DashboardRuntime:
    """Process-local dashboard control state."""

    def __init__(self) -> None:
        self._paused = False
        self._emergency_stopped = False
        self._lock = Lock()
        self._started_at = datetime.now(UTC)

    def status(self) -> dict[str, Any]:
        with self._lock:
            if self._emergency_stopped:
                state = "offline"
            elif self._paused:
                state = "paused"
            else:
                state = "online"
            return {
                "state": state,
                "paused": self._paused,
                "emergency_stopped": self._emergency_stopped,
                "started_at": self._started_at.isoformat(),
            }

    def pause(self) -> dict[str, Any]:
        with self._lock:
            self._paused = True
        return self.status()

    def resume(self) -> dict[str, Any]:
        with self._lock:
            self._paused = False
            self._emergency_stopped = False
        return self.status()

    def emergency_stop(self) -> dict[str, Any]:
        with self._lock:
            self._paused = True
            self._emergency_stopped = True
        return self.status()


dashboard_runtime = DashboardRuntime()

AGENT_CATALOG = (
    {"id": "supervisor", "name": "NOVA Supervisor", "department": "Executive", "role": "Supervisor"},
    {"id": "planner", "name": "Mission Planner", "department": "Executive", "role": "Planner"},
    {"id": "executor", "name": "Task Executor", "department": "Engineering", "role": "Executor"},
    {"id": "reviewer", "name": "Independent Reviewer", "department": "Quality", "role": "Reviewer"},
    {"id": "bug-hunter", "name": "Bug Hunter", "department": "Quality", "role": "Review"},
    {"id": "test-engineer", "name": "Test Engineer", "department": "Quality", "role": "Testing"},
    {"id": "knowledge-curator", "name": "Knowledge Curator", "department": "Research", "role": "Knowledge"},
    {"id": "resource-manager", "name": "Resource Manager", "department": "Infrastructure", "role": "Scheduler"},
)

DEVICE_CATALOG = (
    {"id": "main-pc", "name": "Main PC", "kind": "Development workstation", "status": "unknown"},
    {"id": "laptop-1", "name": "Laptop 1", "kind": "Minecraft host", "status": "unknown"},
    {"id": "laptop-2", "name": "Laptop 2", "kind": "Worker candidate", "status": "unknown"},
    {"id": "laptop-3", "name": "Laptop 3", "kind": "Role pending", "status": "unknown"},
)


def _enum_value(value: object) -> str:
    if hasattr(value, "value"):
        return str(value.value)
    return str(value)


def model_status() -> dict[str, Any]:
    supervisor_model = settings.nova_supervisor_model
    subagent_model = settings.nova_subagent_model
    endpoint = settings.nova_default_model_endpoint.rstrip("/")
    local_models: list[dict[str, Any]] = []
    provider_status = "offline"

    try:
        with httpx.Client(timeout=3.0) as client:
            response = client.get(f"{endpoint}/api/tags")
        if response.status_code == 200:
            provider_status = "online"
            for item in response.json().get("models", []):
                local_models.append(
                    {
                        "name": item.get("name", ""),
                        "size": item.get("details", {}).get("parameter_size", ""),
                        "quantization": item.get("details", {}).get("quantization_level", ""),
                    }
                )
    except Exception:
        provider_status = "offline"

    return {
        "provider": "Ollama",
        "status": provider_status,
        "endpoint": endpoint,
        "supervisor_model": supervisor_model,
        "subagent_model": subagent_model,
        "paid_enabled": settings.nova_allow_paid_providers,
        "models": local_models,
    }


def dashboard_overview(session: Session) -> dict[str, Any]:
    runtime = dashboard_runtime.status()
    missions = session.query(Mission).order_by(Mission.created_at.desc()).all()
    tasks = session.query(Task).order_by(Task.created_at.desc()).all()
    approvals = (
        session.query(Approval)
        .filter_by(decision=ApprovalStatus.PENDING)
        .order_by(Approval.created_at.desc())
        .all()
    )
    events = (
        session.query(AuditEvent)
        .order_by(AuditEvent.created_at.desc())
        .limit(25)
        .all()
    )

    running_tasks = [
        task
        for task in tasks
        if task.status in (TaskStatus.RUNNING, TaskStatus.LEASED, TaskStatus.WAITING_APPROVAL)
    ]
    running_missions = [
        mission
        for mission in missions
        if mission.status in (
            MissionStatus.RUNNING,
            MissionStatus.QUEUED,
            MissionStatus.AWAITING_APPROVAL,
            MissionStatus.VERIFYING,
        )
    ]

    agents: list[dict[str, Any]] = []
    persisted_agents = (
        session.query(Agent)
        .order_by(Agent.name.asc())
        .all()
    )
    for catalog in persisted_agents:
        assigned_tasks = [
            task
            for task in running_tasks
            if task.assigned_agent_id in (str(catalog.id), catalog.role)
        ]
        latest_attempt = (
            session.query(TaskAttempt)
            .filter_by(agent_id=str(catalog.id))
            .order_by(TaskAttempt.created_at.desc())
            .first()
        )
        if latest_attempt is None:
            latest_attempt = (
                session.query(TaskAttempt)
                .filter_by(agent_id=catalog.role)
                .order_by(TaskAttempt.created_at.desc())
                .first()
            )
        running = assigned_tasks[0] if assigned_tasks else None
        status = "working" if running is not None else "idle"
        mission_title = ""
        task_title = ""
        if running is not None:
            mission = session.query(Mission).filter_by(id=running.mission_id).first()
            mission_title = mission.title if mission else ""
            task_title = running.title
        department = {
            "supervisor": "Executive",
            "planner": "Executive",
            "executor": "Engineering",
            "reviewer": "Quality",
            "bug_hunter": "Quality",
            "test_engineer": "Quality",
            "knowledge_curator": "Research",
            "resource_manager": "Infrastructure",
        }.get(catalog.role, "Custom")
        agents.append(
            {
                "id": str(catalog.id),
                "name": catalog.name,
                "department": department,
                "role": catalog.role,
                "enabled": catalog.enabled,
                "status": status,
                "mission": mission_title,
                "task": task_title,
                "device": "Unassigned",
                "model": (
                    settings.nova_supervisor_model
                    if catalog.role in ("supervisor", "reviewer")
                    else settings.nova_subagent_model
                ),
            }
        )

    recent_activity = [
        {
            "id": str(event.id),
            "timestamp": event.created_at.isoformat() if event.created_at else None,
            "actor": event.actor_id,
            "event_type": event.event_type,
            "target": event.target_type,
            "result": event.result,
        }
        for event in events
    ]

    approval_items = [
        {
            "id": str(approval.id),
            "task_id": str(approval.task_id) if approval.task_id else None,
            "summary": approval.action_summary,
            "risk": approval.risk,
            "expires_at": approval.expires_at.isoformat() if approval.expires_at else None,
            "requested_at": approval.created_at.isoformat() if approval.created_at else None,
        }
        for approval in approvals
    ]

    mission_items = [
        {
            "id": str(mission.id),
            "title": mission.title,
            "objective": mission.objective,
            "status": _enum_value(mission.status),
            "priority": mission.priority,
            "risk": mission.risk_class,
            "task_count": len(mission.tasks),
            "completed_tasks": sum(
                task.status == TaskStatus.SUCCEEDED for task in mission.tasks
            ),
            "updated_at": mission.updated_at.isoformat() if mission.updated_at else None,
        }
        for mission in missions
    ]

    task_items = [
        {
            "id": str(task.id),
            "mission_id": str(task.mission_id),
            "title": task.title,
            "status": _enum_value(task.status),
            "risk": task.risk_class,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        }
        for task in tasks
    ]

    return {
        "runtime": runtime,
        "stats": {
            "active_missions": len(running_missions),
            "active_agents": sum(agent["status"] == "working" for agent in agents),
            "connected_devices": 0,
            "pending_approvals": len(approval_items),
            "failed_tasks": sum(task.status == TaskStatus.PERMANENT_FAILURE for task in tasks),
        },
        "missions": mission_items,
        "tasks": task_items,
        "agents": agents,
        "devices": DEVICE_CATALOG,
        "approvals": approval_items,
        "models": model_status(),
        "activity": recent_activity,
    }


def dashboard_mission_workspace(
    session: Session,
    mission_id: str,
) -> dict[str, Any]:
    """Build one mission workspace from missions, tasks, attempts, artifacts and audit events."""
    try:
        uid = UUID(mission_id)
    except ValueError as exc:
        raise ValueError("Invalid mission id") from exc

    mission = session.query(Mission).filter_by(id=uid).first()
    if mission is None:
        raise LookupError("Mission not found")

    tasks = (
        session.query(Task)
        .filter_by(mission_id=mission.id)
        .order_by(Task.created_at.asc())
        .all()
    )
    task_items: list[dict[str, Any]] = []
    graph_nodes: list[dict[str, Any]] = []
    graph_edges: list[dict[str, str]] = []

    for task in tasks:
        attempts = (
            session.query(TaskAttempt)
            .filter_by(task_id=task.id)
            .order_by(TaskAttempt.created_at.asc())
            .all()
        )
        artifacts = (
            session.query(Artifact)
            .filter_by(task_id=task.id)
            .order_by(Artifact.created_at.desc())
            .all()
        )
        events = (
            session.query(AuditEvent)
            .filter_by(task_id=task.id)
            .order_by(AuditEvent.created_at.asc())
            .all()
        )
        attempt_items = [
            {
                "id": str(attempt.id),
                "agent_id": attempt.agent_id,
                "model_id": attempt.model_id,
                "outcome": _enum_value(attempt.outcome),
                "error_code": attempt.error_code,
                "started_at": attempt.started_at.isoformat() if attempt.started_at else None,
                "ended_at": attempt.ended_at.isoformat() if attempt.ended_at else None,
                "token_in": attempt.token_in,
                "token_out": attempt.token_out,
                "cost_eur": attempt.estimated_cost_eur,
                "latency_ms": attempt.latency_ms,
            }
            for attempt in attempts
        ]
        artifact_items = [
            {
                "id": str(artifact.id),
                "path": artifact.path_or_uri,
                "sha256": artifact.sha256,
                "media_type": artifact.media_type,
                "size_bytes": artifact.size_bytes,
                "classification": artifact.classification,
                "created_at": artifact.created_at.isoformat() if artifact.created_at else None,
            }
            for artifact in artifacts
        ]
        event_items = [
            {
                "id": str(event.id),
                "timestamp": event.created_at.isoformat() if event.created_at else None,
                "actor_type": event.actor_type,
                "actor_id": event.actor_id,
                "event_type": event.event_type,
                "result": event.result,
                "metadata": event.metadata_redacted,
            }
            for event in events
        ]
        task_items.append(
            {
                "id": str(task.id),
                "mission_id": str(task.mission_id),
                "parent_task_id": str(task.parent_task_id) if task.parent_task_id else None,
                "title": task.title,
                "objective": task.objective,
                "status": _enum_value(task.status),
                "risk": task.risk_class,
                "assigned_agent_id": task.assigned_agent_id,
                "acceptance_criteria": task.acceptance_criteria or [],
                "output": task.output_json,
                "attempts": attempt_items,
                "artifacts": artifact_items,
                "events": event_items,
                "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            }
        )
        graph_nodes.append(
            {
                "id": str(task.id),
                "title": task.title,
                "status": _enum_value(task.status),
                "agent_id": task.assigned_agent_id,
                "parent_task_id": str(task.parent_task_id) if task.parent_task_id else None,
            }
        )
        if task.parent_task_id:
            graph_edges.append(
                {
                    "source": str(task.parent_task_id),
                    "target": str(task.id),
                    "kind": "dependency",
                }
            )

    mission_events = (
        session.query(AuditEvent)
        .filter_by(mission_id=mission.id)
        .order_by(AuditEvent.created_at.asc())
        .all()
    )
    mission_attempts = [
        attempt
        for task in tasks
        for attempt in (
            session.query(TaskAttempt)
            .filter_by(task_id=task.id)
            .order_by(TaskAttempt.created_at.asc())
            .all()
        )
    ]
    timeline: list[dict[str, Any]] = []
    for event in mission_events:
        timeline.append(
            {
                "id": str(event.id),
                "timestamp": event.created_at.isoformat() if event.created_at else None,
                "kind": "event",
                "actor": event.actor_id,
                "title": event.event_type,
                "detail": event.result,
                "metadata": event.metadata_redacted,
            }
        )
    for attempt in mission_attempts:
        timeline.append(
            {
                "id": str(attempt.id),
                "timestamp": attempt.started_at.isoformat() if attempt.started_at else None,
                "kind": "attempt",
                "actor": attempt.agent_id,
                "title": f"Execution attempt: {_enum_value(attempt.outcome)}",
                "detail": attempt.error_code or attempt.model_id or "Task attempt",
            }
        )
    timeline.sort(
        key=lambda item: item["timestamp"] or "",
    )

    artifacts = (
        session.query(Artifact)
        .filter_by(mission_id=mission.id)
        .order_by(Artifact.created_at.desc())
        .all()
    )
    voice_event = next(
        (
            event
            for event in mission_events
            if event.event_type == "voice_transcribed"
        ),
        None,
    )
    planner_event = next(
        (
            event
            for event in mission_events
            if event.event_type == "mission_planned"
        ),
        None,
    )
    started_event = next(
        (
            event
            for event in mission_events
            if event.event_type == "mission_started"
        ),
        None,
    )
    trace = {
        "source": (
            voice_event.metadata_redacted
            if voice_event and voice_event.metadata_redacted
            else {"source": "text", "transcript": mission.objective}
        ),
        "planner": (
            planner_event.metadata_redacted
            if planner_event and planner_event.metadata_redacted
            else None
        ),
        "started": (
            started_event.metadata_redacted
            if started_event and started_event.metadata_redacted
            else None
        ),
    }
    return {
        "mission": {
            "id": str(mission.id),
            "title": mission.title,
            "objective": mission.objective,
            "original_prompt": mission.objective,
            "status": _enum_value(mission.status),
            "priority": mission.priority,
            "risk": mission.risk_class,
            "created_at": mission.created_at.isoformat() if mission.created_at else None,
            "updated_at": mission.updated_at.isoformat() if mission.updated_at else None,
        },
        "trace": trace,
        "tasks": task_items,
        "graph": {"nodes": graph_nodes, "edges": graph_edges},
        "timeline": timeline,
        "artifacts": [
            {
                "id": str(artifact.id),
                "task_id": str(artifact.task_id) if artifact.task_id else None,
                "path": artifact.path_or_uri,
                "sha256": artifact.sha256,
                "media_type": artifact.media_type,
                "size_bytes": artifact.size_bytes,
                "classification": artifact.classification,
                "created_at": artifact.created_at.isoformat() if artifact.created_at else None,
            }
            for artifact in artifacts
        ],
    }
