# Create NOVA milestones and issues on GitHub.
# Review before running. Requires `gh` authenticated with write access to
# BigManMatice/virtual-assistant. Run from PowerShell.
#
# Usage: .\scripts\create-nova-github-tracking.ps1

$ErrorActionPreference = "Stop"
$repo = "BigManMatice/virtual-assistant"

Write-Host "==> Creating milestones and issues on $repo" -ForegroundColor Cyan

# Helper to create an issue under a milestone
function New-NovaIssue {
    param([string]$Title, [string]$Body, [string]$Milestone)
    gh issue create --repo $repo --title $Title --body $Body --milestone $Milestone | Out-Null
    Write-Host "  [+] $Title" -ForegroundColor Green
}

# ---------------------------------------------------------------------------
# Phase 0 — Inventory and foundations
# ---------------------------------------------------------------------------
gh milestone create "Phase 0 — Inventory and foundations" `
    --repo $repo `
    --description "Inventory all computers, confirm OS/CPU/RAM/GPU/storage/network, set up Python + frontend + linting + tests + CI + secret scanning, write core ADRs." | Out-Null
Write-Host "==> Phase 0 — Inventory and foundations" -ForegroundColor Yellow

New-NovaIssue -Title "Inventory Laptop 1, Laptop 2, Laptop 3, and separate main PC" `
    -Body "Record OS, CPU, RAM, GPU, storage, and network for all four computers. Exit criteria: hardware and network inventory complete." `
    -Milestone "Phase 0 — Inventory and foundations"

New-NovaIssue -Title "Confirm which machine can host central services after benchmarking" `
    -Body "Benchmark CPU/RAM/GPU/disk on each candidate and select the central NOVA host. Do not finalise until Laptop 3 and main PC are inventoried." `
    -Milestone "Phase 0 — Inventory and foundations"

New-NovaIssue -Title "Create private Git repository and protected main branch" `
    -Body "Set up the repo with a protected main branch. Repo already exists at BigManMatice/virtual-assistant; confirm branch protection rules." `
    -Milestone "Phase 0 — Inventory and foundations"

New-NovaIssue -Title "Set up Python project, frontend, linting, tests, CI, and secret scanning" `
    -Body "Initialise Python project (FastAPI), frontend (TypeScript + React + Vite), linting, test suite, CI pipeline, and secret scanning." `
    -Milestone "Phase 0 — Inventory and foundations"

New-NovaIssue -Title "Write core ADRs" `
    -Body "Write ADR-001 (central host/node placement), ADR-002 (PostgreSQL vs SQLite), ADR-003 (model router/provider policy), ADR-004 (workflow engine vs explicit state machine)." `
    -Milestone "Phase 0 — Inventory and foundations"

# ---------------------------------------------------------------------------
# Phase 1 — Core NOVA vertical slice
# ---------------------------------------------------------------------------
gh milestone create "Phase 1 — Core NOVA vertical slice" `
    --repo $repo `
    --description "FastAPI backend, database/migrations, auth, mission/task state machine, local model adapter, two agents + evaluator, sandboxed tool, approval/policy engine, artifact store, audit trail, minimal dashboard, restart/recovery tests." | Out-Null
Write-Host "==> Phase 1 — Core NOVA vertical slice" -ForegroundColor Yellow

New-NovaIssue -Title "FastAPI backend with health endpoint" `
    -Body "Build the FastAPI application with a /api/v1/health endpoint. Exit: service responds to health checks." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Database and migrations" `
    -Body "Set up PostgreSQL (target) or SQLite (prototype) with SQLAlchemy + Alembic migrations and the core tables from the database design." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Authentication boundary" `
    -Body "Require authentication for every non-public endpoint. Typed schemas, request IDs, idempotency keys for mutations." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Mission/task state machine and durable queue" `
    -Body "Implement mission and task state machines (Draft → Planned → Queued → Running → Verifying → Completed/Failed, etc.) with a durable persistent queue." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "One local model adapter" `
    -Body "Implement one local model runtime adapter (Ollama behind a model-independent adapter) with provider-neutral routing." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Two logical agents and one evaluator" `
    -Body "Create two logical agents with distinct roles and one independent evaluator for the first vertical slice." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Typed, sandboxed file tool" `
    -Body "Build a typed file tool that runs only inside an isolated, allowlisted workspace. Never arbitrary filesystem access." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Approval/policy engine" `
    -Body "Implement the Autonomy Policy Engine: scope, risk, confidence, and approval checks before any tool action executes." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Artifact store with content hashes" `
    -Body "Store artifacts (code, reports, CAD files) with SHA-256 hashes and traceable sources." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Audit trail" `
    -Body "Append-only audit events for security-relevant actions: actor, action, target, result, timestamp, trace_id." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Minimal dashboard" `
    -Body "Dashboard showing mission status, agent status, logs, artifacts, and approval inbox." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

New-NovaIssue -Title "Restart/recovery tests" `
    -Body "Verify mission state survives a NOVA restart; model outage produces a clear error rather than losing data." `
    -Milestone "Phase 1 — Core NOVA vertical slice"

# ---------------------------------------------------------------------------
# Phase 2 — Multi-node infrastructure
# ---------------------------------------------------------------------------
gh milestone create "Phase 2 — Multi-node infrastructure" `
    --repo $repo `
    --description "Node enrolment, identity, heartbeats, capability leases, restricted remote tool execution, reconnect handling, Tailscale transport, node revocation, add Laptop 2/3 and Laptop 1 with resource caps." | Out-Null
Write-Host "==> Phase 2 — Multi-node infrastructure" -ForegroundColor Yellow

New-NovaIssue -Title "Node enrolment and device identity" `
    -Body "Secure enrolment and per-node identity for registered computers." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Heartbeats and resource telemetry" `
    -Body "Node heartbeats reporting CPU, RAM, GPU, disk, active jobs, and health state." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Capability leases and task pulling per node" `
    -Body "Nodes pull only jobs assigned to them; verify signed job capability and expiry; task leases with heartbeats." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Restricted remote tool execution" `
    -Body "Run tasks in scoped workspace/container/user on remote nodes; return logs, artifacts, and exit status." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Reconnect handling and retry behaviour" `
    -Body "Handle temporary network loss with reconnect/retry; prevent missions from being permanently stuck on disconnect." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Secure Tailscale transport and node revocation" `
    -Body "Mutual authentication, encrypted transport, no public API exposure by default, and node revocation if a device is lost or compromised." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Add Laptop 2 and Laptop 3 after inventory" `
    -Body "Add Laptop 2 (ThinkPad E595) and Laptop 3 (Linux Mint) as nodes once their inventories are complete." `
    -Milestone "Phase 2 — Multi-node infrastructure"

New-NovaIssue -Title "Add Laptop 1 with resource caps and Minecraft priority" `
    -Body "Add Laptop 1 as a lightweight node with resource caps; protect Minecraft server workloads from NOVA inference competition." `
    -Milestone "Phase 2 — Multi-node infrastructure"

# ---------------------------------------------------------------------------
# Phase 3 — Model Intelligence
# ---------------------------------------------------------------------------
gh milestone create "Phase 3 — Model Intelligence" `
    --repo $repo `
    --description "Provider/model catalogue, local inference benchmark harness, department evaluation suites, model router with fallback and zero-spend mode, rate limits, scorecard, Arena research adapter, benchmark records." | Out-Null
Write-Host "==> Phase 3 — Model Intelligence" -ForegroundColor Yellow

New-NovaIssue -Title "Provider/model catalogue with provenance" `
    -Body "Maintain model/provider catalogue with release, licence, context size, modalities, hardware requirements, and terms." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Local inference benchmark harness" `
    -Body "Benchmark local models (Ollama, llama.cpp, vLLM) on actual NOVA workloads; measure latency, VRAM/RAM, throughput." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Department-specific evaluation suites" `
    -Body "Run task suites: Dutch conversation, code generation, Minecraft/Java debugging, document QA with citations, tool calling, structured output, reasoning, vision, summarisation." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Model router with fallback chain and budget controls" `
    -Body "Implement model router (LiteLLM or NOVA-owned) with permitted-provider fallback, hard zero-spend mode, and per-task budget." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Hard zero-spend mode" `
    -Body "Paid providers disabled by default; never silently fall back from free to paid; stop routing when budget is exhausted." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Rate limits and 429 backoff per provider" `
    -Body "Per-provider and per-key rate/concurrency limits; honour Retry-After, exponential backoff with jitter, circuit-break on 429." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Model selection scorecard" `
    -Body "Weighted scorecard: correctness 35%, reliability 15%, latency 15%, memory 15%, privacy 10%, cost 10%; hard constraints override weights." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Arena.ai research adapter" `
    -Body "Manual/research-only workflow for Arena model discovery and leaderboard tracking; no scraping in violation of terms; never upload confidential data." `
    -Milestone "Phase 3 — Model Intelligence"

New-NovaIssue -Title "Model benchmark run records and scorecards" `
    -Body "Save model identifier, version, runtime, quantisation, hardware, settings, test data, scores, latency, memory, cost, timestamp; versioned decision records." `
    -Milestone "Phase 3 — Model Intelligence"

# ---------------------------------------------------------------------------
# Phase 4 — OpenUltron/OpenJarvis audit and prototypes
# ---------------------------------------------------------------------------
gh milestone create "Phase 4 — OpenUltron/OpenJarvis audit and prototypes" `
    --repo $repo `
    --description "Pin and audit OpenUltron commit, inspect install scripts, review network/telemetry, static analysis, disposable VM test, voice/screen/desktop prototypes, NOVA adapters, document limitations/licence." | Out-Null
Write-Host "==> Phase 4 — OpenUltron/OpenJarvis audit and prototypes" -ForegroundColor Yellow

New-NovaIssue -Title "Pin OpenUltron commit; review licence, dependencies, security policy" `
    -Body "Pin a specific commit hash (do not track unreviewed main); review licence, dependency licences, release history, security policy, open issues." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Inspect install scripts and post-install hooks" `
    -Body "Review OpenUltron install scripts and post-install hooks before any execution." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Review network calls, telemetry, update behaviour, data destinations" `
    -Body "Audit OpenUltron for network calls, telemetry, auto-update behaviour, and where data is sent." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Static analysis and dependency vulnerability scanning" `
    -Body "Run static analysis and dependency vulnerability scanning on OpenUltron before integration." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Test OpenUltron in disposable VM" `
    -Body "Test in a disposable VM or OS user with no access to NOVA secrets or production data." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Prototype voice pipeline" `
    -Body "Prototype voice STT (Whisper/faster-whisper), wake word (openWakeWord), TTS (Piper); benchmark Dutch and English separately." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Prototype screen perception and desktop control" `
    -Body "Prototype screen perception and desktop control on the separate main PC only — never on Laptop 1 (Minecraft priority)." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Build NOVA adapters after security and reliability tests" `
    -Body "Build NOVA adapters to OpenUltron capabilities only after passing security and reliability tests; narrow adapter to documented SDK/API." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

New-NovaIssue -Title "Document platform limitations and licence obligations" `
    -Body "Record reusable modules, API contracts, platform limits, modifications, and licence obligations in an Architecture Decision Record." `
    -Milestone "Phase 4 — OpenUltron/OpenJarvis audit and prototypes"

# ---------------------------------------------------------------------------
# Phase 5 — Engineering and Minecraft labs
# ---------------------------------------------------------------------------
gh milestone create "Phase 5 — Engineering and Minecraft labs" `
    --repo $repo `
    --description "Git worktrees, isolated dependencies, test runner, static analysis, artifact collection, independent review, regression tests, temporary NeoForge servers, mod compilation, compatibility tests, protect production worlds." | Out-Null
Write-Host "==> Phase 5 — Engineering and Minecraft labs" -ForegroundColor Yellow

New-NovaIssue -Title "Git worktree creation for isolated builds" `
    -Body "Support Git branches and worktrees for isolated development workspaces." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Isolated dependencies and virtual environments" `
    -Body "Isolated Python virtual environments and dependency management per task/mission." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Automated builds and test runner" `
    -Body "Automated builds and a test runner that executes inside restricted workspaces." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Static analysis and linting" `
    -Body "Run static analysis and linting (Ruff, mypy/pyright) as part of the engineering lab pipeline." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Artifact collection and storage" `
    -Body "Collect and store build/test artifacts with hashes and traceability." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Independent code review workflow" `
    -Body "Independent review agent evaluates implementation; review and repair loop with bounded iterations." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Regression test storage" `
    -Body "Store regression tests and re-run them on every relevant change." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Temporary NeoForge Minecraft test servers" `
    -Body "Disposable NeoForge test servers with disposable worlds and backups; never use live production worlds as test environments." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Mod compilation and installation" `
    -Body "Compile and install Minecraft mods in the isolated test lab." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Client/server compatibility tests and log analysis" `
    -Body "Run client/server compatibility tests and automated log analysis for Minecraft mod work." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

New-NovaIssue -Title "Never point test automation at live production Minecraft worlds" `
    -Body "Enforce the rule: production server changes require a backup, release plan, and approval; test automation never targets live worlds by default." `
    -Milestone "Phase 5 — Engineering and Minecraft labs"

# ---------------------------------------------------------------------------
# Phase 6 — Knowledge and documents
# ---------------------------------------------------------------------------
gh milestone create "Phase 6 — Knowledge and documents" `
    --repo $repo `
    --description "Document upload (PDF/DOCX/TXT/MD/etc.), immutable storage, extraction/OCR, page-aware chunking, embeddings, keyword+vector search, collection access controls, citations, permission-isolation tests, prompt-injection tests." | Out-Null
Write-Host "==> Phase 6 — Knowledge and documents" -ForegroundColor Yellow

New-NovaIssue -Title "Document upload (PDF, DOCX, TXT, MD, XLSX, CSV, PPTX, images/OCR)" `
    -Body "Support uploading documents through the dashboard with collection and access policy; compute SHA-256 and detect duplicates." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Immutable original file storage with SHA-256 deduplication" `
    -Body "Store originals immutably; edits create new versions; deduplicate by content hash." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Text/table/metadata extraction and OCR path" `
    -Body "Extract text, tables, images, and metadata; apply OCR when necessary for scanned documents and images." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Page-aware semantic chunking with source locators" `
    -Body "Chunk documents by headings/pages while preserving page, heading, and section references for citations." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Embedding generation with local model" `
    -Body "Generate embeddings using a local embedding model by default; store text, metadata, and vectors." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Keyword and vector search (pgvector first)" `
    -Body "Implement keyword and vector search starting with pgvector; move to Qdrant only after measured need." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Collection-level access controls and sensitivity classification" `
    -Body "Separate collections (Education, Health, Personal, Professional, etc.) with explicit access grants; sensitive documents not available to every agent." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Source citations with document/page references" `
    -Body "Answers include exact supporting passages with document name and page/section wherever possible." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Retrieval permission-isolation tests" `
    -Body "Test that agents cannot retrieve documents from collections they are not permitted to access." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Document owner correction, re-index, and deletion workflow" `
    -Body "Allow document owners to correct metadata, move collections, re-index, and delete documents and derived indexes per retention policy." `
    -Milestone "Phase 6 — Knowledge and documents"

New-NovaIssue -Title "Prompt-injection tests using hostile document/web content" `
    -Body "Test that instructions inside uploaded PDFs or web content cannot override NOVA policy, permissions, or tool grants." `
    -Milestone "Phase 6 — Knowledge and documents"

# ---------------------------------------------------------------------------
# Phase 7 — Personal operations and voice
# ---------------------------------------------------------------------------
gh milestone create "Phase 7 — Personal operations and voice" `
    --repo $repo `
    --description "Calendar read, task/reminder creation, daily planning, email draft, approval-controlled sending, mobile notifications, Dutch/English STT/TTS, wake word, notification escalation." | Out-Null
Write-Host "==> Phase 7 — Personal operations and voice" -ForegroundColor Yellow

New-NovaIssue -Title "Calendar read access" `
    -Body "Read calendar events and availability; identify scheduling conflicts; suggest available time slots." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Personal task and reminder creation" `
    -Body "Create personal tasks, reminders, and recurring events within permission policy." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Daily planning and briefings" `
    -Body "Prepare practical daily/weekly schedules accounting for appointments, tasks, deadlines, breaks, and travel time." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Email draft generation" `
    -Body "Draft and revise email replies; learn user's writing preferences; never invent commitments." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Approval-controlled email sending" `
    -Body "Routine pre-authorised email can send independently; new commitments and sensitive messages require approval." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Mobile notifications and remote approval escalation" `
    -Body "Dashboard → push/email → SMS → call escalation for approvals; calls only for urgent matters or explicit enablement." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Dutch/English voice STT" `
    -Body "Speech-to-text using Whisper/faster-whisper; benchmark Dutch and English accuracy and latency separately." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Dutch/English voice TTS" `
    -Body "Text-to-speech using Piper; validate Dutch voice quality and licence." `
    -Milestone "Phase 7 — Personal operations and voice"

New-NovaIssue -Title "Wake word (openWakeWord)" `
    -Body "Wake-word detection with openWakeWord; push-to-talk as the initial default; wake word optional later." `
    -Milestone "Phase 7 — Personal operations and voice"

# ---------------------------------------------------------------------------
# Phase 8 — Main-PC computer use
# ---------------------------------------------------------------------------
gh milestone create "Phase 8 — Main-PC computer use" `
    --repo $repo `
    --description "Main PC node, screen capture, session manager, UI inspector, input controller, policy gate, visible indicator, emergency stop, activity detection, postcondition verification, session recorder, separate credentials." | Out-Null
Write-Host "==> Phase 8 — Main-PC computer use" -ForegroundColor Yellow

New-NovaIssue -Title "Main PC node agent" `
    -Body "Deploy a NOVA node on the separate main PC for desktop UI control." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Screen capture" `
    -Body "Capture authorised screen content; purpose-limited and retention-limited; do not log private screen content by default." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Session manager" `
    -Body "Create, expire, and close controlled desktop sessions; short-lived scoped capabilities." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Window/UI inspector and vision interpreter" `
    -Body "Identify applications, windows, and UI elements; interpret the current screen state." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Mouse/keyboard input controller" `
    -Body "Mouse movement, clicks, keyboard input, and shortcuts within scoped sessions." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Policy gate for desktop operations" `
    -Body "Every sensitive desktop operation passes through the Policy Gate; separate permissions for viewing, input, files, shell, and administration." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Visible active-control indicator" `
    -Body "Show a persistent visible indicator whenever NOVA is controlling the desktop." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Global emergency stop" `
    -Body "Provide an immediate pause/stop (emergency stop) control; after restart, NOVA stays paused until the user restarts it." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Human activity detection" `
    -Body "Detect when the user is actively interacting with the PC; pause or yield control when appropriate." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Postcondition verification" `
    -Body "Verify the expected result occurred after each desktop action; stop, recover safely, or request help on unexpected state." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Session recorder" `
    -Body "Record permitted action metadata and evidence; avoid unnecessary recording of private screen content." `
    -Milestone "Phase 8 — Main-PC computer use"

New-NovaIssue -Title "Separate desktop node credentials" `
    -Body "Use separate credentials for the desktop-control node, distinct from NOVA core credentials." `
    -Milestone "Phase 8 — Main-PC computer use"

# ---------------------------------------------------------------------------
# Phase 9 — Advanced labs and perception
# ---------------------------------------------------------------------------
gh milestone create "Phase 9 — Advanced labs and perception" `
    --repo $repo `
    --description "CAD/3D pipeline, STL/3MF/STEP, simulation lab, smart-home integrations, camera event detection, presence detection, resource/digital twin manager, camera privacy controls." | Out-Null
Write-Host "==> Phase 9 — Advanced labs and perception" -ForegroundColor Yellow

New-NovaIssue -Title "CAD/3D pipeline" `
    -Body "Support OpenSCAD, FreeCAD, CadQuery, Blender, MeshLab, and slicers for generating and editing CAD models." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "STL, 3MF, STEP generation and mesh inspection" `
    -Body "Produce STL, 3MF, and STEP files; inspect mesh integrity, dimensions, clearances, and printability." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "Simulation lab" `
    -Body "Python scientific computing, numerical/physical simulations, experiment matrices, parameter sweeps, reproducible reports." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "Smart-home integrations" `
    -Body "Integrate Home Assistant, MQTT/Mosquitto, ESPHome, and ESP32 devices; distinguish monitoring from control." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "Camera event detection (after privacy/legal design)" `
    -Body "Camera event detection only after explicit consent, lawful basis, privacy impact assessment, and access/retention design." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "Presence and event detection" `
    -Body "Detect people entering/leaving; track presence between authorised camera zones; detect selected events and objects." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "Resource manager and digital twin manager" `
    -Body "Resource-aware scheduling across nodes; digital twin manager for simulating system states." `
    -Milestone "Phase 9 — Advanced labs and perception"

New-NovaIssue -Title "Camera privacy controls" `
    -Body "Camera privacy zones, recording controls, access logs, retention limits; encrypted, access-controlled video." `
    -Milestone "Phase 9 — Advanced labs and perception"

# ---------------------------------------------------------------------------
# Phase 10 — Homelab migration and controlled self-improvement
# ---------------------------------------------------------------------------
gh milestone create "Phase 10 — Homelab migration and controlled self-improvement" `
    --repo $repo `
    --description "Central host migration, encrypted backups/restore, disaster recovery, branch/test/review/release pipeline, no autonomous security changes, resource scheduling, advanced agent teams." | Out-Null
Write-Host "==> Phase 10 — Homelab migration and controlled self-improvement" -ForegroundColor Yellow

New-NovaIssue -Title "Central host migration to dedicated homelab" `
    -Body "Migrate NOVA services to a dedicated homelab using backups and tested restore; preserve mission state, memory, knowledge, and audit history." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

New-NovaIssue -Title "Encrypted backups and restore-tested" `
    -Body "Encrypted backups with tested restoration; define retention per data class." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

New-NovaIssue -Title "Disaster recovery exercises" `
    -Body "Run disaster recovery exercises to verify services can be restored without losing missions, memory, knowledge, or audit history." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

New-NovaIssue -Title "Branch/test/review/release/rollback pipeline" `
    -Body "Controlled self-improvement pipeline: branch, test, independent review, user approval, deploy, health checks, rollback if needed." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

New-NovaIssue -Title "No autonomous changes to permissions, security controls, authentication, audit, or deployment rules" `
    -Body "NOVA must never silently rewrite its own permissions, security controls, authentication, audit mechanisms, or deployment rules; changes require explicit user approval." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

New-NovaIssue -Title "Resource scheduling improvements and predictive monitoring" `
    -Body "Resource Manager evaluates CPU/RAM/GPU/disk/workload/thermal/urgency; predictive monitoring and node-level metrics." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

New-NovaIssue -Title "Advanced agent teams" `
    -Body "Expand to advanced agent teams across departments once the foundation is stable." `
    -Milestone "Phase 10 — Homelab migration and controlled self-improvement"

Write-Host "==> Done. All 11 milestones and 92 issues created on $repo" -ForegroundColor Cyan
