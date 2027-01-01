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
