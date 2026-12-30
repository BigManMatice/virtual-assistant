#!/usr/bin/env bash
# Create NOVA milestones and issues on GitHub.
# Review before running. Requires `gh` authenticated with write access to
# BigManMatice/virtual-assistant.
#
# Usage: bash scripts/create-nova-github-tracking.sh

set -euo pipefail

REPO="BigManMatice/virtual-assistant"

echo "==> Creating milestones and issues on $REPO"

# ---------------------------------------------------------------------------
# Phase 0 — Inventory and foundations
# ---------------------------------------------------------------------------
gh milestone create "Phase 0 — Inventory and foundations" \
  --repo "$REPO" \
  --description "Inventory all computers, confirm OS/CPU/RAM/GPU/storage/network, set up Python + frontend + linting + tests + CI + secret scanning, write core ADRs."

gh issue create --repo "$REPO" --title "Inventory Laptop 1, Laptop 2, Laptop 3, and separate main PC" \
  --body "Record OS, CPU, RAM, GPU, storage, and network for all four computers. Exit criteria: hardware and network inventory complete." \
  --milestone "Phase 0 — Inventory and foundations"

gh issue create --repo "$REPO" --title "Confirm which machine can host central services after benchmarking" \
  --body "Benchmark CPU/RAM/GPU/disk on each candidate and select the central NOVA host. Do not finalise until Laptop 3 and main PC are inventoried." \
  --milestone "Phase 0 — Inventory and foundations"

gh issue create --repo "$REPO" --title "Create private Git repository and protected main branch" \
  --body "Set up the repo with a protected main branch. Repo already exists at BigManMatice/virtual-assistant; confirm branch protection rules." \
  --milestone "Phase 0 — Inventory and foundations"

gh issue create --repo "$REPO" --title "Set up Python project, frontend, linting, tests, CI, and secret scanning" \
  --body "Initialise Python project (FastAPI), frontend (TypeScript + React + Vite), linting, test suite, CI pipeline, and secret scanning." \
  --milestone "Phase 0 — Inventory and foundations"

gh issue create --repo "$REPO" --title "Write core ADRs" \
  --body "Write ADR-001 (central host/node placement), ADR-002 (PostgreSQL vs SQLite), ADR-003 (model router/provider policy), ADR-004 (workflow engine vs explicit state machine)." \
  --milestone "Phase 0 — Inventory and foundations"

# ---------------------------------------------------------------------------
# Phase 1 — Core NOVA vertical slice
# ---------------------------------------------------------------------------
gh milestone create "Phase 1 — Core NOVA vertical slice" \
  --repo "$REPO" \
  --description "FastAPI backend, database/migrations, auth, mission/task state machine, local model adapter, two agents + evaluator, sandboxed tool, approval/policy engine, artifact store, audit trail, minimal dashboard, restart/recovery tests."

gh issue create --repo "$REPO" --title "FastAPI backend with health endpoint" \
  --body "Build the FastAPI application with a /api/v1/health endpoint. Exit: service responds to health checks." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Database and migrations" \
  --body "Set up PostgreSQL (target) or SQLite (prototype) with SQLAlchemy + Alembic migrations and the core tables from the database design." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Authentication boundary" \
  --body "Require authentication for every non-public endpoint. Typed schemas, request IDs, idempotency keys for mutations." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Mission/task state machine and durable queue" \
  --body "Implement mission and task state machines (Draft → Planned → Queued → Running → Verifying → Completed/Failed, etc.) with a durable persistent queue." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "One local model adapter" \
  --body "Implement one local model runtime adapter (Ollama behind a model-independent adapter) with provider-neutral routing." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Two logical agents and one evaluator" \
  --body "Create two logical agents with distinct roles and one independent evaluator for the first vertical slice." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Typed, sandboxed file tool" \
  --body "Build a typed file tool that runs only inside an isolated, allowlisted workspace. Never arbitrary filesystem access." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Approval/policy engine" \
  --body "Implement the Autonomy Policy Engine: scope, risk, confidence, and approval checks before any tool action executes." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Artifact store with content hashes" \
  --body "Store artifacts (code, reports, CAD files) with SHA-256 hashes and traceable sources." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Audit trail" \
  --body "Append-only audit events for security-relevant actions: actor, action, target, result, timestamp, trace_id." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Minimal dashboard" \
  --body "Dashboard showing mission status, agent status, logs, artifacts, and approval inbox." \
  --milestone "Phase 1 — Core NOVA vertical slice"

gh issue create --repo "$REPO" --title "Restart/recovery tests" \
  --body "Verify mission state survives a NOVA restart; model outage produces a clear error rather than losing data." \
  --milestone "Phase 1 — Core NOVA vertical slice"

# ---------------------------------------------------------------------------
# Phase 2 — Multi-node infrastructure
# ---------------------------------------------------------------------------
gh milestone create "Phase 2 — Multi-node infrastructure" \
  --repo "$REPO" \
  --description "Node enrolment, identity, heartbeats, capability leases, restricted remote tool execution, reconnect handling, Tailscale transport, node revocation, add Laptop 2/3 and Laptop 1 with resource caps."

gh issue create --repo "$REPO" --title "Node enrolment and device identity" \
  --body "Secure enrolment and per-node identity for registered computers." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Heartbeats and resource telemetry" \
  --body "Node heartbeats reporting CPU, RAM, GPU, disk, active jobs, and health state." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Capability leases and task pulling per node" \
  --body "Nodes pull only jobs assigned to them; verify signed job capability and expiry; task leases with heartbeats." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Restricted remote tool execution" \
  --body "Run tasks in scoped workspace/container/user on remote nodes; return logs, artifacts, and exit status." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Reconnect handling and retry behaviour" \
  --body "Handle temporary network loss with reconnect/retry; prevent missions from being permanently stuck on disconnect." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Secure Tailscale transport and node revocation" \
  --body "Mutual authentication, encrypted transport, no public API exposure by default, and node revocation if a device is lost or compromised." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Add Laptop 2 and Laptop 3 after inventory" \
  --body "Add Laptop 2 (ThinkPad E595) and Laptop 3 (Linux Mint) as nodes once their inventories are complete." \
  --milestone "Phase 2 — Multi-node infrastructure"

gh issue create --repo "$REPO" --title "Add Laptop 1 with resource caps and Minecraft priority" \
  --body "Add Laptop 1 as a lightweight node with resource caps; protect Minecraft server workloads from NOVA inference competition." \
  --milestone "Phase 2 — Multi-node infrastructure"

# ---------------------------------------------------------------------------
# Phase 3 — Model Intelligence
# ---------------------------------------------------------------------------
gh milestone create "Phase 3 — Model Intelligence" \
  --repo "$REPO" \
  --description "Provider/model catalogue, local inference benchmark harness, department evaluation suites, model router with fallback and zero-spend mode, rate limits, scorecard, Arena research adapter, benchmark records."

gh issue create --repo "$REPO" --title "Provider/model catalogue with provenance" \
  --body "Maintain model/provider catalogue with release, licence, context size, modalities, hardware requirements, and terms." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Local inference benchmark harness" \
  --body "Benchmark local models (Ollama, llama.cpp, vLLM) on actual NOVA workloads; measure latency, VRAM/RAM, throughput." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Department-specific evaluation suites" \
  --body "Run task suites: Dutch conversation, code generation, Minecraft/Java debugging, document QA with citations, tool calling, structured output, reasoning, vision, summarisation." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Model router with fallback chain and budget controls" \
  --body "Implement model router (LiteLLM or NOVA-owned) with permitted-provider fallback, hard zero-spend mode, and per-task budget." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Hard zero-spend mode" \
  --body "Paid providers disabled by default; never silently fall back from free to paid; stop routing when budget is exhausted." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Rate limits and 429 backoff per provider" \
  --body "Per-provider and per-key rate/concurrency limits; honour Retry-After, exponential backoff with jitter, circuit-break on 429." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Model selection scorecard" \
  --body "Weighted scorecard: correctness 35%, reliability 15%, latency 15%, memory 15%, privacy 10%, cost 10%; hard constraints override weights." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Arena.ai research adapter" \
  --body "Manual/research-only workflow for Arena model discovery and leaderboard tracking; no scraping in violation of terms; never upload confidential data." \
  --milestone "Phase 3 — Model Intelligence"

gh issue create --repo "$REPO" --title "Model benchmark run records and scorecards" \
  --body "Save model identifier, version, runtime, quantisation, hardware, settings, test data, scores, latency, memory, cost, timestamp; versioned decision records." \
  --milestone "Phase 3 — Model Intelligence"

# ---------------------------------------------------------------------------
# Phase 4 — OpenUltron/OpenJarvis audit and prototypes
# ---------------------------------------------------------------------------
gh milestone create "Phase 4 — OpenUltron/OpenJarvis audit and prototypes" \
  --repo "$REPO" \
  --description "Pin and audit OpenUltron commit, inspect install scripts, review network/telemetry, static analysis, disposable VM test, voice/screen/desktop prototypes, NOVA adapters, document limitations/licence."

gh issue create --repo "$REPO" --title "Pin OpenUltron commit; review licence, dependencies, security policy" \
  --body "Pin a specific commit hash (do not track unreviewed main); review licence, dependency licences, release history, security policy, open issues." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Inspect install scripts and post-install hooks" \
  --body "Review OpenUltron install scripts and post-install hooks before any execution." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Review network calls, telemetry, update behaviour, data destinations" \
  --body "Audit OpenUltron for network calls, telemetry, auto-update behaviour, and where data is sent." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Static analysis and dependency vulnerability scanning" \
  --body "Run static analysis and dependency vulnerability scanning on OpenUltron before integration." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Test OpenUltron in disposable VM" \
  --body "Test in a disposable VM or OS user with no access to NOVA secrets or production data." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Prototype voice pipeline" \
  --body "Prototype voice STT (Whisper/faster-whisper), wake word (openWakeWord), TTS (Piper); benchmark Dutch and English separately." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Prototype screen perception and desktop control" \
  --body "Prototype screen perception and desktop control on the separate main PC only — never on Laptop 1 (Minecraft priority)." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Build NOVA adapters after security and reliability tests" \
  --body "Build NOVA adapters to OpenUltron capabilities only after passing security and reliability tests; narrow adapter to documented SDK/API." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

gh issue create --repo "$REPO" --title "Document platform limitations and licence obligations" \
  --body "Record reusable modules, API contracts, platform limits, modifications, and licence obligations in an Architecture Decision Record." \
  --milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

# ---------------------------------------------------------------------------
# Phase 5 — Engineering and Minecraft labs
# ---------------------------------------------------------------------------
gh milestone create "Phase 5 — Engineering and Minecraft labs" \
  --repo "$REPO" \
  --description "Git worktrees, isolated dependencies, test runner, static analysis, artifact collection, independent review, regression tests, temporary NeoForge servers, mod compilation, compatibility tests, protect production worlds."

gh issue create --repo "$REPO" --title "Git worktree creation for isolated builds" \
  --body "Support Git branches and worktrees for isolated development workspaces." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Isolated dependencies and virtual environments" \
  --body "Isolated Python virtual environments and dependency management per task/mission." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Automated builds and test runner" \
  --body "Automated builds and a test runner that executes inside restricted workspaces." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Static analysis and linting" \
  --body "Run static analysis and linting (Ruff, mypy/pyright) as part of the engineering lab pipeline." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Artifact collection and storage" \
  --body "Collect and store build/test artifacts with hashes and traceability." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Independent code review workflow" \
  --body "Independent review agent evaluates implementation; review and repair loop with bounded iterations." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Regression test storage" \
  --body "Store regression tests and re-run them on every relevant change." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Temporary NeoForge Minecraft test servers" \
  --body "Disposable NeoForge test servers with disposable worlds and backups; never use live production worlds as test environments." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Mod compilation and installation" \
  --body "Compile and install Minecraft mods in the isolated test lab." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Client/server compatibility tests and log analysis" \
  --body "Run client/server compatibility tests and automated log analysis for Minecraft mod work." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

gh issue create --repo "$REPO" --title "Never point test automation at live production Minecraft worlds" \
  --body "Enforce the rule: production server changes require a backup, release plan, and approval; test automation never targets live worlds by default." \
  --milestone "Phase 5 — Engineering and Minecraft labs"

# ---------------------------------------------------------------------------
# Phase 6 — Knowledge and documents
# ---------------------------------------------------------------------------
gh milestone create "Phase 6 — Knowledge and documents" \
  --repo "$REPO" \
  --description "Document upload (PDF/DOCX/TXT/MD/etc.), immutable storage, extraction/OCR, page-aware chunking, embeddings, keyword+vector search, collection access controls, citations, permission-isolation tests, prompt-injection tests."

gh issue create --repo "$REPO" --title "Document upload (PDF, DOCX, TXT, MD, XLSX, CSV, PPTX, images/OCR)" \
  --body "Support uploading documents through the dashboard with collection and access policy; compute SHA-256 and detect duplicates." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Immutable original file storage with SHA-256 deduplication" \
  --body "Store originals immutably; edits create new versions; deduplicate by content hash." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Text/table/metadata extraction and OCR path" \
  --body "Extract text, tables, images, and metadata; apply OCR when necessary for scanned documents and images." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Page-aware semantic chunking with source locators" \
  --body "Chunk documents by headings/pages while preserving page, heading, and section references for citations." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Embedding generation with local model" \
  --body "Generate embeddings using a local embedding model by default; store text, metadata, and vectors." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Keyword and vector search (pgvector first)" \
  --body "Implement keyword and vector search starting with pgvector; move to Qdrant only after measured need." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Collection-level access controls and sensitivity classification" \
  --body "Separate collections (Education, Health, Personal, Professional, etc.) with explicit access grants; sensitive documents not available to every agent." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Source citations with document/page references" \
  --body "Answers include exact supporting passages with document name and page/section wherever possible." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Retrieval permission-isolation tests" \
  --body "Test that agents cannot retrieve documents from collections they are not permitted to access." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Document owner correction, re-index, and deletion workflow" \
  --body "Allow document owners to correct metadata, move collections, re-index, and delete documents and derived indexes per retention policy." \
  --milestone "Phase 6 — Knowledge and documents"

gh issue create --repo "$REPO" --title "Prompt-injection tests using hostile document/web content" \
  --body "Test that instructions inside uploaded PDFs or web content cannot override NOVA policy, permissions, or tool grants." \
  --milestone "Phase 6 — Knowledge and documents"

# ---------------------------------------------------------------------------
# Phase 7 — Personal operations and voice
# ---------------------------------------------------------------------------
gh milestone create "Phase 7 — Personal operations and voice" \
  --repo "$REPO" \
  --description "Calendar read, task/reminder creation, daily planning, email draft, approval-controlled sending, mobile notifications, Dutch/English STT/TTS, wake word, notification escalation."

gh issue create --repo "$REPO" --title "Calendar read access" \
  --body "Read calendar events and availability; identify scheduling conflicts; suggest available time slots." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Personal task and reminder creation" \
  --body "Create personal tasks, reminders, and recurring events within permission policy." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Daily planning and briefings" \
  --body "Prepare practical daily/weekly schedules accounting for appointments, tasks, deadlines, breaks, and travel time." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Email draft generation" \
  --body "Draft and revise email replies; learn user's writing preferences; never invent commitments." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Approval-controlled email sending" \
  --body "Routine pre-authorised email can send independently; new commitments and sensitive messages require approval." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Mobile notifications and remote approval escalation" \
  --body "Dashboard → push/email → SMS → call escalation for approvals; calls only for urgent matters or explicit enablement." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Dutch/English voice STT" \
  --body "Speech-to-text using Whisper/faster-whisper; benchmark Dutch and English accuracy and latency separately." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Dutch/English voice TTS" \
  --body "Text-to-speech using Piper; validate Dutch voice quality and licence." \
  --milestone "Phase 7 — Personal operations and voice"

gh issue create --repo "$REPO" --title "Wake word (openWakeWord)" \
  --body "Wake-word detection with openWakeWord; push-to-talk as the initial default; wake word optional later." \
  --milestone "Phase 7 — Personal operations and voice"

# ---------------------------------------------------------------------------
# Phase 8 — Main-PC computer use
# ---------------------------------------------------------------------------
gh milestone create "Phase 8 — Main-PC computer use" \
  --repo "$REPO" \
  --description "Main PC node, screen capture, session manager, UI inspector, input controller, policy gate, visible indicator, emergency stop, activity detection, postcondition verification, session recorder, separate credentials."

gh issue create --repo "$REPO" --title "Main PC node agent" \
  --body "Deploy a NOVA node on the separate main PC for desktop UI control." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Screen capture" \
  --body "Capture authorised screen content; purpose-limited and retention-limited; do not log private screen content by default." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Session manager" \
  --body "Create, expire, and close controlled desktop sessions; short-lived scoped capabilities." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Window/UI inspector and vision interpreter" \
  --body "Identify applications, windows, and UI elements; interpret the current screen state." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Mouse/keyboard input controller" \
  --body "Mouse movement, clicks, keyboard input, and shortcuts within scoped sessions." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Policy gate for desktop operations" \
  --body "Every sensitive desktop operation passes through the Policy Gate; separate permissions for viewing, input, files, shell, and administration." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Visible active-control indicator" \
  --body "Show a persistent visible indicator whenever NOVA is controlling the desktop." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Global emergency stop" \
  --body "Provide an immediate pause/stop (emergency stop) control; after restart, NOVA stays paused until the user restarts it." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Human activity detection" \
  --body "Detect when the user is actively interacting with the PC; pause or yield control when appropriate." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Postcondition verification" \
  --body "Verify the expected result occurred after each desktop action; stop, recover safely, or request help on unexpected state." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Session recorder" \
  --body "Record permitted action metadata and evidence; avoid unnecessary recording of private screen content." \
  --milestone "Phase 8 — Main-PC computer use"

gh issue create --repo "$REPO" --title "Separate desktop node credentials" \
  --body "Use separate credentials for the desktop-control node, distinct from NOVA core credentials." \
  --milestone "Phase 8 — Main-PC computer use"

# ---------------------------------------------------------------------------
# Phase 9 — Advanced labs and perception
# ---------------------------------------------------------------------------
gh milestone create "Phase 9 — Advanced labs and perception" \
  --repo "$REPO" \
  --description "CAD/3D pipeline, STL/3MF/STEP, simulation lab, smart-home integrations, camera event detection, presence detection, resource/digital twin manager, camera privacy controls."

gh issue create --repo "$REPO" --title "CAD/3D pipeline" \
  --body "Support OpenSCAD, FreeCAD, CadQuery, Blender, MeshLab, and slicers for generating and editing CAD models." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "STL, 3MF, STEP generation and mesh inspection" \
  --body "Produce STL, 3MF, and STEP files; inspect mesh integrity, dimensions, clearances, and printability." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "Simulation lab" \
  --body "Python scientific computing, numerical/physical simulations, experiment matrices, parameter sweeps, reproducible reports." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "Smart-home integrations" \
  --body "Integrate Home Assistant, MQTT/Mosquitto, ESPHome, and ESP32 devices; distinguish monitoring from control." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "Camera event detection (after privacy/legal design)" \
  --body "Camera event detection only after explicit consent, lawful basis, privacy impact assessment, and access/retention design." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "Presence and event detection" \
  --body "Detect people entering/leaving; track presence between authorised camera zones; detect selected events and objects." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "Resource manager and digital twin manager" \
  --body "Resource-aware scheduling across nodes; digital twin manager for simulating system states." \
  --milestone "Phase 9 — Advanced labs and perception"

gh issue create --repo "$REPO" --title "Camera privacy controls" \
  --body "Camera privacy zones, recording controls, access logs, retention limits; encrypted, access-controlled video." \
  --milestone "Phase 9 — Advanced labs and perception"

# ---------------------------------------------------------------------------
# Phase 10 — Homelab migration and controlled self-improvement
# ---------------------------------------------------------------------------
gh milestone create "Phase 10 — Homelab migration and controlled self-improvement" \
  --repo "$REPO" \
  --description "Central host migration, encrypted backups/restore, disaster recovery, branch/test/review/release pipeline, no autonomous security changes, resource scheduling, advanced agent teams."

gh issue create --repo "$REPO" --title "Central host migration to dedicated homelab" \
  --body "Migrate NOVA services to a dedicated homelab using backups and tested restore; preserve mission state, memory, knowledge, and audit history." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

gh issue create --repo "$REPO" --title "Encrypted backups and restore-tested" \
  --body "Encrypted backups with tested restoration; define retention per data class." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

gh issue create --repo "$REPO" --title "Disaster recovery exercises" \
  --body "Run disaster recovery exercises to verify services can be restored without losing missions, memory, knowledge, or audit history." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

gh issue create --repo "$REPO" --title "Branch/test/review/release/rollback pipeline" \
  --body "Controlled self-improvement pipeline: branch, test, independent review, user approval, deploy, health checks, rollback if needed." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

gh issue create --repo "$REPO" --title "No autonomous changes to permissions, security controls, authentication, audit, or deployment rules" \
  --body "NOVA must never silently rewrite its own permissions, security controls, authentication, audit mechanisms, or deployment rules; changes require explicit user approval." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

gh issue create --repo "$REPO" --title "Resource scheduling improvements and predictive monitoring" \
  --body "Resource Manager evaluates CPU/RAM/GPU/disk/workload/thermal/urgency; predictive monitoring and node-level metrics." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

gh issue create --repo "$REPO" --title "Advanced agent teams" \
  --body "Expand to advanced agent teams across departments once the foundation is stable." \
  --milestone "Phase 10 — Homelab migration and controlled self-improvement"

echo "==> Done. All milestones and issues created on $REPO"
