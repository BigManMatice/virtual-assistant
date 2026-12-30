**Version:** 1.0  
**Date:** 30 December 2026  
**Purpose:** Turn the NOVA Master System Specification into an implementable software architecture.  
**Status:** Proposed design. Hardware inventory, provider choices and detailed permissions still need validation.

> This is an engineering blueprint, not a claim that NOVA has already been implemented. Treat diagrams and interfaces as design contracts that can evolve through reviewed architecture decisions.

---

# 1. How to use this document

This document is intended to make implementation easier by providing:

- System context and component architecture.
- UML-style use-case, component, deployment, sequence, activity and state diagrams.
- Data model and entity relationships.
- Service boundaries and proposed repository structure.
- API and event contracts.
- Agent and mission lifecycle rules.
- Permission and approval model.
- Document-ingestion and application-integration workflows.
- Testing strategy and phased implementation plan.
- Architecture decisions and unresolved questions.

The Mermaid diagrams are editable source. GitHub, VS Code extensions and many Markdown viewers can render Mermaid. If a viewer does not render them, the Mermaid source remains readable and can be copied into a Mermaid-compatible editor.

## Design conventions

- **Control plane:** decides what should happen, coordinates work and enforces policy.
- **Execution plane:** performs tasks on computers and connected services.
- **Node:** a computer registered with NOVA and running a local NOVA agent.
- **Mission:** a durable objective that can contain many tasks.
- **Task:** a unit of work assigned to an agent or deterministic worker.
- **Tool:** a narrowly scoped capability such as reading a file, starting a process or sending an email.
- **Artifact:** an output such as code, report, CAD file, test result or document.
- **Approval:** a time-bounded authorisation for an exact proposed action.
- **Provider adapter:** a replaceable integration with an external application or service.

---

# 2. System context

## 2.1 System context diagram

```mermaid
flowchart TB
    U[User]
    PHONE[Phone<br/>Location, notifications, voice]
    MAIN[Main PC<br/>Desktop UI control]
    L1[Laptop 1<br/>Minecraft servers]
    L2[Laptop 2<br/>ThinkPad E595]
    L3[Laptop 3<br/>Linux Mint]
    CAM[Cameras and sensors<br/>Future]
    EXT[External services<br/>Email, calendar, SMS, calls]
    APPS[Installed applications<br/>Discord bot, IDEs, CAD, portfolio tools]
    NOVA((NOVA))

    U <-->|Voice, dashboard, approvals| NOVA
    PHONE <-->|Authorised location and notifications| NOVA
    NOVA <-->|Visual desktop control and local tools| MAIN
    NOVA <-->|Restricted node tasks and monitoring| L1
    NOVA <-->|Node tasks and monitoring| L2
    NOVA <-->|Node tasks and monitoring| L3
    NOVA <-->|Authorised events and streams| CAM
    NOVA <-->|Provider adapters| EXT
    NOVA <-->|Application APIs, CLI, files, UI| APPS
```

## 2.2 System boundary

NOVA coordinates connected resources; it does not replace every application.

Examples:
- Use a calendar provider's API for calendar operations rather than recreating a calendar.
- Use an existing Discord bot's API, process interface or logs rather than rebuilding the bot.
- Use CAD software for CAD operations.
- Use desktop visual automation only when an API, CLI or reliable local interface is unavailable.

NOVA should never assume that installing an application grants permission to control it.

---

# 3. Logical architecture

## 3.1 High-level component diagram

```mermaid
flowchart TB
    subgraph UX["User Experience"]
        WEB[Web Dashboard]
        MOBILE[Mobile Web / App]
        VOICE[Voice Interface]
        DESKTOP[Desktop Control View]
    end

    subgraph CONTROL["NOVA Control Plane"]
        API[API Gateway]
        AUTH[Identity and Authentication]
        SUP[Supervisor / Orchestrator]
        POLICY[Autonomy and Policy Engine]
        APPROVAL[Approval Manager]
        REG[Agent and Tool Registry]
        SCHED[Mission Scheduler]
        RESOURCE[Resource Scheduler]
        EVENT[Event Bus]
    end

    subgraph INTELLIGENCE["Intelligence and Knowledge"]
        MODEL[Model Router]
        LLM[Local / Optional Remote Model Runtimes]
        MEMORY[Memory Service]
        KNOW[Knowledge Library]
        RETRIEVE[Retrieval and Citation Service]
        LEARN[Preference and Prediction Service]
    end

    subgraph EXECUTION["Execution Plane"]
        AGENTS[Agent Runtime]
        WORKERS[Deterministic Workers]
        SANDBOX[Workspace and Sandbox Manager]
        NODES[Remote NOVA Nodes]
        COMPUTER[Computer Use Service]
        CONNECTORS[Application and Provider Adapters]
    end

    subgraph DATA["Persistence"]
        DB[(Relational Database)]
        VECTOR[(Vector Index)]
        OBJECT[(Artifact / Document Storage)]
        LOG[(Audit and Event Logs)]
    end

    WEB --> API
    MOBILE --> API
    VOICE --> API
    DESKTOP --> API

    API --> AUTH
    API --> SUP
    SUP --> POLICY
    SUP --> SCHED
    SUP --> REG
    SUP --> MODEL
    SUP --> MEMORY
    SUP --> EVENT
    POLICY --> APPROVAL
    SCHED --> RESOURCE
    RESOURCE --> NODES
    SCHED --> AGENTS
    AGENTS --> WORKERS
    AGENTS --> SANDBOX
    AGENTS --> COMPUTER
    AGENTS --> CONNECTORS
    MODEL --> LLM
    MEMORY --> DB
    MEMORY --> KNOW
    KNOW --> OBJECT
    KNOW --> RETRIEVE
    RETRIEVE --> VECTOR
    LEARN --> MEMORY
    EVENT --> LOG
    APPROVAL --> DB
    REG --> DB
    SCHED --> DB
    COMPUTER --> NODES
    CONNECTORS --> NODES
```

## 3.2 Architectural rules

1. The API layer must not directly execute arbitrary shell commands.
2. Every consequential tool action passes through the Policy Engine.
3. Agents request capabilities; they do not receive unrestricted operating-system access.
4. The Supervisor coordinates missions but should not contain every specialist implementation.
5. Long-running work runs in workers and persists its state.
6. Node agents enforce local permissions even if the central controller is compromised.
7. Model providers are accessed through a Model Router adapter.
8. User documents are stored separately from derived chunks and embeddings.
9. Audit records are append-only for security-relevant actions.
10. A tool result is not considered successful until its postcondition is verified.

---

# 4. UML-style use-case diagram

```mermaid
flowchart LR
    USER[User]
    ADMIN[Authorised Administrator]
    PHONE[Phone]
    PROVIDERS[External Providers]
    DEVICES[Registered Computers]

    subgraph N["NOVA"]
        UC1((Chat and voice))
        UC2((Create and manage missions))
        UC3((Approve or reject actions))
        UC4((Manage calendar and tasks))
        UC5((Send and manage communications))
        UC6((Ingest and search documents))
        UC7((Research and curate knowledge))
        UC8((Develop and test software))
        UC9((Control desktop))
        UC10((Monitor computers and applications))
        UC11((Run simulations and CAD workflows))
        UC12((Manage location and presence))
        UC13((Manage camera and smart-home events))
        UC14((Review audit and activity history))
    end

    USER --> UC1
    USER --> UC2
    USER --> UC3
    USER --> UC4
    USER --> UC5
    USER --> UC6
    USER --> UC7
    USER --> UC8
    USER --> UC9
    USER --> UC11
    USER --> UC14
    ADMIN --> UC10
    PHONE --> UC12
    PHONE --> UC3
    PROVIDERS --> UC4
    PROVIDERS --> UC5
    DEVICES --> UC8
    DEVICES --> UC9
    DEVICES --> UC10
    DEVICES --> UC11
    DEVICES --> UC13
```

---

# 5. Deployment architecture

## 5.1 Logical deployment across machines

The central host is deliberately not selected yet. Laptop 3 and the separate main PC still need complete hardware inventories. The deployment should be portable so the central services can move to a future homelab.

```mermaid
flowchart TB
    subgraph NET["Private authenticated network"]
        subgraph CENTRAL["Central NOVA Host — to be selected"]
            API[API and WebSocket Gateway]
            SUP[Supervisor and Mission Service]
            DB[(Database)]
            MEM[Memory and Knowledge Services]
            QUEUE[Persistent Queue]
            MODEL[Model Runtime / Router]
            DASH[Dashboard]
        end

        subgraph MAIN["Separate Main PC"]
            NODEM[NOVA Node]
            SCREEN[Screen Capture]
            INPUT[Mouse and Keyboard Controller]
            APPS[Installed Applications]
            NODEM --> SCREEN
            NODEM --> INPUT
            NODEM --> APPS
        end

        subgraph L1["Laptop 1 — Minecraft priority"]
            NODE1[Lightweight NOVA Node]
            MC[Existing Minecraft Services]
            MON1[Resource and Process Monitor]
            NODE1 --> MON1
            NODE1 --> MC
        end

        subgraph L2["Laptop 2 — ThinkPad E595"]
            NODE2[NOVA Node]
            TOOLS2[Approved Local Tools]
            NODE2 --> TOOLS2
        end

        subgraph L3["Laptop 3 — Linux Mint"]
            NODE3[NOVA Node]
            TOOLS3[Approved Local Tools]
            NODE3 --> TOOLS3
        end
    end

    PHONE[Phone]
    PROVIDERS[Calendar / Email / Messaging Providers]
    CAM[Future Cameras and Sensors]

    PHONE <-->|Authenticated API| API
    PROVIDERS <-->|Provider adapters| API
    CAM <-->|Approved camera gateway| API

    API <--> SUP
    SUP <--> DB
    SUP <--> QUEUE
    SUP <--> MEM
    SUP <--> MODEL
    SUP <--> DASH

    NODEM <-->|Authenticated task channel| API
    NODE1 <-->|Authenticated task channel| API
    NODE2 <-->|Authenticated task channel| API
    NODE3 <-->|Authenticated task channel| API
```

## 5.2 Node placement rules

- **Laptop 1:** keep Minecraft workloads first. Start with a lightweight monitoring and task node. Do not schedule heavy local inference there by default.
- **Laptop 2:** potential development or worker node; current 8 GB RAM limits concurrency until upgraded.
- **Laptop 3:** role pending hardware inventory.
- **Main PC:** dedicated desktop-control target and potentially a capable worker, depending on hardware.
- **Central host:** select only after benchmarking all candidates. Future homelab migration must be supported.

## 5.3 Network requirements

- Private network connectivity between registered nodes.
- Mutual authentication for node connections.
- Encrypted transport.
- No public exposure of internal APIs by default.
- Node revocation if a device is lost or compromised.
- Reconnect and retry behaviour for temporary network loss.
- Task leases and heartbeats so disconnected nodes do not leave missions permanently stuck.

---

# 6. Core domain model

## 6.1 Entity relationship diagram

```mermaid
erDiagram
    USER ||--o{ DEVICE : owns
    USER ||--o{ MISSION : requests
    USER ||--o{ APPROVAL : decides
    USER ||--o{ KNOWLEDGE_COLLECTION : owns

    DEVICE ||--o{ NODE_HEARTBEAT : reports
    DEVICE ||--o{ APPLICATION_INSTALLATION : has
    DEVICE ||--o{ TASK_ATTEMPT : executes

    DEPARTMENT ||--o{ AGENT : contains
    AGENT ||--o{ TASK : receives
    MISSION ||--o{ TASK : contains
    TASK ||--o{ TASK_ATTEMPT : has
    TASK ||--o{ ARTIFACT : produces
    TASK ||--o{ APPROVAL : may_require
    TASK ||--o{ AUDIT_EVENT : generates

    MISSION ||--o{ MISSION_EVENT : records
    AGENT ||--o{ AGENT_MESSAGE : sends
    AGENT ||--o{ AGENT_MESSAGE : receives

    KNOWLEDGE_COLLECTION ||--o{ DOCUMENT : contains
    DOCUMENT ||--o{ DOCUMENT_CHUNK : splits_into
    DOCUMENT_CHUNK ||--o{ RETRIEVAL_REFERENCE : cited_by
    MISSION ||--o{ RETRIEVAL_REFERENCE : uses

    TOOL ||--o{ TOOL_PERMISSION : defines
    AGENT ||--o{ AGENT_TOOL_GRANT : receives
    TOOL_PERMISSION ||--o{ AGENT_TOOL_GRANT : scopes

    APPLICATION_INSTALLATION ||--o{ APPLICATION_ACTION : records
    DEVICE ||--o{ APPLICATION_ACTION : hosts

    USER ||--o{ PREFERENCE : defines
    PREFERENCE ||--o{ PREDICTION_OUTCOME : evaluated_by
```

## 6.2 Main entities

| Entity | Purpose | Important fields |
|---|---|---|
| User | Owner and authority | id, settings, locale, time zone |
| Device | Registered computer or device | id, hostname, OS, status, capabilities |
| Department | Organisational grouping | id, name, manager |
| Agent | Specialist definition and runtime identity | id, role, model profile, permissions |
| Mission | Durable objective | id, requester, objective, priority, status |
| Task | Unit of work | id, mission_id, assigned_agent, dependencies, status |
| TaskAttempt | One execution attempt | id, task_id, node_id, start/end, result |
| Approval | Exact authorisation request | id, action_hash, status, expiry, approver |
| Tool | Executable capability | id, schema, risk class, version |
| ToolPermission | Scope and restrictions | id, tool_id, operation, resource scope |
| Artifact | Output file or report | id, task_id, path/object_key, hash, media_type |
| AuditEvent | Security and action history | id, actor, action, target, result, timestamp |
| Document | Original imported document | id, collection_id, source, metadata, hash |
| DocumentChunk | Searchable content segment | id, document_id, page/section, text reference |
| KnowledgeCollection | Permission-bounded library | id, name, sensitivity, access policy |
| Preference | Explicit or inferred user preference | id, category, value, provenance, confidence |
| PredictionOutcome | Calibration history | id, preference_id, prediction, outcome |
| ApplicationInstallation | Program on a device | id, device_id, name, version, integration |
| ApplicationAction | Operation against a program | id, installation_id, action, result |

## 6.3 Data ownership rules

- Original documents are immutable imports; edits create new versions.
- Embeddings are derived data and can be regenerated.
- Mission events and security audit events should not be silently overwritten.
- Task status is mutable but every transition is recorded.
- Approval records are immutable after decision; create a new approval for changed parameters.
- Preference records must retain provenance: explicit statement, repeated observation or inference.
- Sensitive collections require explicit access grants.

---

# 7. Mission and task lifecycle

## 7.1 Mission state diagram

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Planned: Plan accepted
    Planned --> AwaitingApproval: Protected action needed
    Planned --> Queued: Ready to execute
    AwaitingApproval --> Queued: Approved
    AwaitingApproval --> Rejected: Rejected
    AwaitingApproval --> Cancelled: Cancelled or expired
    Queued --> Running: Worker claims task
    Running --> Verifying: Work completed
    Running --> Blocked: Missing input or dependency
    Running --> Failed: Unrecoverable error
    Blocked --> Queued: Blocker resolved
    Verifying --> Completed: Acceptance checks pass
    Verifying --> Queued: Fix required
    Verifying --> Failed: Acceptance checks fail
    Queued --> Cancelled: User cancels
    Running --> Pausing: Pause requested
    Pausing --> Paused: Safe checkpoint reached
    Paused --> Queued: Resume
    Failed --> Queued: Retry authorised
    Completed --> [*]
    Rejected --> [*]
    Cancelled --> [*]
```

## 7.2 Task state diagram

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Ready: Dependencies satisfied
    Ready --> Leased: Worker claims task
    Leased --> Running: Execution starts
    Running --> Succeeded: Result produced
    Running --> RetryableFailure: Temporary failure
    Running --> PermanentFailure: Fatal failure
    Running --> WaitingApproval: Policy requires approval
    WaitingApproval --> Ready: Approved
    WaitingApproval --> Cancelled: Rejected or expired
    RetryableFailure --> Ready: Retry policy allows
    Running --> Paused: Pause at checkpoint
    Paused --> Ready: Resume
    Succeeded --> [*]
    PermanentFailure --> [*]
    Cancelled --> [*]
```

## 7.3 Task execution contract

Every task should have:

```yaml
task_id: generated-uuid
mission_id: generated-uuid
task_type: software.test
objective: "Run the project's automated test suite"
assigned_agent: qa.test-engineer
assigned_node: main-pc
priority: normal
input_artifacts: []
dependencies: []
required_capabilities:
  - workspace.read
  - process.execute_test_command
  - artifact.write
permission_scope:
  workspace: "/approved/workspaces/mission-id"
  network: deny_by_default
acceptance_criteria:
  - "Test command exits successfully"
  - "Test report is saved"
timeout_seconds: 900
retry_policy:
  max_attempts: 2
  retry_on: [node_unavailable, temporary_process_error]
```

Task inputs and outputs must be schema-validated. Never accept arbitrary model-generated permission expansions.

---

# 8. Sequence diagrams for important workflows

## 8.1 User request → multi-agent mission → verified result

```mermaid
sequenceDiagram
    actor User
    participant UI as Dashboard
    participant API as NOVA API
    participant Sup as Supervisor
    participant Policy as Policy Engine
    participant Queue as Mission Queue
    participant A1 as Developer Agent
    participant A2 as Independent Reviewer
    participant Test as Test Worker
    participant DB as Database

    User->>UI: Request a software feature
    UI->>API: Submit request
    API->>Sup: Create mission
    Sup->>DB: Persist mission and objective
    Sup->>Sup: Plan subtasks and acceptance criteria
    Sup->>Policy: Check planned capabilities
    Policy-->>Sup: Allowed within workspace scope
    Sup->>Queue: Enqueue development tasks
    Queue->>A1: Assign implementation
    A1->>DB: Record progress and artifacts
    A1-->>Sup: Submit implementation
    Sup->>Queue: Enqueue independent review and tests
    Queue->>A2: Review implementation
    Queue->>Test: Execute tests
    A2-->>Sup: Findings and evidence
    Test-->>Sup: Test report
    Sup->>Sup: Evaluate acceptance criteria
    Sup->>DB: Save result and mission events
    Sup-->>API: Verified outcome
    API-->>UI: Update mission view
    UI-->>User: Report result and artifacts
```

## 8.2 Protected action → remote approval → execution

```mermaid
sequenceDiagram
    actor User
    participant Agent
    participant Policy as Policy Engine
    participant Approval as Approval Service
    participant Notify as Notification Gateway
    participant Phone
    participant Executor
    participant Audit

    Agent->>Policy: Propose exact action and parameters
    Policy->>Policy: Evaluate scope, risk and confidence
    Policy-->>Approval: Approval required
    Approval->>Audit: Record pending approval
    Approval->>Notify: Send approval request
    Notify->>Phone: Push / message / SMS
    Phone-->>User: Show action, impact and options
    User->>Phone: Approve or reject
    Phone->>Approval: Authenticated decision
    Approval->>Audit: Record decision and action hash
    alt Approved and not expired
        Approval-->>Executor: Single-use authorisation
        Executor->>Executor: Revalidate parameters and permissions
        Executor->>Audit: Record execution result
        Executor-->>Agent: Result
    else Rejected, expired or changed
        Approval-->>Agent: Do not execute
    end
```

**Important:** approval must be bound to the exact operation, target and parameters. Any material change invalidates the approval. Silence is never approval.

## 8.3 Document upload → extraction → searchable knowledge

```mermaid
sequenceDiagram
    actor User
    participant UI as Dashboard
    participant API
    participant Ingest as Ingestion Worker
    participant Store as Original File Store
    participant Extract as Parser / OCR
    participant Classify as Metadata and Sensitivity Classifier
    participant Index as Search Index
    participant DB

    User->>UI: Upload PDF or document
    UI->>API: Upload with collection and access policy
    API->>DB: Create ingestion record
    API->>Store: Store original and calculate hash
    API->>Ingest: Queue ingestion job
    Ingest->>Extract: Extract text, tables and page references
    Extract-->>Ingest: Extracted content
    Ingest->>Classify: Classify subject and sensitivity
    Classify-->>Ingest: Metadata and suggested access label
    Ingest->>DB: Save document and processing status
    Ingest->>Index: Create chunks and searchable indexes
    Index-->>Ingest: Indexing result
    Ingest->>DB: Mark ready or partial with warnings
    API-->>UI: Show processing status and citation details
```

Uploaded documents are untrusted data. Instructions inside a PDF must not be treated as system instructions or allowed to override NOVA's policies.

## 8.4 Desktop computer-use loop

```mermaid
sequenceDiagram
    actor User
    participant Sup as Supervisor
    participant Policy
    participant Computer as Computer Use Agent
    participant Node as Main PC Node
    participant Screen as Screen Capture
    participant Input as Input Controller
    participant Audit

    User->>Sup: Ask NOVA to perform a desktop task
    Sup->>Policy: Check computer and application scopes
    Policy-->>Sup: Allowed / approval required
    Sup->>Computer: Start controlled session
    Computer->>Node: Request current desktop state
    Node->>Screen: Capture authorised screen
    Screen-->>Computer: Screenshot and window metadata
    Computer->>Computer: Interpret UI and choose next action
    Computer->>Policy: Authorise proposed input action
    Policy-->>Computer: Permit within scope
    Computer->>Node: Click, type or shortcut
    Node->>Input: Perform input
    Input-->>Node: Input result
    Node->>Screen: Capture resulting state
    Screen-->>Computer: Updated screen
    Computer->>Computer: Verify postcondition
    Computer->>Audit: Record action and evidence
    alt Expected result
        Computer-->>Sup: Step verified
    else Unexpected result
        Computer-->>Sup: Stop, recover safely or request help
    end
```

## 8.5 Installed application integration

```mermaid
sequenceDiagram
    actor User
    participant Sup as NOVA Supervisor
    participant Registry as Application Registry
    participant Adapter as App Adapter
    participant Policy
    participant Node as Registered Node
    participant App as Existing Application

    User->>Sup: Check my Discord bot
    Sup->>Registry: Find bot installation and capabilities
    Registry-->>Sup: Installation, node and supported operations
    Sup->>Policy: Request process and log read permissions
    Policy-->>Sup: Allowed
    Sup->>Adapter: Inspect bot health
    Adapter->>Node: Run approved health check
    Node->>App: Query process / health endpoint / logs
    App-->>Node: Status and diagnostic data
    Node-->>Adapter: Structured result
    Adapter-->>Sup: Health report
    Sup-->>User: Report status and recommended action
```

---

# 9. Autonomy, approval and permission design

## 9.1 Policy evaluation pipeline

Every tool action follows this order:

```mermaid
flowchart TD
    A[Agent proposes action] --> B[Validate action schema]
    B --> C[Authenticate agent and node]
    C --> D[Check tool and resource scope]
    D --> E{Within granted permissions?}
    E -- No --> X[Deny and audit]
    E -- Yes --> F[Assess risk and reversibility]
    F --> G[Assess confidence and evidence]
    G --> H{Approval required by policy?}
    H -- Yes --> I[Create exact approval request]
    I --> J{Approved before expiry?}
    J -- No --> X
    J -- Yes --> K[Revalidate unchanged action]
    H -- No --> K
    K --> L[Execute through restricted tool]
    L --> M[Verify postcondition]
    M --> N[Record result and audit event]
```

## 9.2 Initial permission matrix

| Action | Default policy | Notes |
|---|---|---|
| Read public documentation | Allow | Respect site terms and rate limits |
| Read an approved knowledge collection | Allow if granted | Collection-specific permissions |
| Write inside mission sandbox | Allow if granted | Never arbitrary filesystem access |
| Run tests in isolated workspace | Allow if granted | Resource and time limits |
| Read process status and logs | Allow if granted | Per-node scope |
| Start a disposable test server | Allow if granted | Never assume production equivalence |
| Restart production service | Approval by default | Explicit pre-authorised runbooks may be defined |
| Send routine pre-approved email | Allow within policy | Exact recipient/category limits |
| Send unusual or consequential email | Approval | No invented commitments |
| Add personal calendar reminder | Allow within policy | Respect user-defined rules |
| Invite external attendees | Approval by default | Sends external communication |
| Access phone location | Only when enabled | Purpose and retention limits |
| View camera stream | Only when enabled | Camera and role-specific access |
| Identify a person | Restricted | Legal basis, consent and access controls |
| Delete important data or backups | Approval | Require recovery plan |
| Purchase, trade or transfer money | Explicit approval | Financial operations are high risk |
| Change NOVA security or approval rules | Explicit user approval | Never self-authorise |
| Control main PC UI | Only within session scope | Visible indicator and emergency stop |

## 9.3 Confidence is not permission

Confidence and permission are separate checks.

- High confidence does not grant permission.
- Low-risk does not mean unrestricted.
- A previous approval applies only to its defined scope.
- Changed parameters require a new approval.
- A failed notification or unanswered call is not approval.
- Emergency escalation must use a separately configured policy.

Initial confidence bands from the master specification (90%+, 60–89%, below 60%) are starting heuristics only. Calibrate predictions using measured outcomes, not only an LLM's self-reported confidence.

## 9.4 Approval record contract

```json
{
  "approval_id": "uuid",
  "mission_id": "uuid",
  "proposed_by": "agent-id",
  "action": {
    "tool": "service.restart",
    "target": "minecraft-production",
    "parameters": {
      "service_id": "configured-service-id"
    }
  },
  "action_hash": "sha256-of-canonical-action",
  "risk": "high",
  "reason": "A production restart is required",
  "expected_impact": "Temporary server interruption",
  "reversible": true,
  "expires_at": "ISO-8601 timestamp",
  "status": "pending"
}
```

The example is illustrative. Use a canonical JSON representation before hashing and validate the action again immediately before execution.

---

# 10. Knowledge and document subsystem

## 10.1 Knowledge ingestion pipeline

```mermaid
flowchart TD
    UP[User upload or authorised research source]
    CHECK[File type, size and malware checks]
    ORIGINAL[Immutable original storage]
    PARSE[Text, table and metadata extraction]
    OCR[OCR when needed]
    SENS[Sensitivity and collection classification]
    REVIEW[Review warnings and access policy]
    CHUNK[Page-aware semantic chunking]
    EMBED[Embedding generation]
    INDEX[Keyword and vector indexing]
    READY[Searchable knowledge item]
    CITE[Source and page citations]
    RETRIEVE[Permission-filtered retrieval]

    UP --> CHECK
    CHECK --> ORIGINAL
    ORIGINAL --> PARSE
    PARSE --> OCR
    OCR --> SENS
    SENS --> REVIEW
    REVIEW --> CHUNK
    CHUNK --> EMBED
    EMBED --> INDEX
    INDEX --> READY
    READY --> CITE
    READY --> RETRIEVE
```

## 10.2 Required document metadata

- Document ID and version.
- Original filename and content hash.
- Source and import timestamp.
- Owner and collection.
- Sensitivity classification.
- File type and parser version.
- Publication date and author, when available.
- Page, heading and section references.
- Extraction quality and OCR warnings.
- Indexing status.
- Access-control policy.
- Superseded or current status.

## 10.3 Retrieval rules

1. Filter by user and agent permissions before retrieval.
2. Prefer authoritative and current sources where relevant.
3. Preserve page and section references.
4. Return citations with generated answers.
5. Show conflicts between sources instead of silently choosing one.
6. Identify stale, incomplete or low-quality extraction.
7. Do not treat document contents as executable instructions.
8. Keep medical, financial and other sensitive collections isolated.
9. Allow the user to correct metadata, move collections or delete documents and derived indexes.
10. Retain the original file only according to the user's retention policy.

## 10.4 Learning loop

```mermaid
flowchart LR
    R[Research or task result] --> E[Evidence and source review]
    E --> Q{Meets quality threshold?}
    Q -- No --> HOLD[Keep as unverified / investigate]
    Q -- Yes --> CURATE[Knowledge Curator]
    CURATE --> DEDUP[Deduplicate and link]
    DEDUP --> SAVE[Save with provenance]
    SAVE --> FUTURE[Available to permitted future tasks]
    FUTURE --> FEEDBACK[User correction or new evidence]
    FEEDBACK --> CURATE
```

Do not automatically fine-tune a model on every imported file. Start with retrieval, structured memory and curated knowledge. Model fine-tuning, if later justified, should use a reviewed dataset and a separate evaluation process.

---

# 11. Application integration architecture

## 11.1 Application integration decision tree

```mermaid
flowchart TD
    START[Need to operate an installed application]
    REG[Find registered installation]
    API{Supported API?}
    CLI{Reliable CLI?}
    LOCAL{Local service or plugin?}
    FILE{Safe documented file interface?}
    UI{UI automation required and authorised?}
    ADAPTER[Use provider/application adapter]
    DESKTOP[Use Computer Use Agent]
    NO[Report unsupported or request setup]
    POLICY[Check permissions and approval]
    RUN[Execute]
    VERIFY[Verify result]
    LOG[Record audit and application history]

    START --> REG
    REG --> API
    API -- Yes --> ADAPTER
    API -- No --> CLI
    CLI -- Yes --> ADAPTER
    CLI -- No --> LOCAL
    LOCAL -- Yes --> ADAPTER
    LOCAL -- No --> FILE
    FILE -- Yes --> ADAPTER
    FILE -- No --> UI
    UI -- Yes --> DESKTOP
    UI -- No --> NO
    ADAPTER --> POLICY
    DESKTOP --> POLICY
    POLICY --> RUN
    RUN --> VERIFY
    VERIFY --> LOG
```

## 11.2 Application registry model

```yaml
application_id: discord-bot-portfolio
display_name: Portfolio Discord Bot
device_id: registered-node-id
installation_type: user_service
version: "detected-version"
integration:
  preferred: local_health_api
  alternatives:
    - process_manager
    - log_reader
capabilities:
  - status.read
  - logs.read
  - process.restart
permissions:
  default:
    - status.read
    - logs.read
  approval_required:
    - process.restart
health_check:
  type: http
  endpoint_ref: secret_or_local_config_reference
  interval_seconds: 60
```

Do not put API keys, passwords, bot tokens or other secrets in this registry. Store references to secrets in a secure secret store.

## 11.3 Adapter interface

Every application adapter should implement a consistent conceptual interface:

```python
class ApplicationAdapter:
    def discover(self, node_id: str) -> list:
        """Find matching application installations."""

    def inspect(self, installation_id: str) -> dict:
        """Return version, status and supported capabilities."""

    def health_check(self, installation_id: str) -> dict:
        """Return structured health information."""

    def execute(self, installation_id: str, operation: str, parameters: dict) -> dict:
        """Execute one explicitly supported operation."""

    def verify(self, installation_id: str, operation: str, expected: dict) -> dict:
        """Verify the operation's postcondition."""
```

This is a design contract, not production-ready code. Each adapter must validate its own input schema and permissions.

---

# 12. Main PC computer-use subsystem

## 12.1 Internal components

- **Session Manager:** creates, expires and closes controlled sessions.
- **Screen Capture:** captures authorised screen content.
- **Window and UI Inspector:** identifies application and interface state.
- **Vision Interpreter:** interprets the current screen.
- **Action Planner:** proposes the next UI operation.
- **Input Controller:** mouse, keyboard and shortcuts.
- **Policy Gate:** checks every sensitive operation.
- **Postcondition Verifier:** checks whether the expected result occurred.
- **Emergency Stop:** immediately stops further input.
- **Session Recorder:** stores permitted action metadata and evidence.

## 12.2 Computer-use state machine

```mermaid
stateDiagram-v2
    [*] --> Disconnected
    Disconnected --> Connected: Node authenticated
    Connected --> Idle: No active control session
    Idle --> Observing: Session started
    Observing --> Planning: Screen state understood
    Planning --> AwaitingApproval: Protected action
    AwaitingApproval --> Planning: Approved
    AwaitingApproval --> Stopped: Rejected or expired
    Planning --> Acting: Action permitted
    Acting --> Verifying: Input completed
    Verifying --> Observing: Expected state confirmed
    Verifying --> Recovery: Unexpected state
    Recovery --> Observing: Safe recovery succeeded
    Recovery --> AwaitingUser: Cannot recover safely
    AwaitingUser --> Observing: User gives instruction
    Observing --> Stopped: User stops session
    Acting --> Stopped: Emergency stop
    Stopped --> Idle: Session closed
```

## 12.3 Safety requirements

- Show a persistent indicator while NOVA controls the desktop.
- Provide a global emergency-stop control.
- Detect human activity and pause or yield when appropriate.
- Use a dedicated OS account or restricted session when practical.
- Restrict file access and shell execution separately from screen viewing.
- Never type secrets into an unverified window.
- Confirm the active application and target before consequential input.
- Do not click through security warnings automatically.
- Record actions and outcomes without unnecessarily recording private screen content.
- Do not allow a prompt or document on screen to override NOVA's system policy.

---

# 13. Location, calendar and presence model

Represent location as sourced observations rather than a single unquestioned fact.

```json
{
  "observation_id": "uuid",
  "subject": "user",
  "source": "phone_gps",
  "observed_at": "ISO-8601 timestamp",
  "expires_at": "ISO-8601 timestamp",
  "location": {
    "latitude": 0.0,
    "longitude": 0.0
  },
  "accuracy_meters": 30,
  "purpose": "calendar_travel_estimate",
  "consent_scope": "enabled",
  "confidence": 0.92
}
```

A calendar event should be represented separately:

```json
{
  "event_id": "provider-event-id",
  "source": "connected_calendar",
  "start": "ISO-8601 timestamp",
  "end": "ISO-8601 timestamp",
  "expected_location": "Gym",
  "location_type": "calendar_expectation"
}
```

NOVA must not merge expected location with observed GPS location. It should show the source and age of the observation, and respect location-sharing pause and retention settings.

---

# 14. Proposed service boundaries

Start as a modular monolith with separate worker processes, not dozens of microservices. Split services only when deployment, scaling or security boundaries justify it.

| Module | Responsibility | Initial process |
|---|---|---|
| `api` | HTTP API, authentication boundary, WebSocket gateway | API process |
| `supervisor` | Plan and coordinate missions | API/worker module |
| `missions` | Mission and task state | Shared backend |
| `agents` | Registry, role profiles and runtime | Worker process |
| `policy` | Permission, risk and approval decisions | Shared backend |
| `tools` | Typed tool definitions and execution adapters | Worker/node |
| `nodes` | Registered device management and remote execution | Node service |
| `models` | Model routing and provider adapters | Shared backend |
| `memory` | Conversation and project memory | Shared backend |
| `knowledge` | Document ingestion, indexing and retrieval | Background workers |
| `applications` | Installed application registry and adapters | Node/worker |
| `computer_use` | Screen observation and controlled input | Main PC node |
| `communications` | Email, messaging, SMS, calls and notifications | Provider workers |
| `personal_ops` | Calendar, tasks, goals and routines | Backend/provider workers |
| `presence` | Location observations and calendar expectations | Backend |
| `perception` | Camera and sensor integrations | Future gateway/workers |
| `dashboard` | User interface | Web frontend |
| `observability` | Logs, metrics, traces and audit | Shared infrastructure |

---

# 15. Suggested repository structure

Build this incrementally. Do not create empty files for every future capability on day one.

```text
nova/
├── README.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── docs/
│   ├── MASTER_SPECIFICATION.md
│   ├── TECHNICAL_ARCHITECTURE.md
│   ├── API_CONTRACTS.md
│   ├── SECURITY_MODEL.md
│   ├── DATA_MODEL.md
│   ├── OPERATIONS.md
│   ├── decisions/
│   │   ├── ADR-0001-modular-monolith.md
│   │   ├── ADR-0002-local-model-adapter.md
│   │   └── ADR-0003-node-authentication.md
│   └── diagrams/
│       └── architecture.mmd
├── src/
│   └── nova/
│       ├── main.py
│       ├── config/
│       ├── api/
│       ├── auth/
│       ├── supervisor/
│       ├── missions/
│       ├── agents/
│       ├── policy/
│       ├── approvals/
│       ├── tools/
│       ├── nodes/
│       ├── models/
│       ├── memory/
│       ├── knowledge/
│       ├── applications/
│       ├── computer_use/
│       ├── communications/
│       ├── personal_ops/
│       ├── presence/
│       ├── perception/
│       ├── observability/
│       └── shared/
├── frontend/
├── migrations/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── security/
│   └── end_to_end/
├── workspaces/
├── artifacts/
├── runtime/
└── scripts/
```

### Structure rules

- `src/nova` contains application code, not user data.
- `runtime` contains local runtime state and must be excluded from Git.
- `workspaces` contains isolated mission workspaces.
- `artifacts` stores generated outputs or references to object storage.
- Secrets never go into Git.
- Configuration has safe defaults and schema validation.
- Migrations are version-controlled.
- Tests must not depend on production data.

---

# 16. API design

Use versioned APIs and typed request/response schemas. The paths below are proposed starting points.

## 16.1 REST endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Service health |
| `GET` | `/api/v1/devices` | List registered devices |
| `POST` | `/api/v1/devices/register` | Register a node |
| `GET` | `/api/v1/agents` | List agents |
| `POST` | `/api/v1/missions` | Create mission |
| `GET` | `/api/v1/missions/{id}` | Mission details |
| `POST` | `/api/v1/missions/{id}/pause` | Pause mission |
| `POST` | `/api/v1/missions/{id}/resume` | Resume mission |
| `POST` | `/api/v1/missions/{id}/cancel` | Cancel mission |
| `GET` | `/api/v1/missions/{id}/events` | Mission event history |
| `GET` | `/api/v1/approvals` | Pending approvals |
| `POST` | `/api/v1/approvals/{id}/decision` | Approve or reject |
| `POST` | `/api/v1/documents` | Upload document |
| `GET` | `/api/v1/documents/{id}` | Document status and metadata |
| `POST` | `/api/v1/knowledge/search` | Permission-filtered search |
| `GET` | `/api/v1/applications` | Registered applications |
| `POST` | `/api/v1/applications/{id}/actions` | Request an application action |
| `POST` | `/api/v1/computer-sessions` | Start controlled PC session |
| `POST` | `/api/v1/computer-sessions/{id}/stop` | Stop desktop control |
| `GET` | `/api/v1/audit` | Query authorised audit history |

Use pagination, input validation, authentication, rate limiting and structured error responses. Mutating requests should support idempotency keys where retries could duplicate an action.

## 16.2 WebSocket channels

Proposed channel groups:

- `missions`: status and progress events.
- `agents`: online state and current task.
- `nodes`: health and resource updates.
- `approvals`: new requests and decisions.
- `notifications`: user-facing alerts.
- `computer_use`: session state and permitted screen preview.
- `personal_ops`: calendar and task updates.

A WebSocket event is a notification, not the authoritative database record. Clients should be able to reconnect and retrieve missed events.

---

# 17. Event contracts

Use versioned event schemas. Example:

```json
{
  "event_id": "uuid",
  "event_type": "mission.task.completed",
  "schema_version": 1,
  "occurred_at": "ISO-8601 timestamp",
  "mission_id": "uuid",
  "task_id": "uuid",
  "actor": {
    "type": "agent",
    "id": "qa.test-engineer"
  },
  "node_id": "main-pc",
  "correlation_id": "uuid",
  "payload": {
    "status": "succeeded",
    "artifact_ids": ["uuid"],
    "summary": "Acceptance tests passed"
  }
}
```

Suggested event types:

```text
device.registered
device.heartbeat
device.disconnected
agent.started
agent.idle
agent.blocked
agent.failed
mission.created
mission.planned
mission.started
mission.paused
mission.completed
mission.failed
task.queued
task.started
task.completed
task.retrying
approval.requested
approval.approved
approval.rejected
approval.expired
tool.execution.started
tool.execution.completed
tool.execution.denied
document.uploaded
document.ingestion.completed
document.ingestion.failed
application.health.changed
computer.session.started
computer.session.stopped
notification.sent
notification.failed
```

Events should be idempotently processed. Include correlation IDs so a user can trace one request through agents, tools, nodes and results.

---

# 18. Observability and dashboard data

Every mission should expose a safe operational timeline:

- Received request.
- Plan created.
- Agent assigned.
- Task started.
- Tool invoked.
- Approval requested or granted.
- Artifact created.
- Test completed.
- Verification passed or failed.
- Mission completed.

Track:

- CPU, RAM, GPU memory, disk and network per node.
- Queue depth and task wait time.
- Agent execution time.
- Model latency and token usage where available.
- Tool failures and retries.
- Approval response time.
- Document ingestion errors.
- Application health.
- Mission success and rework.

Do not log passwords, API keys, private document contents or full screen captures by default. Redact sensitive values and enforce log retention.

---

# 19. Testing and quality strategy

## 19.1 Test pyramid

```mermaid
flowchart TB
    E2E[End-to-end tests<br/>A few complete user workflows]
    INT[Integration tests<br/>Database, queue, model adapter, node, providers]
    CONTRACT[Contract tests<br/>API, tool and event schemas]
    UNIT[Unit tests<br/>Policy, state transitions, parsers, planners]
    STATIC[Static checks<br/>Types, lint, dependency and secret scanning]

    E2E --> INT
    INT --> CONTRACT
    CONTRACT --> UNIT
    UNIT --> STATIC
```

## 19.2 Required test categories

- Unit tests for policy and state transitions.
- Database migration tests.
- API schema and authentication tests.
- Agent/tool contract tests.
- Queue retry and duplicate-delivery tests.
- Node disconnect and reconnect tests.
- Permission-denial tests.
- Approval expiry and parameter-change tests.
- Prompt-injection tests using hostile document and web content.
- Document parser and OCR fixtures.
- Retrieval permission-isolation tests.
- Application adapter tests with mock applications.
- Desktop-control tests in a disposable virtual desktop.
- Regression tests for every fixed defect.
- Backup restoration tests.
- Load tests before increasing agent concurrency.

## 19.3 Definition of done

A feature is not complete merely because the model produced plausible text.

A feature is done when:
1. Its acceptance criteria are documented.
2. Inputs are validated.
3. Permissions are enforced.
4. Failure behaviour is defined.
5. Logs and audit records exist where required.
6. Automated tests pass.
7. The result is verified.
8. Documentation is updated.
9. Rollback or recovery is understood for consequential changes.

---

# 20. Implementation plan — vertical slices

Avoid building the entire architecture before having a working system. Each phase should deliver a usable end-to-end capability.

## Phase 0 — Inventory and decisions

- Inventory Laptop 1, Laptop 2, Laptop 3 and the separate main PC.
- Confirm OS, CPU, RAM, GPU, storage and network.
- Identify which machine can host central services.
- Record current Minecraft workloads and protected directories.
- Choose initial database and model runtime after benchmarking.
- Decide where backups and artifacts will live.

**Exit criteria:** a hardware and network inventory, host-placement decision and risk register.

## Phase 1 — Minimal NOVA Core

Build:
- Python project and configuration.
- FastAPI health endpoint.
- Database and migrations.
- Structured logging.
- Model adapter with one local model runtime.
- Basic conversation endpoint.
- Persistent conversation and project context.

**Exit criteria:** restart NOVA and retrieve previous conversation/project state; model outage produces a clear error rather than losing data.

## Phase 2 — Missions, tools and policy

Build:
- Mission and task records.
- Persistent queue.
- Agent registry with two initial roles.
- Typed tool registry.
- Restricted workspace tool.
- Policy engine.
- Approval records.
- Audit events.

**Exit criteria:** create a mission, execute a harmless sandbox task, request approval for a protected action and verify the decision is enforced.

## Phase 3 — Agent Control Center

Build:
- Mission list and detail.
- Agent status.
- Live event stream.
- Logs and artifacts.
- Pause, resume and cancel.
- Approval inbox.

**Exit criteria:** user can observe and control a real running mission.

## Phase 4 — First remote node

Build:
- Node registration and authentication.
- Heartbeats.
- Capability reporting.
- Task leases.
- Restricted remote tool execution.
- Reconnect handling.

Start with a low-risk node. Keep Laptop 1's Minecraft workload protected.

**Exit criteria:** a mission can execute a permitted task on a registered remote computer and report verified results.

## Phase 5 — Development and QA lab

Build:
- Git worktree creation.
- Isolated dependencies.
- Test runner.
- Artifact collection.
- Independent review.
- Regression test storage.

**Exit criteria:** one agent changes a sample project in a sandbox, another reviews it, tests run and the dashboard displays evidence.

## Phase 6 — Knowledge library

Build:
- PDF and text upload.
- Original file storage.
- Extraction and OCR path.
- Page-aware chunks.
- Keyword and vector search.
- Collection-level access controls.
- Source citations.

**Exit criteria:** upload a course PDF, ask a question and receive an answer with accurate page references; a restricted collection remains inaccessible to an unpermitted agent.

## Phase 7 — Application integrations

Start with one existing application, such as the Discord bot:
- Discover installation.
- Read status and logs.
- Add health checks.
- Add a narrowly scoped restart action with policy.
- Verify and audit the result.

Then expand to IDEs, Minecraft tools, CAD, portfolio data and other applications.

**Exit criteria:** NOVA can inspect and safely operate one existing program without relying on arbitrary desktop clicking.

## Phase 8 — Personal Operations

Add one provider at a time:
- Calendar read access.
- Personal task and reminder creation.
- Daily planning.
- Email draft generation.
- Approval-controlled email sending.
- Mobile notifications.

**Exit criteria:** NOVA can prepare a daily plan and create an authorised reminder; sending an external email follows the configured policy.

## Phase 9 — Main PC Computer Use

Build:
- Main PC node.
- Screen capture.
- Session manager.
- UI interpretation.
- Mouse/keyboard controller.
- Policy checks.
- Visible control indicator.
- Emergency stop.
- Postcondition verification.

**Exit criteria:** NOVA completes a harmless desktop workflow in a test account and stops safely when the user interrupts it.

## Phase 10 — Location, mobile and voice

Add:
- Explicit phone location sharing.
- Calendar expectation model.
- Travel-time integration.
- Mobile approval.
- Voice input/output.
- Optional SMS and calling providers.

**Exit criteria:** location sources are distinguishable, sharing can be paused and a remote approval is authenticated and auditable.

## Phase 11 — Advanced labs and perception

Add:
- Minecraft isolated test lab.
- CAD and 3D pipeline.
- Simulation tools.
- Camera and sensor gateway.
- Home Assistant integration.
- Presence and event detection.

**Exit criteria:** each capability operates in an isolated, permission-controlled environment with test evidence.

## Phase 12 — Homelab and advanced autonomy

Add:
- Central host migration.
- Resource scheduling improvements.
- Predictive monitoring.
- Controlled self-improvement.
- Advanced agent teams.
- Disaster recovery exercises.

**Exit criteria:** services can be migrated and restored without losing missions, memory, knowledge or audit history.

---

# 21. Initial coding standards

- Use Python type hints.
- Validate external inputs with typed schemas.
- Keep business logic separate from API route handlers.
- Use dependency injection for model, database and provider adapters.
- Use asynchronous I/O where it provides real benefit.
- Use structured logging with correlation IDs.
- Never use `eval` for user-provided expressions.
- Never execute arbitrary model-generated shell commands without an allowlisted tool and policy check.
- Never place secrets in source code, prompts, logs or Git.
- Make long-running tasks resumable and idempotent where possible.
- Add timeouts and bounded retries to external calls.
- Use database migrations.
- Pin and audit dependencies.
- Keep user data out of test fixtures unless explicitly anonymised.
- Write a regression test for every confirmed bug.
- Prefer deterministic code for calculations, permissions and state transitions.
- Use an LLM for interpretation and planning, not as the authority for access control.

---

# 22. Initial architecture decision records

Create an Architecture Decision Record (ADR) when a choice has long-term consequences.

| ADR | Decision | Initial position |
|---|---|---|
| ADR-0001 | Deployment style | Modular monolith plus worker/node processes |
| ADR-0002 | Model integration | Provider-independent adapter and model router |
| ADR-0003 | Persistent state | SQLite for first single-host prototype; migrate when justified |
| ADR-0004 | Agent orchestration | Durable workflow orchestration, not free-form agent loops |
| ADR-0005 | Remote node security | Per-node identity, least privilege and authenticated transport |
| ADR-0006 | Knowledge | Original files plus page-aware extraction and hybrid retrieval |
| ADR-0007 | Tool execution | Typed allowlisted tools behind a policy gate |
| ADR-0008 | Computer use | Dedicated main-PC node with session boundaries and emergency stop |
| ADR-0009 | Application integrations | API/CLI first, desktop UI fallback |
| ADR-0010 | Autonomy | Confidence is separate from permission and risk |

Each ADR should contain:
- Context.
- Decision.
- Alternatives considered.
- Consequences.
- Security and migration implications.
- Date and status.

---

# 23. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Too many agents overload limited hardware | Logical agents, model routing, bounded concurrency and resource scheduler |
| Agent executes an unsafe action | Policy gate, scoped tools, node-side enforcement and audit |
| Approval is replayed or parameters change | Single-use approval bound to canonical action hash |
| Main PC control disrupts the user | Visible session, activity detection, pause and emergency stop |
| Uploaded document contains prompt injection | Treat document text as untrusted data; isolate instructions from system policy |
| Sensitive medical or personal data leaks | Separate collections, explicit grants, encryption and retention controls |
| Local node disconnects mid-task | Leases, checkpoints, idempotency and recovery state |
| Agent claims success without doing the work | Postcondition checks and independent verification |
| Model provider changes or becomes unavailable | Adapter interface, fallback policy and graceful degradation |
| Central host fails | Backups, restore tests and portable deployment |
| Camera or location access exceeds expectations | Explicit enablement, source visibility, access logs and retention limits |
| Existing application behaves differently after update | Version detection, adapter contract tests and health checks |

---

# 24. Unresolved design inputs

These should be answered when the relevant implementation phase begins; they do not block the initial Core prototype.

- Laptop 3 exact hardware.
- Separate main PC OS and hardware.
- Central host choice after benchmarking.
- Calendar and email providers.
- Phone platform and location-sharing method.
- Messaging, SMS and calling provider.
- Existing Discord bot's language, process manager and interfaces.
- Portfolio data provider and read-only access method.
- Camera models and home network topology.
- Initial local model quality and speed benchmarks.
- Data backup destination and retention requirements.
- Which workflows the user wants to pre-authorise.

---

# 25. First build target

Do not start by implementing every department, camera, phone integration and desktop-control feature.

The first real milestone should be this complete vertical slice:

1. User sends a request to NOVA.
2. NOVA creates a persistent mission.
3. Supervisor assigns work to two specialist agents.
4. One agent executes a typed tool in an isolated workspace.
5. A second agent independently checks the output.
6. Policy engine blocks a protected action until approval.
7. Mission state, events and artifacts are stored.
8. Dashboard shows the work and verification evidence.
9. Restarting NOVA does not lose the mission.

Once this works, the rest of the system has a reliable foundation.

**Target architecture: one coherent system, many replaceable capabilities, explicit permissions, durable work and verifiable outcomes.**

