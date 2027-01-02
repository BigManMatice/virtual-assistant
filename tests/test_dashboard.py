"""Dashboard API and control endpoint tests."""

from fastapi.testclient import TestClient

from nova.database import init_db
from nova.main import app


init_db()
client = TestClient(app)


def test_dashboard_overview_and_page() -> None:
    page = client.get("/dashboard")
    assert page.status_code == 200
    assert "NOVA Command Centre" in page.text
    assert 'id="active-mission-title"' in page.text
    assert 'id="nova-core"' in page.text
    assert 'id="voice-console"' in page.text
    assert 'data-page="mission-workspace"' in page.text

    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    snapshot = response.json()
    assert "runtime" in snapshot
    assert "missions" in snapshot
    assert "agents" in snapshot
    assert "models" in snapshot


def test_dashboard_emergency_stop_and_resume() -> None:
    stopped = client.post("/api/v1/dashboard/emergency-stop")
    assert stopped.status_code == 200
    assert stopped.json()["emergency_stopped"] is True

    snapshot = client.get("/api/v1/dashboard/overview").json()
    assert snapshot["runtime"]["state"] == "offline"

    resumed = client.post("/api/v1/dashboard/resume")
    assert resumed.status_code == 200
    assert resumed.json()["emergency_stopped"] is False


def test_mission_workspace_and_task_controls() -> None:
    created = client.post(
        "/api/v1/missions",
        json={
            "title": "Workspace verification",
            "objective": "Build and review a controlled workflow",
            "requester_id": "00000000-0000-0000-0000-000000000010",
            "priority": "high",
            "risk_class": "low",
        },
    )
    assert created.status_code == 200
    mission_id = created.json()["id"]

    workspace = client.get(f"/api/v1/dashboard/missions/{mission_id}")
    assert workspace.status_code == 200
    payload = workspace.json()
    assert payload["mission"]["original_prompt"] == "Build and review a controlled workflow"
    assert payload["graph"]["nodes"]
    assert payload["timeline"] is not None

    task_id = payload["tasks"][0]["id"]
    updated = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={
            "title": "Verified task",
            "objective": "Run the verification with independent review",
            "assigned_agent_id": "reviewer",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["assigned_agent_id"] == "reviewer"


def test_mission_direct_route_and_not_found() -> None:
    page = client.get("/missions/not-a-real-mission")
    assert page.status_code == 200
    assert 'data-page="mission-workspace"' in page.text


def test_voice_mission_empty_transcript_and_plan() -> None:
    empty = client.post(
        "/api/v1/dashboard/voice-mission",
        json={"transcript": "", "language": "nl"},
    )
    assert empty.status_code == 400

    planned = client.post(
        "/api/v1/dashboard/voice-mission",
        json={
            "transcript": "Maak een website en laat een reviewer het testen",
            "language": "nl",
        },
    )
    assert planned.status_code == 200
    payload = planned.json()
    assert payload["mission_id"]
    assert payload["task_count"] >= 1
    assert payload["tasks"]

    workspace = client.get(f"/api/v1/dashboard/missions/{payload['mission_id']}")
    assert workspace.status_code == 200
    trace = workspace.json()["trace"]
    assert trace["source"]["source"] == "speech"
    assert trace["source"]["transcript"] == "Maak een website en laat een reviewer het testen"


def test_voice_audio_empty_recording() -> None:
    response = client.post(
        "/api/v1/dashboard/voice/transcribe",
        content=b"",
        headers={"Content-Type": "audio/webm"},
    )
    assert response.status_code == 400


def test_create_subagent_and_auto_plan_mission() -> None:
    existing = client.get("/api/v1/agents")
    existing_names = {item["name"] for item in existing.json()}
    if "Minecraft Specialist" not in existing_names:
        created_agent = client.post(
            "/api/v1/agents",
            json={
                "name": "Minecraft Specialist",
                "role": "minecraft_specialist",
                "concurrency_limit": 2,
            },
        )
        assert created_agent.status_code == 200

    mission = client.post(
        "/api/v1/missions",
        json={
            "title": "Test mission planning",
            "objective": "Diagnose a test workflow and implement a safe verification",
            "requester_id": "00000000-0000-0000-0000-000000000020",
            "priority": "high",
            "risk_class": "low",
            "auto_plan": True,
        },
    )
    assert mission.status_code == 200
    mission_id = mission.json()["id"]

    workspace = client.get(f"/api/v1/dashboard/missions/{mission_id}")
    assert workspace.status_code == 200
    payload = workspace.json()
    assert len(payload["tasks"]) >= 2
    assert any(task["assigned_agent_id"] for task in payload["tasks"])

    started = client.post(f"/api/v1/missions/{mission_id}/start")
    assert started.status_code in (200, 409)

    processed = client.post("/api/v1/queue/process-many?limit=2")
    assert processed.status_code == 200
    assert isinstance(processed.json(), list)
