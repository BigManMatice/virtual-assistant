# NOVA

Local-first, multi-agent personal AI system — digital chief of staff.

## Status

Phase 0 — Inventory and foundations (in progress)

## Quick start

```powershell
# Create .env from example
copy .env.example .env

# Install dependencies
python -m pip install -e ".[dev]"

# Run the API
python -m uvicorn nova.main:app --reload --host 127.0.0.1 --port 8000

# Run tests
python -m pytest
```

Health check: http://127.0.0.1:8000/api/v1/health

## Repository structure

- `docs/` — specifications, hardware inventory, ADRs
- `src/nova/` — application code
- `tests/` — automated tests
- `scripts/` — GitHub tracking scripts
- `workspaces/` — isolated mission workspaces (gitignored)
- `artifacts/` — generated outputs (gitignored)
- `runtime/` — local runtime state (gitignored)

## Milestones & issues

See `docs/milestones.md` for the 11-phase tracking plan mapped to GitHub milestones.
