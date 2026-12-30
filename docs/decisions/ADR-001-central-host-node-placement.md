# ADR-001: Central host and node placement

**Status:** Proposed  
**Date:** 2026-12-30  
**Deciders:** NOVA project

## Context

NOVA runs across four computers: Laptop 1 (Minecraft server), Laptop 2 (ThinkPad E595), Laptop 3 (HP Pavilion), and a separate main PC (build/development machine). The central NOVA host runs the control plane (API, supervisor, database, queue, model router, dashboard).

Hardware inventory (docs/hardware-inventory.md):

| Machine | CPU | RAM | GPU | Storage | Role |
|---------|-----|-----|-----|---------|------|
| Main PC | i7-14650HX (16c/24t) | 32 GB DDR5-5600 | RTX 5070 (4 GB) + UHD | 1 TB NVMe | Build/dev machine only |
| Laptop 1 | i7-11800H | 16 GB DDR4 | RTX 3050 (4 GB) | 512 GB SSD | Minecraft priority; lightweight node only |
| Laptop 2 | Ryzen 5 3500U | 8 GB | Radeon Vega | 256 GB SSD | Potential worker after RAM upgrade |
| Laptop 3 | i7-5500U (2c/4t) | 12 GB DDR3 | Integrated | ~931 GB (~17 GB used) | Too weak for central host |

Constraints:
- Laptop 1 must keep Minecraft workloads first; NOVA node stays lightweight.
- Main PC is build/development only — not the runtime host when finished.
- Laptop 3 is too weak (dual-core 2015 CPU, DDR3) for central services.
- Central host placement must not delay core architecture; services must be portable for future homelab migration.

## Decision

Defer central host selection until Laptop 2's RAM is upgraded (target 16 GB) and all machines are benchmarked. Until then, develop on the main PC as a single-node prototype (SQLite, localhost). The deployment must be portable so central services can move to Laptop 2, Laptop 3, or future homelab hardware without code changes.

Node placement rules:
- Laptop 1: lightweight monitoring/task node only; protect Minecraft resources; no heavy local inference.
- Laptop 2: potential development/worker node after RAM upgrade; current 8 GB RAM limits concurrency.
- Laptop 3: role pending; likely too weak for central host; consider light worker or sensor node.
- Main PC: build machine and desktop-control prototype target; not the permanent central host.

## Alternatives considered

1. **Main PC as central host now** — rejected: contradicts the "build-only" role; central host must be a dedicated or repurposed machine.
2. **Laptop 3 as central host** — rejected: i7-5500U / DDR3 / integrated graphics cannot run PostgreSQL + model runtime + API + dashboard acceptably.
3. **Laptop 2 as central host after RAM upgrade** — leading candidate pending benchmarks.
4. **Dedicated homelab hardware now** — rejected: procurement not yet decided; prototype must start on available hardware.

## Consequences

- Development proceeds on the main PC with SQLite and localhost.
- All configuration is separated from data so the host can move later.
- Benchmarking (CPU, RAM, GPU, disk, thermal, Minecraft contention on Laptop 1) is required before finalizing the host.
- No final host decision blocks Phase 1 core development.
