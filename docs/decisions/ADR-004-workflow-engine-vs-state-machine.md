# ADR-004: Workflow engine vs explicit state machine

**Status:** Proposed  
**Date:** 2026-12-30  
**Deciders:** NOVA project

## Context

NOVA needs durable mission/task orchestration with checkpoints, human-in-the-loop approvals, retries, and persistence across restarts. Candidates are LangGraph (durable workflow orchestration with persistent stores) or a small explicit state machine initially. The architecture doc says to avoid adopting LangGraph without a prototype; the component architecture prefers durable workflow orchestration over free-form agent loops.

Mission states: Draft → Planned → AwaitingApproval → Queued → Running → Verifying → Completed/Failed/Blocked/Paused/Cancelled.
Task states: Pending → Ready → Leased → Running → Succeeded/RetryableFailure/PermanentFailure/WaitingApproval/Paused/Cancelled.

## Decision

Start with a **small explicit state machine** for Phase 1, implemented with SQLAlchemy + Alembic for persistence. Transition to **LangGraph or a durable workflow engine** only after a prototype demonstrates that the explicit state machine cannot handle:

- Checkpoint/resume across restarts,
- Human-in-the-loop approval steps with timeouts,
- Bounded review/repair loops,
- Complex task dependencies and parallel execution.

The state machine keeps transitions deterministic and auditable (every transition recorded), which aligns with NOVA's evidence-over-confidence principle. LangGraph adoption requires a separate ADR and prototype comparison.

## Alternatives considered

1. **LangGraph from day one** — rejected: adds dependency and complexity before the orchestration requirements are proven; "avoid adopting it without a prototype."
2. **Pure in-memory agent loops** — rejected: no durability across restarts; violates recoverability principle.
3. **Explicit state machine now, LangGraph later** — selected: deterministic, auditable, simple; upgrade path proven by prototype.

## Consequences

- Phase 1 mission/task state transitions are stored in the database and auditable.
- State machine logic is separate from agent logic (supervisor coordinates, does not contain specialist implementations).
- LangGraph migration is a future ADR with a prototype gate.
