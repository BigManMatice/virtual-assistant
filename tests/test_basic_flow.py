"""End-to-end smoke tests for basic NOVA 2.0.

Exercises: mission creation -> queue processing (mock LLM) -> task completion,
and the approval gate for higher-risk tasks.
"""

from __future__ import annotations

from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from nova.database import get_session, init_db
from nova.models.enums import TaskStatus
from nova.models.task import Task

from nova.main import app

# Ensure tables exist (init_db runs on FastAPI startup, but call explicitly
# for test reliability)
init_db()

client = TestClient(app)

REQUESTER_ID = str(uuid4())


def _set_task_ready(task_id: str) -> None:
    session = get_session()
    try:
        task = session.query(Task).filter_by(id=UUID(task_id)).first()
        assert task is not None, f"Task {task_id} not found"
        task.transition(TaskStatus.READY)
        session.add(task)
        session.commit()
    finally:
        session.close()


def test_create_mission_and_process_task():
    """Full flow: create mission, enqueue task, process queue, task succeeds."""
    # Create a mission
    resp = client.post(
        "/api/v1/missions",
        json={
            "title": "Smoke test mission",
            "objective": "Say hello to the world",
            "requester_id": REQUESTER_ID,
            "priority": "normal",
            "risk_class": "low",
        },
    )
    assert resp.status_code == 200, resp.text
    mission = resp.json()
    assert mission["status"] == "draft"
    mission_id = mission["id"]

    # Get the mission to find the task id
    resp = client.get(f"/api/v1/missions/{mission_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["tasks"]) == 1
    task_id = data["tasks"][0]["id"]

    # Mark task READY (simulating enqueue)
    _set_task_ready(task_id)

    # Process the queue — should succeed with mock LLM
    resp = client.post("/api/v1/queue/process")
    assert resp.status_code == 200, resp.text
    result = resp.json()
    assert result["processed"] is True
    assert result["task_status"] == "succeeded"
    assert result["output"]["provider"] in ("mock", "ollama")
    assert result["output"]["cost_eur"] == 0.0

    # Verify mission reflects completion
    resp = client.get(f"/api/v1/missions/{mission_id}")
    assert resp.status_code == 200
    data = resp.json()
    completed = [t for t in data["tasks"] if t["status"] == "succeeded"]
    assert len(completed) == 1


def test_approval_gate_for_high_risk_task():
    """High-risk task goes to WAITING_APPROVAL and needs an approval decision."""
    resp = client.post(
        "/api/v1/missions",
        json={
            "title": "High risk smoke test",
            "objective": "Do something sensitive",
            "requester_id": REQUESTER_ID,
            "priority": "high",
            "risk_class": "high",
        },
    )
    assert resp.status_code == 200
    mission = resp.json()
    mission_id = mission["id"]

    resp = client.get(f"/api/v1/missions/{mission_id}")
    task_id = resp.json()["tasks"][0]["id"]

    # Set task to READY
    _set_task_ready(task_id)

    # Process queue — high risk triggers approval gate
    resp = client.post("/api/v1/queue/process")
    assert resp.status_code == 200
    result = resp.json()
    assert result["processed"] is True
    assert result["task_status"] == "waiting_approval"
    assert result["output"]["approval_required"] is True
    approval_id = result["output"]["approval_id"]

    # Approve it
    resp = client.post(
        f"/api/v1/tasks/{task_id}/approve",
        json={"decision": "approve", "decided_by": REQUESTER_ID},
    )
    assert resp.status_code == 200, resp.text
    approve_result = resp.json()
    assert approve_result["decision"] == "approved"

    # Now task should be READY again
    resp = client.get(f"/api/v1/missions/{mission_id}")
    tasks = resp.json()["tasks"]
    updated = [t for t in tasks if t["id"] == task_id][0]
    assert updated["status"] == "ready"
