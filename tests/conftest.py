"""Pytest configuration for NOVA tests."""

from fastapi.testclient import TestClient

from nova.main import app


def test_client() -> TestClient:
    return TestClient(app)
