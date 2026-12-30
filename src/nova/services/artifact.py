"""Artifact store service — persists task/mission outputs to disk and DB.

Artifacts are files (reports, logs, generated code, etc.) produced during task
execution. Each artifact record points to a file on disk under
NOVA_ARTIFACT_ROOT and stores its sha256, size, and media type.
"""

from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from nova.config import settings
from nova.models.artifact import Artifact


class ArtifactService:
    """Store and list artifacts tied to missions and tasks."""

    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    @property
    def session(self) -> Session:
        if self._session is None:
            from nova.database import get_session

            self._session = get_session()
        return self._session

    def store_artifact(
        self,
        mission_id: UUID,
        task_id: UUID | None = None,
        path_or_uri: str = "",
        media_type: str | None = None,
        classification: str = "internal",
    ) -> Artifact:
        """Record an artifact on disk and in the database.

        If path_or_uri points to a local file, its sha256 and size are computed.
        """
        sha256: str | None = None
        size_bytes: int | None = None

        if path_or_uri and os.path.exists(path_or_uri) and not path_or_uri.startswith(("http://", "https://")):
            with open(path_or_uri, "rb") as fh:
                data = fh.read()
            sha256 = hashlib.sha256(data).hexdigest()
            size_bytes = len(data)

        artifact = Artifact(
            mission_id=mission_id,
            task_id=task_id,
            path_or_uri=path_or_uri,
            sha256=sha256,
            media_type=media_type,
            size_bytes=size_bytes,
            classification=classification,
        )
        self.session.add(artifact)
        self.session.commit()
        self.session.refresh(artifact)
        return artifact

    def list_artifacts(self, mission_id: UUID) -> list[Artifact]:
        """Return all artifacts for a mission."""
        return (
            self.session.query(Artifact)
            .filter_by(mission_id=mission_id)
            .order_by(Artifact.created_at.desc())
            .all()
        )

    def list_artifacts_for_task(self, task_id: UUID) -> list[Artifact]:
        """Return all artifacts for a task."""
        return (
            self.session.query(Artifact)
            .filter_by(task_id=task_id)
            .order_by(Artifact.created_at.desc())
            .all()
        )

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None
