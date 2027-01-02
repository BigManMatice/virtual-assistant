# NOVA Milestones

Based on the phased implementation roadmaps in `NOVA — Complete Technical Implementation Specification` (source of truth), `NOVA_Master_component architecture_v1.md`, and `NOVA_Master_System_Specification_v3.md`.

Milestones map 1:1 to Phases 0–10. Each milestone has exit criteria pulled from the specs.

| # | Milestone | Phase | Status |
|---|-----------|-------|--------|
| 1 | Phase 0 — Inventory and foundations | 0 | open |
| 2 | Phase 1 — Core NOVA vertical slice | 1 | done |
| 3 | Phase 2 — Multi-node infrastructure | 2 | open |
| 4 | Phase 3 — Model Intelligence | 3 | open |
| 5 | Phase 4 — OpenUltron/OpenJarvis audit and prototypes | 4 | open |
| 6 | Phase 5 — Engineering and Minecraft labs | 5 | open |
| 7 | Phase 6 — Knowledge and documents | 6 | open |
| 8 | Phase 7 — Personal operations and voice | 7 | open |
| 9 | Phase 8 — Main-PC computer use | 8 | open |
| 10 | Phase 9 — Advanced labs and perception | 9 | open |
| 11 | Phase 10 — Homelab migration and controlled self-improvement | 10 | open |

---

## 1. Phase 0 — Inventory and foundations

**Exit criteria:** a hardware and network inventory, host-placement decision, and risk register; repo with Python, frontend, linting, tests, CI, secret scanning; core ADRs written.

**Issues:**
- [ ] `ISSUE-001` Inventory Laptop 1, Laptop 2, Laptop 3, and separate main PC (OS, CPU, RAM, GPU, storage, network)
- [ ] `ISSUE-002` Confirm which machine can host central services after benchmarking
- [ ] `ISSUE-003` Create private Git repository and protected main branch
- [ ] `ISSUE-004` Set up Python project, frontend, linting, tests, CI, and secret scanning
- [ ] `ISSUE-005` Write core ADRs (ADR-001 central host/node placement, ADR-002 PostgreSQL vs SQLite, ADR-003 model router/provider policy, ADR-004 workflow engine vs state machine)

---

## 2. Phase 1 — Core NOVA vertical slice (first usable milestone)

**Exit criteria:** mission persists across server restart; two agents can work on one mission; one agent independently reviews another's output; typed tool runs only in isolated workspace; denied/unapproved action cannot execute; approval expires and cannot be reused; artifact stored with hash and traceable source; dashboard shows mission progress and audit events; paid model calls impossible while paid providers disabled.

**Issues:**
- [x] `ISSUE-101` FastAPI backend with health endpoint
- [x] `ISSUE-102` Database and migrations (PostgreSQL target, SQLite prototype OK)
- [x] `ISSUE-103` Authentication boundary (approval engine gates all actions; no unauthenticated state changes)
- [x] `ISSUE-104` Mission/task state machine and durable queue
- [x] `ISSUE-105` One local model adapter (Ollama behind model-independent adapter)
- [x] `ISSUE-106` Two logical agents and one evaluator
- [x] `ISSUE-107` Typed, sandboxed file tool
- [x] `ISSUE-108` Approval/policy engine
- [x] `ISSUE-109` Artifact store with content hashes
- [x] `ISSUE-110` Audit trail
- [x] `ISSUE-111` Minimal dashboard (mission status, agent status, logs)
- [x] `ISSUE-112` Restart/recovery tests (basic flow + dashboard tests exercise persistence end-to-end)

---

## 3. Phase 2 — Multi-node infrastructure

**Exit criteria:** a mission can execute a permitted task on a registered remote computer and report verified results.

**Issues:**
- [ ] `ISSUE-201` Node enrolment and device identity
- [ ] `ISSUE-202` Heartbeats and resource telemetry
- [ ] `ISSUE-203` Capability leases and task pulling per node
- [ ] `ISSUE-204` Signed job capability verification
- [ ] `ISSUE-205` Restricted remote tool execution in scoped workspace
- [ ] `ISSUE-206` Reconnect handling and retry behaviour
- [ ] `ISSUE-207` Secure Tailscale transport and node revocation
- [ ] `ISSUE-208` Add Laptop 2/3 after inventory
- [ ] `ISSUE-209` Add Laptop 1 with resource caps and Minecraft priority protection

---

## 4. Phase 3 — Model Intelligence

**Exit criteria:** model/provider catalogue; local inference benchmark harness; department-specific evaluation suites; router with compliant fallback and hard zero-spend mode; Arena research adapter/manual workflow; model history, scorecards, recommendation reports.

**Issues:**
- [ ] `ISSUE-301` Provider/model catalogue with provenance
- [ ] `ISSUE-302` Local inference benchmark harness (Ollama, llama.cpp, vLLM)
- [ ] `ISSUE-303` Department-specific evaluation suites (Dutch conversation, code gen, Minecraft/Java, document QA, tool calling, structured output, reasoning, vision, summarisation)
- [ ] `ISSUE-304` Model router with fallback chain and budget controls (LiteLLM or NOVA-owned)
- [ ] `ISSUE-305` Hard zero-spend mode — paid providers disabled by default
- [ ] `ISSUE-306` Rate/concurrency limits per provider and per key; 429 backoff and circuit-break
- [ ] `ISSUE-307` Model selection scorecard (correctness 35%, reliability 15%, latency 15%, memory 15%, privacy 10%, cost 10%)
- [ ] `ISSUE-308` Arena.ai research adapter (manual/research workflow, no scraping in violation of terms)
- [ ] `ISSUE-309` Model benchmark run records and scorecards

---

## 5. Phase 4 — OpenUltron/OpenJarvis audit and prototypes

**Decision (ADR-006):** OpenUltron/OpenJarvis is an **architectural reference only** — no code copying, no importing internals, no OpenUltron as NOVA supervisor. Narrow adapter to documented SDK/API only, after audit.

**Exit criteria:** pinned commit audited in disposable VM; prototype voice, screen perception, desktop control separately; NOVA adapters built only after security/reliability tests; platform limitations and licence obligations documented.

**Issues:**
- [ ] `ISSUE-401` Pin OpenUltron commit hash; review licence, dependencies, security policy, open issues
- [ ] `ISSUE-402` Inspect install scripts and post-install hooks before execution
- [ ] `ISSUE-403` Review network calls, telemetry, update behaviour, data destinations
- [ ] `ISSUE-404` Static analysis and dependency vulnerability scanning
- [ ] `ISSUE-405` Test in disposable VM/OS user with no access to NOVA secrets or production data
- [ ] `ISSUE-406` Prototype voice pipeline (openWakeWord + Whisper + Piper, Dutch/English)
- [ ] `ISSUE-407` Prototype screen perception and desktop control (main PC only, not Laptop 1)
- [ ] `ISSUE-408` Build NOVA adapters after security and reliability tests
- [ ] `ISSUE-409` Document platform limitations and licence obligations in an ADR

---

## 6. Phase 5 — Engineering and Minecraft labs

**Exit criteria:** one agent changes a sample project in a sandbox, another reviews it, tests run, dashboard displays evidence.

**Issues:**
- [ ] `ISSUE-501` Git worktree creation for isolated builds
- [ ] `ISSUE-502` Isolated dependencies and virtual environments
- [ ] `ISSUE-503` Automated builds and test runner
- [ ] `ISSUE-504` Static analysis and linting
- [ ] `ISSUE-505` Artifact collection and storage
- [ ] `ISSUE-506` Independent code review workflow
- [ ] `ISSUE-507` Regression test storage
- [ ] `ISSUE-508` Temporary NeoForge Minecraft test servers (disposable worlds only)
- [ ] `ISSUE-509` Mod compilation and installation
- [ ] `ISSUE-510` Client/server compatibility tests and automated log analysis
- [ ] `ISSUE-511` Never point test automation at live production Minecraft worlds

---

## 7. Phase 6 — Knowledge and documents

**Exit criteria:** upload a course PDF, ask a question, receive answer with accurate page references; restricted collection inaccessible to unpermitted agent.

**Issues:**
- [ ] `ISSUE-601` Document upload (PDF, DOCX, TXT, MD, XLSX, CSV, PPTX, images/OCR)
- [ ] `ISSUE-602` Immutable original file storage with SHA-256 deduplication
- [ ] `ISSUE-603` Text/table/metadata extraction and OCR path
- [ ] `ISSUE-604` Page-aware semantic chunking with source locators
- [ ] `ISSUE-605` Embedding generation (local embedding model by default)
- [ ] `ISSUE-606` Keyword and vector search (pgvector first, Qdrant later)
- [ ] `ISSUE-607` Collection-level access controls and sensitivity classification
- [ ] `ISSUE-608` Source citations with document/page references
- [ ] `ISSUE-609` Retrieval permission-isolation tests
- [ ] `ISSUE-610` Document owner correction, re-index, and deletion workflow
- [ ] `ISSUE-611` Prompt-injection tests using hostile document/web content

---

## 8. Phase 7 — Personal operations and voice

**Exit criteria:** NOVA can prepare a daily plan and create an authorised reminder; sending an external email follows configured policy; Dutch/English voice pipeline.

**Issues:**
- [ ] `ISSUE-701` Calendar read access (events, availability, conflicts)
- [ ] `ISSUE-702` Personal task and reminder creation
- [ ] `ISSUE-703` Daily planning and briefings
- [ ] `ISSUE-704` Email draft generation
- [ ] `ISSUE-705` Approval-controlled email sending
- [ ] `ISSUE-706` Mobile notifications and remote approval escalation
- [ ] `ISSUE-707` Dutch/English voice STT (Whisper/faster-whisper)
- [ ] `ISSUE-708` Dutch/English voice TTS (Piper)
- [ ] `ISSUE-709` Wake word (openWakeWord) — push-to-talk default
- [ ] `ISSUE-710` Notification escalation: dashboard → push/email → SMS → call (urgent only)

---

## 9. Phase 8 — Main-PC computer use

**Exit criteria:** NOVA completes a harmless desktop workflow in a test account and stops safely when the user interrupts it.

**Issues:**
- [ ] `ISSUE-801` Main PC node agent
- [ ] `ISSUE-802` Screen capture with purpose-limited, retention-limited capture
- [ ] `ISSUE-803` Session manager (create, expire, close controlled sessions)
- [ ] `ISSUE-804` Window/UI inspector and vision interpreter
- [ ] `ISSUE-805` Mouse/keyboard input controller
- [ ] `ISSUE-806` Policy gate for every sensitive desktop operation
- [ ] `ISSUE-807` Visible active-control indicator
- [ ] `ISSUE-808` Global emergency stop
- [ ] `ISSUE-809` Human activity detection — pause/yield when user takes control
- [ ] `ISSUE-810` Postcondition verification for each action
- [ ] `ISSUE-811` Session recorder (action metadata and evidence, not private screen content)
- [ ] `ISSUE-812` Separate desktop node credentials from NOVA core credentials

---

## 10. Phase 9 — Advanced labs and perception

**Exit criteria:** each capability operates in an isolated, permission-controlled environment with test evidence.

**Issues:**
- [ ] `ISSUE-901` CAD/3D pipeline (OpenSCAD, FreeCAD, CadQuery, Blender, MeshLab, slicer)
- [ ] `ISSUE-902` STL, 3MF, STEP file generation and mesh integrity inspection
- [ ] `ISSUE-903` Simulation lab (Python scientific computing, parameter sweeps, reproducible reports)
- [ ] `ISSUE-904` Smart-home integrations (Home Assistant, MQTT/Mosquitto, ESPHome, ESP32)
- [ ] `ISSUE-905` Camera event detection (only after privacy/legal/security design)
- [ ] `ISSUE-906` Presence and event detection
- [ ] `ISSUE-907` Resource manager and digital twin manager
- [ ] `ISSUE-908` Camera privacy zones, recording controls, access logs, retention limits

---

## 11. Phase 10 — Homelab migration and controlled self-improvement

**Exit criteria:** services can be migrated and restored without losing missions, memory, knowledge, or audit history; no autonomous policy or security-rule modification.

**Issues:**
- [ ] `ISSUE-1001` Central host migration to dedicated homelab
- [ ] `ISSUE-1002` Backups encrypted and restore-tested
- [ ] `ISSUE-1003` Disaster recovery exercises
- [ ] `ISSUE-1004` Branch/test/review/release/rollback pipeline for self-improvement
- [ ] `ISSUE-1005` No autonomous changes to permissions, security controls, authentication, audit, or deployment rules
- [ ] `ISSUE-1006` Resource scheduling improvements and predictive monitoring
- [ ] `ISSUE-1007` Advanced agent teams

---

## Creating these on GitHub

These files are local only. To create them as real GitHub milestones and issues, run:

```powershell
# Example (you must be authenticated with write access to BigManMatice/virtual-assistant):
gh milestone create "Phase 0 — Inventory and foundations" --repo BigManMatice/virtual-assistant --description "..."
gh issue create --repo BigManMatice/virtual-assistant --title "..." --body "..." --milestone "Phase 0 — Inventory and foundations"
```

If you'd like me to generate the exact `gh` commands for each milestone/issue, let me know and I'll print them out for you to run.
