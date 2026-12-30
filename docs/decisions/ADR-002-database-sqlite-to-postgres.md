# ADR-002: Database — SQLite for prototype, PostgreSQL for multi-node target

**Status:** Proposed  
**Date:** 2026-12-30  
**Deciders:** NOVA project

## Context

NOVA requires durable mission/task state, approvals, audit events, artifacts, and knowledge metadata. The technical foundation candidates list SQLite initially and PostgreSQL when concurrency and scale justify it. The implementation source of truth recommends PostgreSQL from the start if multiple nodes will write concurrently, with SQLite acceptable for a local single-user proof of concept.

Current situation:
- Single development machine (main PC, build-only).
- No central host selected yet (ADR-001 deferred).
- Multi-node infrastructure is Phase 2, after Phase 1 core.

## Decision

Start with **SQLite for the Phase 1 prototype** (single-user, single-host). Use SQLAlchemy + Alembic so the same models and migrations target either SQLite or PostgreSQL via connection string. Switch to **PostgreSQL** when:

- Multiple nodes write concurrently (Phase 2 multi-node), or
- The central host is selected and provisioned, or
- Write contention or connection limits are observed.

The database URL is configured via `NOVA_DATABASE_URL` (see `.env.example`). No application code changes are required to switch; only the connection string and, if needed, PostgreSQL-specific types.

## Alternatives considered

1. **PostgreSQL from day one** — rejected: adds operational overhead (running/managing Postgres) before multi-node is needed; slows Phase 1 iteration.
2. **SQLite forever** — rejected: does not support concurrent node writes; violates the multi-node target architecture.
3. **Dual support with abstraction layer** — rejected: SQLAlchemy/Alembic already provides this via connection string; no extra abstraction needed.

## Consequences

- Phase 1 uses a local SQLite file (gitignored, stored in `data/` or `runtime/`).
- Migrations are version-controlled and tested for both backends where feasible.
- The switch to PostgreSQL is a configuration change plus service provisioning, not a code rewrite.
- Artifacts (large files) are stored on the filesystem with content hashes; only metadata lives in the database.
