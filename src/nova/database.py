"""Database session and engine for NOVA.

Uses SQLite for the Phase 1 prototype (per ADR-002) and can switch to
PostgreSQL by changing NOVA_DATABASE_URL.
"""

from pathlib import Path

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from nova.config import settings

# Naming convention keeps constraint/index names deterministic across
# environments and makes Alembic autogenerate output stable.
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base class for all NOVA SQLAlchemy models."""

    metadata = MetaData(naming_convention=convention)


_engine = None
_session_factory = None


def get_engine():
    """Create and cache the SQLAlchemy engine."""
    global _engine
    if _engine is None:
        if settings.nova_database_url.startswith("sqlite:///"):
            database_path = settings.nova_database_url.removeprefix("sqlite:///")
            if database_path and database_path != ":memory:":
                Path(database_path).expanduser().resolve().parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )
        connect_args = {}
        if settings.nova_database_url.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        _engine = create_engine(
            settings.nova_database_url,
            connect_args=connect_args,
            echo=settings.nova_log_level == "DEBUG",
        )
    return _engine


def get_session_factory() -> sessionmaker:
    """Create and cache the session factory."""
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
        )
    return _session_factory


def get_session() -> Session:
    """Return a new database session. Caller is responsible for closing it."""
    return get_session_factory()()


def init_db():
    """Create all tables. For Phase 1 prototype use only; Alembic migrations
    are the production path."""
    Base.metadata.create_all(bind=get_engine())
    _seed_agent_registry()


def _seed_agent_registry() -> None:
    """Create the built-in specialist registry once."""
    from nova.models.agent import Agent

    seed_agents = (
        ("supervisor", "NOVA Supervisor", "supervisor", 1),
        ("planner", "Mission Planner", "planner", 1),
        ("executor", "Task Executor", "executor", 2),
        ("reviewer", "Independent Reviewer", "reviewer", 2),
        ("bug-hunter", "Bug Hunter", "bug_hunter", 1),
        ("test-engineer", "Test Engineer", "test_engineer", 2),
        ("knowledge-curator", "Knowledge Curator", "knowledge_curator", 1),
        ("resource-manager", "Resource Manager", "resource_manager", 1),
    )
    session = get_session()
    try:
        for agent_id, name, role, concurrency in seed_agents:
            existing = session.query(Agent).filter_by(name=name).first()
            if existing is None:
                session.add(
                    Agent(
                        name=name,
                        role=role,
                        system_profile_version="1.0",
                        enabled=True,
                        concurrency_limit=concurrency,
                    )
                )
        session.commit()
    finally:
        session.close()
