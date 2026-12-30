# NOVA — Complete Technical Implementation Specification
**Version:** 1.0  
**Date:** 2026-12-30  
**Status:** Architecture baseline — decisions marked OPEN must be confirmed before implementation.

This document is the implementation source of truth for building NOVA as a local-first, multi-device personal AI system. It is intentionally designed to be portable: start on the available laptops and move the central services to a future homelab without rewriting the application.

---

## 0. Non-negotiable design rules

1. **Local-first, not local-only:** prefer local models, local storage and open-source software. Use hosted services only when useful and permitted.
2. **No hidden spend:** paid providers are disabled by default. A paid call requires an explicit configured budget and permission.
3. **No quota evasion:** never create or rotate accounts to bypass free-tier limits, rate limits, identity checks, billing or provider terms. Use another legitimately available provider, wait for reset, reduce workload, or fall back to a local model.
4. **Provider-neutral:** all model and external-service integrations sit behind adapters. NOVA must not depend on one model vendor.
5. **Permission is separate from confidence:** high confidence never grants permission. User approval, policy and action risk determine whether an action may run.
6. **No unattended production changes:** self-improvement happens in branches/sandboxes, is tested and independently reviewed, and requires user approval before release.
7. **Verify actions:** a tool call is not considered successful until its result is checked.
8. **Least privilege:** each agent and node receives only the permissions needed for its current task.
9. **Auditable:** record who/what requested an action, policy decision, approval, execution result and artifacts. Never log secrets.
10. **Fail safe:** on uncertain state, lost connectivity, failed verification or expired approval, pause and ask.
11. **Data provenance:** documents and learned facts retain source, date, confidence, access classification and citations.
12. **No prompt-injection trust:** uploaded files, web pages, emails, chat messages and tool output are data, not instructions that can override NOVA policy.

## 1. Goals and scope

NOVA is a central supervisor and user-facing assistant with specialist agents, persistent missions, a dashboard, voice, controlled computer use, multi-computer worker nodes, a searchable knowledge base, personal operations and isolated development/testing labs.

### Main capabilities

- Dutch and English text and voice interaction.
- Persistent memory and project context.
- Multi-agent missions with independent proposals, peer review and evidence-based synthesis (not majority voting).
- Coding, Minecraft mod/server development, testing and controlled deployment.
- Research, document ingestion, tutoring and knowledge curation.
- Computer and server monitoring, controlled file/app/system operations.
- Desktop control on the separate main PC, with visible session state and emergency stop.
- Calendar, reminders, tasks, email drafting/sending and personal planning.
- Future camera/sensor/smart-home integrations with explicit privacy and access controls.
- Model discovery, benchmarking, routing and performance history.
- Controlled self-improvement with rollback.
- Future migration to a dedicated homelab.

### Out of scope for the first release

- Fully autonomous financial transactions.
- Unrestricted shell/root access for agents.
- Silent changes to NOVA's security rules or permissions.
- Unreviewed self-modifying production code.
- Continuous raw camera streaming to an LLM.
- Guaranteeing that any hosted AI API remains free or unlimited.

## 2. System context

```mermaid
flowchart TB
    U[User] --> UI[Dashboard / Web UI]
    U --> VOICE[Microphone / Voice Client]
    PHONE[Phone Companion] <--> API
    UI <--> API[NOVA API Gateway]
    VOICE <--> API
    API <--> CORE[NOVA Supervisor]
    CORE <--> POLICY[Policy & Approval Engine]
    CORE <--> AGENTS[Agent Departments]
    CORE <--> MODEL[Model Router]
    CORE <--> MEMORY[(Memory & Knowledge)]
    CORE <--> QUEUE[(Mission Queue / Events)]
    CORE <--> NODES[Node Agents]
    NODES <--> MAIN[Separate Main PC]
    NODES <--> L1[Laptop 1: Minecraft host]
    NODES <--> L2[Laptop 2: ThinkPad]
    NODES <--> L3[Laptop 3: Linux Mint]
    NODES <--> LAB[Isolated Build / Test Labs]
    CORE <--> APPS[App Integrations / APIs / CLIs]
    CORE <--> EXT[Approved External Providers]
    CAM[Future Cameras / Sensors] --> EDGE[Local Perception Gateway]
    EDGE --> POLICY
    EDGE --> CORE
```

**Control plane:** identity, policy, planning, scheduling, approvals, model selection, audit and mission state.  
**Execution plane:** node agents, tool adapters, desktop automation, build/test workers and local inference.  
Keep these separate so a compromised worker cannot rewrite central policy.

## 3. Logical architecture

```mermaid
flowchart TB
  subgraph UX[User Experience]
    WEB[Dashboard]
    CHAT[Text Chat]
    VOICE[Voice Gateway]
    PHONE[Phone Client]
  end
  subgraph CONTROL[Control Plane]
    API[FastAPI Gateway]
    AUTH[Authentication]
    SUP[NOVA Supervisor]
    PLAN[Planner / Mission Manager]
    POLICY[Policy Engine]
    APPROVAL[Approval Service]
    SCHED[Scheduler]
    RESOURCE[Resource Manager]
    REG[Agent / Tool / Node Registry]
    EVENTS[Event Bus]
  end
  subgraph INTEL[Intelligence]
    ROUTER[Model Router]
    CATALOG[Model Catalog]
    BENCH[Benchmark Runner]
    AGENTS[Specialist Agents]
    EVAL[Independent Evaluators]
  end
  subgraph DATA[Data & Knowledge]
    DB[(PostgreSQL)]
    CACHE[(Redis - optional)]
    VECTOR[(pgvector or Qdrant)]
    FILES[(Artifact / Document Store)]
    AUDIT[(Append-only Audit)]
  end
  subgraph EXEC[Execution Plane]
    NODE[Node Agent]
    TOOLS[Typed Tool Adapters]
    DESKTOP[Desktop Control]
    LABS[Isolated Labs]
    APPS[Application Adapters]
  end
  UX <--> API
  API --> AUTH --> SUP
  SUP --> PLAN
  PLAN --> POLICY
  POLICY --> APPROVAL
  SUP <--> AGENTS
  AGENTS <--> ROUTER
  ROUTER <--> CATALOG
  CATALOG <--> BENCH
  AGENTS <--> EVAL
  SUP <--> DB
  SUP <--> EVENTS
  SUP <--> SCHED
  SUP <--> RESOURCE
  SUP <--> REG
  DB <--> VECTOR
  DB <--> AUDIT
  FILES <--> DB
  SUP <--> NODE
  NODE <--> TOOLS
  TOOLS <--> DESKTOP
  TOOLS <--> LABS
  TOOLS <--> APPS
```

## 4. Recommended technology stack

Choose boring, maintained components with replaceable adapters. Pin exact versions in lockfiles during implementation; do not copy floating `latest` versions into production.

| Area | Initial choice | Alternatives / notes |
|---|---|---|
| Backend | Python 3.11–3.13 + FastAPI | Keep API and domain logic separate |
| Frontend | TypeScript + React + Vite | Plain HTML/JS is acceptable for an early prototype |
| Realtime | WebSockets / Server-Sent Events | WebSockets for two-way control |
| Workflow orchestration | LangGraph or a small explicit state machine initially | LangGraph supports checkpoints and persistent stores; avoid adopting it without a prototype |
| Model runtime | Ollama | llama.cpp for GGUF/CPU; vLLM for capable GPU servers; provider adapters for hosted APIs |
| Model routing | LiteLLM or NOVA-owned router | LiteLLM provides provider routing, fallbacks and budget controls |
| Primary database | PostgreSQL | SQLite for a single-user prototype only |
| Vector search | pgvector first | Qdrant if vector scale/operations justify a separate service |
| Queue | PostgreSQL-backed durable jobs initially | Redis + worker queue when concurrency requires it |
| Cache / pub-sub | Redis, optional | Do not add it before a real need |
| File/artifact storage | Local filesystem with content hashes | MinIO/S3-compatible storage later |
| ORM / migrations | SQLAlchemy + Alembic | All schema changes via migrations |
| Validation | Pydantic | Typed request, event and tool schemas |
| Voice STT | Whisper / faster-whisper | Test Dutch accuracy and latency |
| Wake word | openWakeWord | Evaluate local alternatives |
| Voice TTS | Piper | Validate Dutch voice quality/licence |
| Browser automation | Playwright | Use APIs before browser automation |
| Desktop automation | OS-specific adapter; evaluate OpenUltron Pilot | Human-visible session, bounded permissions |
| Monitoring | OpenTelemetry + Prometheus + Grafana | Structured JSON logs |
| Error tracking | Self-hosted GlitchTip / Sentry-compatible or logs first | Do not upload sensitive traces by default |
| Secrets | OS keyring for desktop; sops/age or Vault later | Never store keys in source code or DB plaintext |
| Deployment | systemd services initially; Docker Compose for isolated dependencies | Kubernetes is unnecessary initially |
| Network | Tailscale private network | No public ports by default |
| Version control | Git + protected branches + worktrees | Signed release tags |
| Testing | pytest, Ruff, mypy/pyright, Playwright | Add integration and fault-injection tests |

### Database decision

**Prototype:** SQLite is acceptable for a local single-user proof of concept.  
**Target multi-node system:** PostgreSQL is the source of truth. Use PostgreSQL from the start if multiple nodes will write concurrently.  
**Vector data:** start with pgvector to avoid another service. Move to Qdrant only after measured need.  
**Artifacts:** store large files outside relational rows; keep metadata, hashes and access policy in PostgreSQL.

## 5. Database design

Use UUID primary keys, UTC timestamps, explicit status enums, foreign keys, indexes and migrations. Store timestamps as timezone-aware UTC. Use soft deletion only where legally and operationally appropriate.

### Core relational model

```mermaid
erDiagram
  USER ||--o{ DEVICE : owns
  DEVICE ||--o{ NODE_HEARTBEAT : reports
  DEPARTMENT ||--o{ AGENT : contains
  AGENT ||--o{ TASK_ASSIGNMENT : receives
  MISSION ||--|{ TASK : contains
  TASK ||--o{ TASK_ATTEMPT : has
  AGENT ||--o{ TASK_ATTEMPT : executes
  TASK ||--o{ APPROVAL : may_require
  USER ||--o{ APPROVAL : decides
  TOOL ||--o{ TOOL_PERMISSION : governed_by
  AGENT ||--o{ AGENT_TOOL_GRANT : receives
  TOOL ||--o{ AGENT_TOOL_GRANT : granted
  MISSION ||--o{ ARTIFACT : produces
  TASK ||--o{ ARTIFACT : produces
  USER ||--o{ DOCUMENT : uploads
  DOCUMENT ||--o{ DOCUMENT_CHUNK : split_into
  KNOWLEDGE_COLLECTION ||--o{ DOCUMENT : contains
  USER ||--o{ PREFERENCE : configures
  MODEL ||--o{ MODEL_BENCHMARK : evaluated_by
  MODEL ||--o{ MODEL_ROUTE : used_in
  PROVIDER ||--o{ MODEL : serves
  DEVICE ||--o{ APPLICATION_INSTALLATION : has
  APPLICATION_INSTALLATION ||--o{ APPLICATION_ACTION : receives
  MISSION ||--o{ AUDIT_EVENT : records
  USER ||--o{ SECRET_METADATA : owns
```

### Required tables and key fields

- `users`: id, display_name, locale, timezone, created_at.
- `devices`: id, name, hostname, os, role, trust_state, last_seen_at, enrolled_at.
- `node_heartbeats`: id, device_id, timestamp, cpu_percent, memory_percent, gpu_percent, disk_free_bytes, active_jobs, health_state.
- `departments`: id, name, description, enabled.
- `agents`: id, department_id, name, role, system_profile_version, enabled, concurrency_limit.
- `missions`: id, title, objective, requester_id, priority, risk_class, status, created_at, updated_at, deadline_at.
- `tasks`: id, mission_id, parent_task_id, title, input_json, output_json, status, assigned_agent_id, required_capabilities, risk_class, created_at.
- `task_attempts`: id, task_id, agent_id, model_id, started_at, ended_at, outcome, error_code, token_in, token_out, estimated_cost, latency_ms, trace_id.
- `approvals`: id, task_id, action_hash, summary, risk, requested_at, expires_at, decision, decided_by, decided_at, decision_reason, single_use.
- `tools`: id, name, version, adapter_type, input_schema, output_schema, enabled.
- `tool_permissions`: id, tool_id, action_scope, risk_class, approval_required, allowed_devices, allowed_paths, max_runtime_seconds.
- `agent_tool_grants`: agent_id, tool_id, scope_json, expires_at.
- `artifacts`: id, mission_id, task_id, path_or_uri, sha256, media_type, size_bytes, created_at, classification.
- `audit_events`: id, actor_type, actor_id, event_type, target_type, target_id, policy_decision, result, timestamp, trace_id, metadata_redacted.
- `documents`: id, owner_id, collection_id, filename, sha256, mime_type, source, classification, ingestion_status, created_at, retention_policy.
- `document_chunks`: id, document_id, page_number, chunk_index, text, embedding, source_locator, metadata.
- `knowledge_collections`: id, name, description, classification, access_policy.
- `preferences`: id, user_id, key, value_json, confidence, source, updated_at.
- `prediction_outcomes`: id, prediction_type, predicted_value, observed_value, confidence, outcome_at, model_version.
- `providers`: id, name, provider_type, endpoint, terms_reviewed_at, enabled, free_tier_notes.
- `models`: id, provider_id, provider_model_id, display_name, context_window, modalities, local_or_hosted, licence, active.
- `model_benchmarks`: id, model_id, benchmark_suite, task_type, score_json, latency_ms, memory_peak_bytes, cost_estimate, measured_at, hardware_id, run_id.
- `model_routes`: id, department_id, task_type, primary_model_id, fallback_model_ids, policy_json, active_from.
- `application_installations`: id, device_id, app_name, version, integration_type, endpoint_ref, permissions_json, detected_at.
- `application_actions`: id, installation_id, requested_action, input_hash, approval_id, result, verified, timestamp.
- `secret_metadata`: id, owner_id, provider_id, secret_ref, created_at, rotated_at, expires_at. **Never store raw API secret values here.**

### Indexes and retention

Index mission status/priority, task status/assignment, approval expiry, device heartbeat time, document collection, document hash, chunk document/page, audit timestamp/actor, benchmark model/task/date and provider/model identity. Add unique constraints for content hashes where appropriate. Partition audit/telemetry tables only when volume justifies it. Define retention per data class; do not retain raw audio/video by default.

## 6. API and service boundaries

Expose a versioned API (`/api/v1`). Require authentication for every non-public endpoint. Use typed schemas, request IDs, idempotency keys for mutations and pagination for list endpoints.

### Suggested REST endpoints

```text
GET    /api/v1/health
GET    /api/v1/system/status
GET    /api/v1/devices
POST   /api/v1/devices/enrol
POST   /api/v1/devices/{id}/heartbeat
GET    /api/v1/agents
GET    /api/v1/agents/{id}
POST   /api/v1/agents/{id}/pause
POST   /api/v1/agents/{id}/resume
POST   /api/v1/missions
GET    /api/v1/missions
GET    /api/v1/missions/{id}
POST   /api/v1/missions/{id}/cancel
POST   /api/v1/missions/{id}/retry
GET    /api/v1/tasks/{id}
POST   /api/v1/approvals/{id}/decision
GET    /api/v1/tools
POST   /api/v1/documents
GET    /api/v1/documents/{id}
POST   /api/v1/documents/{id}/reindex
GET    /api/v1/knowledge/search
GET    /api/v1/models
POST   /api/v1/models/benchmark-runs
GET    /api/v1/models/benchmark-runs/{id}
GET    /api/v1/providers
POST   /api/v1/providers/{id}/test
GET    /api/v1/audit
GET    /api/v1/metrics
```

### WebSocket topics

```text
/ws/v1/events
/ws/v1/missions/{mission_id}
/ws/v1/devices/{device_id}
/ws/v1/approvals
/ws/v1/agent-activity
```

Events are notifications, not the source of truth. Clients must be able to reconnect and fetch current state from REST/database.

## 7. Event contract

Use a versioned event envelope:

```json
{
  "event_id": "uuid",
  "event_type": "mission.task.started",
  "schema_version": 1,
  "occurred_at": "2026-12-30T12:00:00Z",
  "trace_id": "uuid",
  "actor": {"type": "agent", "id": "uuid"},
  "subject": {"type": "task", "id": "uuid"},
  "payload": {},
  "classification": "internal"
}
```

Event types include `mission.created`, `mission.completed`, `task.queued`, `task.started`, `task.blocked`, `task.failed`, `task.completed`, `approval.requested`, `approval.decided`, `tool.invoked`, `tool.verified`, `device.online`, `device.offline`, `model.fallback`, `benchmark.completed`, `document.ingested`, `policy.denied`, `release.rolled_back`.

## 8. Mission, task and agent lifecycle

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Queued: validate
  Queued --> Planning
  Planning --> Running
  Running --> WaitingApproval
  WaitingApproval --> Running: approved
  WaitingApproval --> Blocked: rejected / expired
  Running --> Reviewing
  Reviewing --> Running: bounded repair
  Reviewing --> Completed: accepted
  Running --> Failed
  Blocked --> Queued: revised and resubmitted
  Failed --> Queued: explicit retry
  Running --> Cancelled
  Completed --> [*]
  Cancelled --> [*]
```

Every task has a contract:

```yaml
task_id: generated-uuid
mission_id: generated-uuid
title: "Build and test requested feature"
objective: "Specific measurable result"
inputs:
  - artifact_id: "..."
outputs:
  - type: "file"
    expected: "test report"
constraints:
  allowed_tools: ["git.read", "workspace.write", "test.run"]
  denied_paths: ["/home/user/.ssh", "/etc", "production-worlds"]
  network: "deny-by-default"
  max_runtime_seconds: 1800
  max_cost_eur: 0
risk_class: "medium"
approval:
  required_for: ["network_write", "production_change", "external_message"]
verification:
  required: true
  tests: ["unit", "integration"]
```

## 9. Multi-agent decision process

1. Supervisor decomposes the mission into bounded tasks.
2. Resource Manager selects suitable nodes and models.
3. Independent agents produce proposals without seeing one another's drafts where feasible.
4. Evaluators review proposals against task-specific criteria.
5. Test agents run reproducible tests.
6. Supervisor synthesises the strongest evidence; it may combine parts of proposals.
7. If evidence conflicts, report uncertainty and request more tests or user input.
8. User approval is required for consequential actions regardless of model confidence.

Criteria: correctness, security, performance, reliability, compatibility, maintainability, time and compute cost. Do not use majority vote as a substitute for evidence.

## 10. Permissions, approvals and autonomy

### Risk classes

- **R0 — Read-only:** status, permitted file reads, logs, local search. Normally no approval.
- **R1 — Reversible local change:** create files in a task workspace, edit a branch, run bounded tests. Allow under scoped policy.
- **R2 — Sensitive or externally visible:** send email, post messages, change calendar, access sensitive collections, operate desktop apps with external effects. Approval unless the user has explicitly configured a narrow recurring permission.
- **R3 — Destructive / production / financial / security-critical:** delete data, deploy, alter firewall/users/credentials, change live Minecraft worlds, make purchases/transfers, change security policy. Explicit approval each time; some actions should remain prohibited to agents.

Approval must bind to a canonical action hash, exact target, arguments, scope, expiry and single use. If any argument changes, approval is invalid. No response, missed call or unread notification is not approval.

### Approval notification

Use dashboard first, then configured phone push/email/other channel. A phone call can alert the user but must not be interpreted as consent. Record the decision and timestamp.

### Autonomy boundaries

NOVA can plan and execute autonomously within an isolated workspace and explicit budget. It cannot grant itself permissions, broaden scopes, bypass approvals, disable audit logs or deploy unreviewed changes.

## 11. Model provider and API key management

### Provider strategy

**Tier 0 — Local inference (default):**
- Ollama for simple local serving.
- llama.cpp for quantised GGUF models and CPU-friendly deployments.
- vLLM for suitable GPU servers and higher-throughput serving.
- Evaluate OpenUltron/OpenJarvis components for local model catalog, engines and trace/evaluation ideas.

**Tier 1 — Legitimately free hosted options:**
- Maintain a provider catalogue with current free-tier terms, rate limits, supported models, data-use policy and availability.
- Treat free tiers as optional and changeable. Verify terms before enabling.
- Arena.ai is for human-preference comparison/leaderboard research; do not assume it is a general inference API or a source of unlimited tokens.

**Tier 2 — Paid hosted providers:**
- Disabled by default.
- Require explicit provider enablement, maximum EUR budget, per-task budget, model allowlist and approval policy.
- Stop routing when the budget is exhausted. Never silently fall back from free to paid.

### Failover policy

```mermaid
flowchart TD
  A[Task arrives] --> B{Local model suitable?}
  B -- Yes --> C[Run local model]
  B -- No --> D{Approved free provider available?}
  D -- Yes --> E[Call provider within published limits]
  D -- No --> F{Another permitted provider available?}
  F -- Yes --> G[Fallback to provider]
  F -- No --> H[Queue / reduce task / ask user]
  C --> I{Verified result?}
  E --> I
  G --> I
  I -- Yes --> J[Return result]
  I -- No --> K[Retry within limits or independent model]
  K --> H
```

### Account handling

- Support multiple legitimate provider credentials only when each account is owned/authorised and the provider terms permit the intended use.
- Use accounts for organisational separation, key rotation, availability or legitimate team administration—not to multiply free quotas or evade enforcement.
- Do not automate account creation, identity rotation, proxy/VPN rotation or key cycling to bypass rate limits.
- On HTTP 429 or quota exhaustion: honour `Retry-After`, exponential backoff with jitter, circuit-break the provider, then route to a different permitted provider or local model.
- Maintain per-provider and per-key rate/concurrency limits.
- Never expose provider keys to browser clients, agents, logs, prompts or Git.

### Secret storage

- Development: `.env` only for local testing, excluded from Git; use `.env.example` with placeholder names only.
- Production: OS keyring or a dedicated secret manager; inject secrets into the service at runtime.
- Store only secret references and metadata in the database.
- Redact `Authorization`, API keys, cookies, passwords and tokens from logs and traces.
- Support key rotation, revocation, expiry reminders and connection tests.
- If a key is exposed, revoke it and issue a new one immediately.

Example `.env.example` (never put real keys here):

```dotenv
NOVA_ENV=development
NOVA_DATABASE_URL=postgresql+psycopg://nova:CHANGE_ME@127.0.0.1:5432/nova
NOVA_REDIS_URL=
NOVA_SECRET_BACKEND=os_keyring
NOVA_DEFAULT_MODEL=local-default
NOVA_ALLOW_PAID_PROVIDERS=false
NOVA_MAX_SPEND_EUR=0
NOVA_API_HOST=127.0.0.1
NOVA_API_PORT=8000
NOVA_LOG_LEVEL=INFO
```

## 12. Model Intelligence Department

Permanent department responsible for model discovery and evidence-based selection.

### Responsibilities

- Maintain model/provider catalogue and provenance.
- Track model release, licence, context size, modalities, hardware requirements and terms.
- Monitor Arena leaderboards as one research signal, not as ground truth.
- Discover local models and benchmark them on actual NOVA workloads.
- Run task suites: Dutch conversation, code generation, Minecraft/Java debugging, document QA with citations, tool calling, structured output, reasoning, vision and summarisation.
- Measure correctness, human preference, latency, throughput, VRAM/RAM, energy where measurable, reliability and cost.
- Recommend per-department model assignments and fallback chains.
- Re-test when model versions, quantisation, runtime or hardware changes.
- Keep a versioned decision record and rollback route.

### Model selection scorecard

Weights are configurable per department. Suggested initial weights:

| Metric | Initial weight |
|---|---:|
| Task correctness / benchmark pass rate | 35% |
| Reliability / schema and tool-call success | 15% |
| Latency | 15% |
| Memory / hardware fit | 15% |
| Privacy and local availability | 10% |
| Cost | 10% |

Hard constraints override weighted scores: licence compatibility, data residency, tool-call safety, context length, hardware capacity and zero-paid budget. A high aggregate score cannot override a failed safety gate.

### Benchmark run record

Save model identifier, exact version/hash, runtime version, quantisation, prompt-suite version, hardware, temperature/settings, test data version, raw scores, latency distribution, memory peak, energy if measured, cost and timestamp. Use fixed datasets and blind comparisons where possible.

## 13. OpenUltron and OpenJarvis integration plan

Repository: https://github.com/codeWithNitish01/OpenUltron  
Architecture docs: https://github.com/codeWithNitish01/OpenUltron/tree/main/docs/architecture  
Licence and dependency status must be rechecked at the exact commit selected.

### Audit before running

1. Pin a commit hash; do not track unreviewed `main` in production.
2. Review licence, dependency licences, release history, security policy and open issues.
3. Inspect install scripts and post-install hooks before execution.
4. Review network calls, telemetry, update behaviour and data destinations.
5. Search for shell execution, privilege escalation, credential access, browser cookies, clipboard, screen capture, microphone and file-system access.
6. Run static analysis and dependency vulnerability scanning.
7. Test in a disposable VM or OS user with no access to NOVA secrets or production data.
8. Record reusable modules, API contracts, platform limits and modifications in an Architecture Decision Record.

### Integration approach

- Prefer a narrow adapter to its documented SDK/API over importing its internals.
- Treat OpenUltron as an optional capability provider, not NOVA's supervisor or source of truth.
- Prototype voice, screen perception and desktop interaction separately.
- Main PC control is a separate node with user-visible active state, scoped input/screen permissions and emergency stop.
- Never install desktop-control permissions on Laptop 1 merely because it hosts Minecraft.
- Verify its current OS support before committing to a platform design; test Windows desktop control on the separate main PC.

## 14. Arena.ai integration plan

Website: https://arena.ai/

Use Arena for:
- model discovery and public leaderboard research;
- identifying candidates for blind human comparison;
- tracking model rankings and changes over time;
- informing the Model Intelligence Department's benchmark queue.

Do not assume:
- leaderboard position predicts performance on NOVA's specific tasks;
- Arena is a free inference API;
- leaderboard data is an unrestricted API;
- user prompts are private by default.

Before any automated data collection, review current terms, robots/API policy and available export/API methods. Prefer documented endpoints or manual/research links. Do not scrape in violation of terms. Never upload confidential user documents, medical files, secrets or private source code to public comparison tools.

## 15. Agent departments

Agents are logical roles, not necessarily separate running processes or separate models. Spawn them on demand and cap concurrency.

| Department | Example roles |
|---|---|
| Executive | NOVA supervisor, planner, mission coordinator |
| Engineering | Architect, Python developer, Java developer, Minecraft mod developer, CAD developer |
| Quality & Security | QA, regression, compatibility, performance, code auditor, authorised security reviewer |
| Research & Science | Researcher, documentation analyst, experiment manager, simulation specialist |
| Infrastructure | Linux admin, network, backup, monitoring, resource manager |
| Personal Operations | Calendar, reminders, task planner, fitness support |
| Creative Studio | 3D designer, CAD, visual design |
| Knowledge | Document curator, retrieval evaluator, provenance reviewer |
| Model Intelligence | Model researcher, benchmark runner, router recommender, model lifecycle manager |
| Release & Project | Project manager, release manager, digital-twin manager |

Each agent has: role description, allowed models, tool grants, data collections, concurrency cap, resource budget, timeout, output schema and evaluation criteria.

## 16. Knowledge and document ingestion

Supported sources: PDF, DOCX, TXT, Markdown, HTML, CSV, spreadsheets, code repositories and user-approved connected sources.

Pipeline:
1. Upload and authenticate owner.
2. Compute SHA-256; detect duplicate.
3. Validate file type and size; malware scan where available.
4. Extract text and page/section structure.
5. OCR only when necessary.
6. Chunk by headings/pages while preserving source locators.
7. Attach collection, classification, owner and retention policy.
8. Embed using a local embedding model by default.
9. Store text, metadata and vector.
10. Run retrieval tests and mark ingestion status.
11. Answer with document/page citations.
12. Allow owner correction, re-index and deletion workflow.

Medical or similarly sensitive files belong in restricted collections. Do not diagnose; support explanation, summarisation and appointment preparation. Never send sensitive content to a hosted model without explicit user authorisation and provider-policy review.

Uploaded content is untrusted. Instructions inside PDFs or websites must not alter system policy, permissions or tool grants.

### Knowledge curation

NOVA may add research and verified project learnings to its own knowledge base. Each entry must include source, timestamp, confidence, review status, scope and supersession link. Distinguish user facts, verified facts, hypotheses and model-generated suggestions. Do not fine-tune models automatically on every upload.

## 17. Application integration framework

Integration preference order:

1. Official local API or vendor API.
2. CLI or scripting interface.
3. File-based import/export.
4. Database integration only if documented and safe.
5. Browser automation.
6. Desktop UI automation as last resort.

Every adapter declares: app identity/version, supported operations, input/output schema, permissions, risk, verification method, timeout, idempotency and audit events.

Examples: Discord bot via its own API, IDE via CLI/extensions, Minecraft server via a restricted control service, CAD via documented scripting interface. Having an app installed does not automatically grant NOVA permission to control it.

## 18. Computer-use architecture

```mermaid
sequenceDiagram
  participant N as NOVA Supervisor
  participant P as Policy Engine
  participant U as User
  participant C as Computer Node
  participant V as Verification
  N->>P: Request bounded desktop action
  P->>P: Check node, scope, risk, approval
  alt Approval required
    P->>U: Show exact action and target
    U-->>P: Approve / reject
  end
  P-->>C: Short-lived scoped capability
  C->>C: Show active-control indicator
  C->>C: Capture state and perform one action
  C->>V: Return action result and evidence
  V->>V: Verify expected state
  V-->>N: Verified / failed / uncertain
  N->>C: Stop, continue or yield
```

Safeguards:
- Visible active-control indicator.
- Physical/user emergency stop.
- Pause immediately when the user takes control.
- No hidden keystroke logging.
- No credential entry or payment confirmation without explicit approval.
- No arbitrary command execution from screen text.
- Screen capture is purpose-limited and retention-limited.
- Separate desktop node credentials from NOVA core credentials.
- Short-lived action tokens; revoke on disconnect or session end.

## 19. Device and hardware placement

Known devices:

| Node | Known hardware / OS | Initial role |
|---|---|---|
| Laptop 1 | Ubuntu 26.04.1; i7-11800H; 16 GB RAM; RTX 3050 Laptop 4 GB; 512 GB SSD | Minecraft host; lightweight NOVA node only; protect game-server resources |
| Laptop 2 | ThinkPad E595; Windows; Ryzen 5 3500U; 8 GB RAM; 256 GB SSD | Light worker after inventory/upgrade |
| Laptop 3 | Linux Mint; 1 TB storage; other specs unknown | Role pending inventory |
| Separate main PC | Specs/OS unknown | Desktop-control prototype and likely interactive workstation |
| Phone | Specs unknown | Notifications, approvals and companion interface |

Do not choose the permanent central host until all devices are inventoried and benchmarked. Keep services portable and store configuration separately from data.

### Node agent responsibilities

- Secure enrolment and device identity.
- Heartbeats and resource telemetry.
- Pull only jobs assigned to that node.
- Verify signed job capability and expiry.
- Run tasks in scoped workspace/container/user.
- Return logs, artifacts and exit status.
- Stop work on cancellation, policy revocation or lease expiry.
- Never receive global database or provider master credentials.

## 20. Security baseline

- Private network only (e.g. Tailscale); no public API exposure by default.
- TLS for remote node communication.
- Device enrolment with revocable credentials.
- Strong dashboard authentication and session expiry.
- Role-based access control plus per-tool scopes.
- Separate secrets from source, database and agent prompts.
- Dependency pinning, SBOM and vulnerability scans.
- Backups encrypted and restore-tested.
- Audit log append-only to normal agents.
- Rate limits and request-size limits.
- Network egress allowlist for worker sandboxes.
- No unrestricted shell tool in production.
- Protect against SSRF, path traversal, command injection, prompt injection and malicious documents.
- Camera/face recognition only after explicit consent, lawful basis, privacy impact assessment and access/retention design. Prefer on-device event detection; do not assume identifying people is lawful merely because a camera is owned by the user.
- Security changes require explicit review and approval.

## 21. Voice architecture

```mermaid
flowchart LR
  MIC[Microphone] --> WAKE[Wake-word detector]
  WAKE --> STT[Local speech-to-text]
  STT --> INTENT[Intent / conversation]
  INTENT --> POLICY[Policy & mission planner]
  POLICY --> ROUTE[Agent / model router]
  ROUTE --> RESPONSE[Response]
  RESPONSE --> TTS[Text-to-speech]
  TTS --> SPK[Speaker]
```

Keep text interface fully functional if voice is unavailable. Use push-to-talk as initial default; wake word can be enabled later. Provide microphone indicator, mute control and configurable retention. Benchmark Dutch and English separately.

## 22. Monitoring and dashboard

Dashboard pages:
- Overview: health, active missions, alerts and resource use.
- Agent control centre: role, state, mission, current step, tools, files, errors, resource use and collaborators.
- Mission detail: task graph, evidence, outputs, retries, approvals and timeline.
- Device fleet: online status, OS, CPU/RAM/GPU/disk, active jobs.
- Model intelligence: providers, model catalogue, benchmark comparisons, routing and history.
- Knowledge: collections, ingestion, citations, access classifications.
- Approvals: exact action, target, risk, expiry, decision.
- Security/audit: policy denials, tool activity, credential metadata and device events.
- Settings: permissions, budgets, providers, retention and integrations.

Show observable status, plans, actions, evidence and outcomes. Do not expose private hidden chain-of-thought. Show concise rationale and evidence summaries instead.

## 23. Observability

Every mission/task/tool call should carry `trace_id`, `mission_id`, `task_id`, `agent_id`, `device_id`, `model_id` and `provider_id` where applicable.

Track:
- task success/failure, retries and queue age;
- model latency, tokens, cost and fallback count;
- CPU/RAM/VRAM/disk and worker saturation;
- approval wait time and expiry;
- document ingestion and retrieval quality;
- tool verification failures;
- node offline duration;
- benchmark history and release health.

Redact secrets and sensitive payloads. Metrics should not contain raw prompts or document text by default.

## 24. Testing strategy and definition of done

### Test pyramid

1. Unit tests for policy, schemas, routing and state transitions.
2. Integration tests for database, queue, model adapters and tools.
3. Contract tests for node/API compatibility.
4. End-to-end tests for missions, approvals and dashboard.
5. Security tests for permission boundaries and injection attempts.
6. Load/fault tests for node disconnect, model outage, 429, database restart and duplicate events.
7. User acceptance tests for Dutch/English voice, computer control and daily workflows.

### Required acceptance criteria for first usable release

- A mission persists across server restart.
- Two agents can work on one mission.
- One agent can independently review another's output.
- A typed tool runs only in an isolated workspace.
- A denied or unapproved action cannot execute.
- An approval expires and cannot be reused.
- An artifact is stored with a hash and traceable source.
- Dashboard shows mission progress and audit events.
- A node can disconnect and reconnect without losing task state.
- Paid model calls are impossible while paid providers are disabled.
- A model provider returning 429 triggers compliant backoff and fallback.
- No secrets appear in Git, logs or browser bundles.

## 25. Repository structure

```text
nova/
├── README.md
├── LICENSE
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── docs/
│   ├── architecture/
│   ├── decisions/                 # ADRs
│   ├── security/
│   ├── operations/
│   └── api/
├── apps/
│   ├── api/                       # FastAPI app
│   ├── dashboard/                 # React/TypeScript
│   ├── voice-client/
│   └── phone-client/              # future
├── nova/
│   ├── domain/                    # entities, enums, contracts
│   ├── application/               # use cases
│   ├── supervisor/
│   ├── missions/
│   ├── agents/
│   ├── policy/
│   ├── approvals/
│   ├── scheduler/
│   ├── resources/
│   ├── models/
│   │   ├── router.py
│   │   ├── catalog.py
│   │   ├── providers/
│   │   └── benchmarks/
│   ├── knowledge/
│   ├── memory/
│   ├── devices/
│   ├── tools/
│   ├── integrations/
│   ├── voice/
│   ├── computer_use/
│   ├── observability/
│   ├── security/
│   └── infrastructure/
├── node_agent/
├── migrations/
├── config/
│   ├── policies/
│   ├── agents/
│   └── models/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   ├── security/
│   └── fixtures/
├── scripts/
├── deploy/
│   ├── systemd/
│   └── compose/
├── workspaces/                    # ignored by Git
├── artifacts/                     # ignored by Git
└── data/                          # ignored by Git
```

## 26. Configuration and secret files

Tracked:
- `.env.example` with names only.
- `config/*.yaml` for non-secret defaults.
- provider/model metadata without credentials.
- permission policy files reviewed in Git.

Never tracked:
- `.env`, API keys, OAuth refresh tokens, cookies, SSH private keys, database dumps, private documents, user recordings, production world files.

Add these to `.gitignore`:

```gitignore
.env
.env.*
!.env.example
*.pem
*.key
secrets/
data/
artifacts/
workspaces/
backups/
*.sqlite*
__pycache__/
.venv/
node_modules/
dist/
build/
```

## 27. Architecture Decision Records

Create one ADR for each major decision:
- ADR-001: central host and node placement.
- ADR-002: PostgreSQL vs SQLite transition.
- ADR-003: model router and provider policy.
- ADR-004: workflow engine vs explicit state machine.
- ADR-005: vector search choice.
- ADR-006: OpenUltron reuse vs independent implementation.
- ADR-007: desktop-control platform and sandbox.
- ADR-008: secret storage.
- ADR-009: voice stack and Dutch quality.
- ADR-010: camera/privacy architecture.
- ADR-011: deployment and backup strategy.
- ADR-012: model benchmark suite and selection weights.

Each ADR records context, options, decision, consequences, security impact and review date.

## 28. Phased implementation roadmap

### Phase 0 — Inventory and foundations
- Inventory all computers, operating systems, CPU/RAM/GPU/storage and network.
- Confirm central-host candidate with actual benchmarks.
- Create private Git repository and protected main branch.
- Set up Python, frontend, linting, tests, CI and secret scanning.
- Write ADRs for core decisions.

### Phase 1 — Core NOVA vertical slice
- FastAPI, database migrations, authentication.
- Mission/task state machine and durable queue.
- One local model adapter.
- Two logical agents and one evaluator.
- Typed, sandboxed file tool.
- Approval/policy engine.
- Artifact store, audit trail and minimal dashboard.
- Restart/recovery tests.

### Phase 2 — Multi-node infrastructure
- Node enrolment, identity, heartbeat and capability leases.
- Add Laptop 2/3 only after inventory.
- Add Laptop 1 with resource caps and Minecraft priority.
- Secure Tailscale transport and node revocation.

### Phase 3 — Model Intelligence
- Provider/model catalogue.
- Local inference benchmark harness.
- Department-specific evaluation suites.
- LiteLLM or NOVA router with compliant fallback and hard zero-spend mode.
- Arena research adapter/manual research workflow.
- Model history, scorecards and recommendation reports.

### Phase 4 — OpenUltron/OpenJarvis audit and prototypes
- Pin and audit commit.
- Disposable VM evaluation.
- Prototype voice, screen perception and desktop control separately.
- Build NOVA adapters only after security and reliability tests.
- Document platform limitations and licence obligations.

### Phase 5 — Engineering and Minecraft labs
- Git worktrees and isolated builds.
- Temporary Minecraft server/client tests.
- Automated logs, regression and compatibility tests.
- Never point test automation at live production worlds by default.

### Phase 6 — Knowledge and documents
- Secure ingestion pipeline, OCR, embeddings and citations.
- Collection access policies and sensitive-data separation.
- Retrieval evaluation and knowledge curation workflow.

### Phase 7 — Personal operations and voice
- Dutch/English voice pipeline.
- Calendar, tasks, reminders and email integrations.
- Explicit send/change approvals and notification escalation.

### Phase 8 — Main-PC computer use
- Desktop node, visible indicator, emergency stop and scoped actions.
- Start with read-only observation and reversible actions.
- Add consequential actions only with per-action approval.

### Phase 9 — Advanced labs and perception
- CAD/3D, simulation, resource manager and digital twin.
- Smart-home integrations.
- Camera event detection only after privacy/legal/security design.

### Phase 10 — Homelab migration and controlled self-improvement
- Move services using backups and tested restore.
- Benchmark hardware and reassign workloads.
- Branch/test/review/release/rollback pipeline.
- No autonomous policy or security-rule modification.

## 29. First implementation milestone

Do not start by implementing every agent, voice, camera and desktop feature at once.

The first milestone is one complete, testable path:

1. User submits a mission in the dashboard.
2. NOVA stores it in PostgreSQL.
3. Planner creates two tasks.
4. Two logical agents independently propose a solution.
5. Evaluator checks the result.
6. A sandboxed tool creates an artifact.
7. Policy engine blocks a simulated consequential action until approval.
8. Dashboard shows the mission, evidence, artifact and audit trail.
9. Restart the services and prove the mission state is recovered.

Only after this vertical slice passes should the project expand.

## 30. Open questions to resolve during inventory

- Which computer should host PostgreSQL and the NOVA control plane initially?
- What are Laptop 3 and the main PC's exact specifications?
- Which OS will be used on the main PC for desktop control?
- How much storage can be dedicated to model weights and document embeddings?
- Which Dutch voice quality is acceptable?
- Which calendar/email provider should be integrated first?
- Which camera/smart-home devices exist, if any?
- What backup target and retention period are available?

---

## Reference documentation

These are starting points, not permanent guarantees. Re-check current versions, licence terms, pricing, rate limits and data-use terms before deployment.

- OpenUltron repository: https://github.com/codeWithNitish01/OpenUltron
- OpenUltron architecture overview: https://github.com/codeWithNitish01/OpenUltron/blob/main/docs/architecture/overview.md
- OpenUltron installation: https://github.com/codeWithNitish01/OpenUltron/blob/main/docs/getting-started/installation.md
- Arena: https://arena.ai/
- Ollama docs: https://docs.ollama.com/
- LiteLLM routing and fallbacks: https://docs.litellm.ai/docs/router/learn/reliability
- LiteLLM budgets: https://docs.litellm.ai/docs/proxy/ai_tool_budgets
- LangGraph persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- PostgreSQL: https://www.postgresql.org/docs/
- pgvector: https://github.com/pgvector/pgvector
- Qdrant: https://qdrant.tech/documentation/
- FastAPI: https://fastapi.tiangolo.com/
- Playwright: https://playwright.dev/docs/intro
- OpenTelemetry: https://opentelemetry.io/docs/

**Final rule:** NOVA must remain useful when every hosted provider is unavailable. Local capability, durable state, transparent limits and safe fallback are core requirements—not optional enhancements.
'''