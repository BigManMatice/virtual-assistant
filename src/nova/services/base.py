"""Shared infrastructure for NOVA domain services."""

from __future__ import annotations

from sqlalchemy.orm import Session

from nova.database import get_session


class BaseService:
    """Owns a SQLAlchemy session and provides consistent lifecycle handling."""

    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = get_session()
        return self._session

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None
