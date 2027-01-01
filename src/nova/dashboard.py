"""Live dashboard state and WebSocket snapshot support."""

from __future__ import annotations

from datetime import UTC, datetime
from threading import Lock
from typing import Any

import httpx
from sqlalchemy.orm import Session

from nova.config import settings
from nova.models.approval import Approval
from nova.models.audit_event import AuditEvent
from nova.models.enums import ApprovalStatus, MissionStatus, TaskStatus
from nova.models.mission import Mission
from nova.models.task import Task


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
    for index, catalog in enumerate(AGENT_CATALOG):
        running = running_tasks[index % len(running_tasks)] if running_tasks else None
        if index == 0:
            status = "working" if running_missions or running_tasks else "idle"
        elif running is not None and index in (1, 2, 3):
            status = "working"
        else:
            status = "idle"
        mission_title = ""
        task_title = ""
        if running is not None:
            mission = session.query(Mission).filter_by(id=running.mission_id).first()
            mission_title = mission.title if mission else ""
            task_title = running.title
        agents.append(
            {
                **catalog,
                "status": status,
                "mission": mission_title,
                "task": task_title,
                "model": (
                    settings.nova_supervisor_model
                    if catalog["id"] in ("supervisor", "reviewer")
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
