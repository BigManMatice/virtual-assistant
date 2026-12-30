"""Pytest configuration — clean database between tests so each test starts fresh."""

from __future__ import annotations

import pytest

from nova.database import get_session
from nova.models.approval import Approval
from nova.models.audit_event import AuditEvent
from nova.models.artifact import Artifact
from nova.models.task import Task
from nova.models.task_attempt import TaskAttempt
from nova.models.mission import Mission
from nova.models.user import User


def _clean_all_tables() -> None:
    """Delete all rows from every domain table, in dependency-safe order."""
    session = get_session()
    try:
        session.query(Approval).delete()
        session.query(AuditEvent).delete()
        session.query(Artifact).delete()
        session.query(TaskAttempt).delete()
        session.query(Task).delete()
        session.query(Mission).delete()
        session.query(User).delete()
        session.commit()
    finally:
        session.close()


@pytest.fixture(autouse=True)
def clean_db() -> None:
    """Run before every test: clear all domain tables for hermetic tests."""
    try:
        _clean_all_tables()
    except Exception:  # noqa: BLE001 — tables may not exist yet on first run
        pass
