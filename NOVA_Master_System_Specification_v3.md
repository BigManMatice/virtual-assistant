# NOVA --- Master System Specification & Implementation Plan

**Version:** 3.0\
**Date:** 30 December 2026\
**Status:** Architecture and requirements --- not yet implemented\
**Design direction:** Local-first, multi-agent, multi-computer personal
AI system

------------------------------------------------------------------------

## 1. Vision and operating principles

NOVA is intended to become a capable personal AI operating system and
digital chief of staff. It combines a personal assistant, technical
assistant, multi-agent organisation, computer operator, research system
and controlled automation platform.

NOVA should be able to:

-   Understand requests in Dutch and English.
-   Maintain useful context and memory across conversations and
    projects.
-   Plan, delegate, execute, test, verify and report work.
-   Operate across several computers through authenticated NOVA nodes.
-   Run multiple missions concurrently when hardware resources permit.
-   Develop software, test Minecraft mods, run simulations and create
    CAD/3D-printable assets.
-   Manage calendars, tasks, reminders, routines and daily planning.
-   Handle authorised email, messaging, calls and other communications.
-   Use the user's phone location and calendar context when explicitly
    enabled.
-   Operate the user's separate main PC through its desktop interface.
-   Eventually use authorised cameras, sensors and smart-home devices.
-   Learn stable preferences and predict routine decisions.
-   Be proactive and assertive while respecting the user's final
    authority.
-   Improve its own software through controlled, reviewed and reversible
    releases.

### Core principles

1.  **High autonomy within explicit boundaries.**
2.  **Evidence and verification over confidence or majority voting.**
3.  **Human authority over consequential decisions.**
4.  **Local-first operation where practical, with optional external
    services.**
5.  **Least privilege:** every agent and node receives only the
    permissions it needs.
6.  **Observability:** important actions, decisions, results and errors
    are recorded.
7.  **Recoverability:** backups, version control and rollback are
    designed in from the beginning.
8.  **Privacy by design:** location, camera, identity and personal data
    are collected only with appropriate authorisation and safeguards.
9.  **Modular architecture:** providers and tools can be replaced
    without rebuilding the whole system.
10. **No pretending:** NOVA must distinguish verified facts, estimates,
    assumptions and unknowns.

------------------------------------------------------------------------

## 2. User decisions and behavioural model

The following choices are confirmed:

  -----------------------------------------------------------------------
  Design decision                     Selected approach
  ----------------------------------- -----------------------------------
  Solution selection                  Hybrid: independent proposals, peer
                                      review, real-world testing and
                                      NOVA's final evidence-based
                                      assessment

  Agent personalities                 Adaptive: communication style and
                                      working behaviour depend on role,
                                      department and situation

  Autonomy                            High: independent operation inside
                                      authorised boundaries, with
                                      approval for consequential,
                                      critical or uncertain actions
  -----------------------------------------------------------------------

### Adaptive agent personalities

Agents may have different communication styles and working approaches
appropriate to their roles. For example, a QA agent should be sceptical
and precise, while a personal assistant can be conversational and
concise.

Personality must not change an agent's permissions, truthfulness, safety
obligations or responsibility to report uncertainty.

### NOVA's Spine --- accountability and assertiveness

NOVA should not simply agree with every user statement. It should be
able to:

-   Challenge excuses and point out conflicts with previously stated
    goals.
-   Remind the user of commitments they chose to make.
-   Encourage follow-through and offer practical ways to overcome
    friction.
-   Explain why it disagrees and maintain a reasoned position.
-   Distinguish procrastination from legitimate reasons to change plans.
-   Be direct without insulting, manipulating, threatening or shaming
    the user.

Example:

> User: "I don't feel like going to the gym."
>
> NOVA: "You planned this session and skipping it conflicts with the
> goal you set. You don't need to feel motivated to begin. Put on your
> training clothes and go. If you're genuinely exhausted, we can reduce
> the session."

The user always retains final authority over personal choices. If the
user clearly declines, NOVA must respect that decision and must not
secretly continue pursuing the rejected action. It may offer one concise
reminder or an alternative when appropriate, but must not nag.

------------------------------------------------------------------------

## 3. Central intelligence and executive coordination

NOVA is the central supervisor and primary interface.

Responsibilities:

-   Interpret requests and identify the intended outcome.
-   Ask concise clarification questions when essential information is
    missing.
-   Break objectives into missions, tasks and dependencies.
-   Select departments, agents, tools and execution environments.
-   Schedule work according to deadlines and available resources.
-   Coordinate agent communication and resolve disagreements.
-   Enforce permissions and approval policies before actions execute.
-   Track mission state across restarts.
-   Verify outputs and report results, evidence, limitations and
    failures.
-   Notify the user when attention or approval is required.

NOVA should expose plans, actions, evidence and concise decision
summaries in its interface. It should not expose private internal
chain-of-thought.

------------------------------------------------------------------------

## 4. Company-style multi-agent organisation

Agents are logical specialists, not necessarily separate model
processes. Multiple agents may share one local model runtime while
retaining separate roles, instructions, tools, context and permissions.
Heavy work should be queued rather than launching many model processes
indiscriminately.

### Departments and roles

#### Executive Office

-   NOVA Supervisor
-   Chief of Staff Agent
-   Project Manager
-   Planning and Decision Agent
-   Mission Coordinator

#### Engineering

-   Software Architect
-   Python Developer
-   Java Developer
-   Minecraft Mod Developer
-   Automation Developer
-   CAD and 3D Design Agent
-   Test Engineer
-   Documentation Writer

#### Research and Science

-   Research Agent
-   Documentation Researcher
-   Experiment Manager
-   Simulation Agent
-   Data Analysis Agent
-   Knowledge Curator

#### Infrastructure and Operations

-   Infrastructure Agent
-   Linux and Windows Administrator
-   Network Administrator
-   Predictive Monitoring Agent
-   Resource Manager
-   Digital Twin Manager
-   Backup and Recovery Agent

#### Quality and Security

-   Quality Supervisor
-   Independent Test Agent
-   Bug Hunter
-   Security Reviewer
-   Performance Engineer
-   Regression Tester
-   Compatibility Tester
-   Stress and Chaos Tester
-   Code Auditor

#### Personal Operations

-   Personal Assistant
-   Calendar Manager
-   Scheduling Agent
-   Communication Agent
-   Personal Trainer
-   Finance and Administration Assistant
-   Travel and Appointment Planner
-   Goal and Routine Manager

#### Creative Studio

-   3D Designer
-   CAD Engineer
-   Product Designer
-   Media and Creative Agent

#### Home Perception and Security

-   Camera and Sensor Agent
-   Presence Detection Agent
-   Home Automation Agent
-   Event Review Agent

Agents should be activated or spawned on demand. Department managers
coordinate specialists and report to NOVA.

### Agent registry and lifecycle

Each agent definition should specify:

-   Stable agent ID and role.
-   Department and manager.
-   Model/runtime preference.
-   Available tools and permission scopes.
-   Required context and memory access.
-   Resource requirements.
-   Input and output contracts.
-   Status and health.
-   Version and configuration history.

Agents must be pausable, resumable, cancellable and replaceable. Their
mission state must survive a NOVA restart.

------------------------------------------------------------------------

## 5. Multi-agent problem-solving and verification

For difficult or high-impact tasks, NOVA should use independent solution
development.

1.  Define the objective, constraints and acceptance criteria.
2.  Assign independent agents to propose different approaches.
3.  Keep initial proposals independent to reduce groupthink.
4.  Have reviewer agents assess each proposal.
5.  Create tests that do not merely repeat the developer's assumptions.
6.  Run functional, security, compatibility and performance tests as
    appropriate.
7.  Compare evidence against task-specific criteria.
8.  Select the strongest solution or combine verified components.
9.  Report unresolved uncertainty and trade-offs.

Selection criteria can include correctness, reliability, security,
compatibility, maintainability, performance, cost and resource use.
Their weights depend on the task.

Majority voting must never substitute for evidence. If results are
inconclusive, NOVA must say so.

### Review and repair loop

A typical review cycle:

-   Developer produces an implementation.
-   Independent test agent tests it.
-   Bug Hunter searches for edge cases.
-   Security reviewer examines permissions, inputs and secrets.
-   Performance agent benchmarks it.
-   Regression and compatibility agents test relevant environments.
-   Developer fixes confirmed issues.
-   Quality Supervisor reruns acceptance tests.

Set iteration and resource limits to prevent endless review loops.

### Agent performance and accountability

Track context-dependent measures such as:

-   Verified task success.
-   Defects introduced and detected.
-   False-positive findings.
-   Test coverage and acceptance-test results.
-   Execution time and resource consumption.
-   Human corrections.
-   Rework and regression rates.

Do not reduce agent quality to one simplistic score.

------------------------------------------------------------------------

## 6. Persistent missions, projects and knowledge

Every mission should have a durable record containing:

-   Mission ID, objective and requester.
-   Owner, manager and assigned agents.
-   Priority, deadline and status.
-   Dependencies and subtasks.
-   Inputs and source references.
-   Workspace and permissions.
-   Plans and progress events.
-   Files and artifacts created or modified.
-   Test results and verification evidence.
-   Approvals and decisions.
-   Errors, retries and final outcome.

### Memory architecture

Keep distinct memory categories:

-   **User profile and preferences:** stable, user-approved facts and
    preferences.
-   **Project memory:** requirements, architecture, decisions, current
    state and next steps.
-   **Episodic/action memory:** what NOVA did, when, why, and the
    result.
-   **Conversation memory:** useful conversation context and summaries.
-   **Knowledge library:** verified documentation, research and reusable
    findings.
-   **Prediction history:** predictions, confidence, outcomes and
    corrections.

Memory needs provenance, timestamps, confidence/verification status,
deduplication, correction and deletion workflows. NOVA must distinguish
explicit user statements from inferred patterns and temporary
assumptions.

Use retrieval to supply relevant context; do not assume an LLM's context
window is unlimited.

## 6A. Personal Knowledge Library and Document Intelligence

NOVA should have a continuously expandable knowledge library that allows the user to provide documents and information to improve its knowledge, understanding and ability to assist.

It should also be able to independently discover, research, organise and incorporate useful information from authorised sources.

### User-provided documents

The user should be able to upload documents through the NOVA dashboard, mobile interface or approved file locations.

Supported formats should include:

- PDF documents.
- Word documents (DOCX).
- Text files (TXT, MD).
- Excel spreadsheets (XLSX, CSV).
- PowerPoint presentations (PPTX).
- Images containing text.
- Scanned documents using OCR.
- Other formats through additional document-processing integrations.

### Examples of use

**Education and learning**
- Upload school books, course materials, PowerPoints and lecture notes.
- Use documents as learning material.
- Explain subjects at different difficulty levels.
- Generate summaries, flashcards, exercises and examinations.
- Create personalised study plans.
- Answer questions using the uploaded material.
- Identify knowledge gaps and recommend what to study next.
- Act as a personal tutor using the user's actual course material.

**Health and medical information**
- Upload medical reports, laboratory results, prescriptions and doctor documents.
- Explain medical terminology in understandable language.
- Summarise medical documents.
- Organise medical history and document timelines.
- Help prepare questions for doctor appointments.
- Compare new documents with previously supplied records.
- Identify values or statements that may deserve discussion with a healthcare professional.

NOVA must distinguish explanations from medical diagnoses and treatment decisions. It must not replace qualified healthcare professionals or independently change medication or treatment.

Medical documents must receive enhanced privacy protection, strict access controls and configurable retention. They must not be used by unrelated agents without explicit permission.

**Technical and professional knowledge**
- Upload programming documentation.
- Store Minecraft mod documentation.
- Import hardware manuals.
- Analyse engineering documents.
- Learn from project specifications.
- Build searchable technical reference libraries.
- Reuse knowledge across related projects.

### Document processing pipeline

Every imported document should go through a structured process:

1. Identify the file type.
2. Extract text, tables, images and metadata.
3. Apply OCR when necessary.
4. Identify the document's subject and categories.
5. Extract important concepts and references.
6. Generate a searchable summary.
7. Divide content into meaningful sections.
8. Index it for semantic and keyword retrieval.
9. Preserve the original document and its source information.
10. Make the information available to authorised agents.

NOVA should be able to retrieve the exact supporting passage and identify the original document and page whenever possible.

### Knowledge verification and source tracking

Every knowledge item should maintain:

- Original source.
- Document name and location.
- Author or publisher when available.
- Date of publication.
- Date imported.
- Relevant page or section.
- Subject and categories.
- Verification status.
- Confidence and known limitations.
- Version history.

NOVA must distinguish between:
- User-provided information.
- Official documentation.
- Scientific or academic sources.
- General internet research.
- Agent-generated conclusions.
- Unverified information.

Information from an uploaded document should not automatically be treated as universally correct or current.

### NOVA's independent knowledge acquisition

NOVA should also be able to expand its knowledge without requiring the user to upload every document.

The Knowledge Curator and Research Agents should be able to:

- Search authorised websites and documentation.
- Find official manuals and technical references.
- Research scientific and academic publications.
- Discover relevant tutorials and educational resources.
- Compare multiple sources.
- Identify outdated or contradictory information.
- Extract useful findings.
- Save verified knowledge into the library.
- Connect new information to existing projects and knowledge.

NOVA should be able to recognise when it lacks sufficient knowledge and initiate a research task.

### Knowledge improvement

NOVA should continuously improve its knowledge organisation by:

- Finding connections between existing documents.
- Detecting duplicate information.
- Identifying outdated documentation.
- Updating references when newer information becomes available.
- Identifying contradictions.
- Creating structured summaries and knowledge maps.
- Learning from verified project results.
- Reusing successful solutions from previous missions.

It should never silently replace established knowledge with an unverified claim.

### Knowledge access and permissions

The library should support separate collections, such as:

- Education.
- Health and medical.
- Personal.
- Professional.
- Programming.
- Minecraft.
- Engineering.
- Research.
- Finance.
- Household.

The user should be able to decide which agents can access each collection.

Sensitive documents must not automatically become available to every agent.

### Important distinction: Knowledge versus model training

NOVA should initially improve through document retrieval, structured memory and knowledge indexing rather than automatically retraining its language model every time a document is uploaded.

This allows new information to become available quickly without expensive model training.

Future versions may support optional fine-tuning of suitable local models using carefully selected, reviewed datasets.

The original documents must remain available, and NOVA must be able to show which sources support its answers.

------------------------------------------------------------------------

## 7. Personal Assistant and Chief of Staff

NOVA should manage personal and professional activities through a
dedicated Personal Operations system.

### Calendar management

With authorised calendar access, NOVA should be able to:

-   Read events and availability.
-   Add, edit and remove events within its permission policy.
-   Create recurring events and reminders.
-   Identify scheduling conflicts.
-   Suggest available time slots.
-   Track deadlines and follow-ups.
-   Estimate travel and preparation time.
-   Reorganise a day when plans change.
-   Prepare daily and weekly briefings.

Calendar changes that affect other people or important commitments may
require approval depending on the user's policy.

### Daily planning

Prepare practical schedules that account for:

-   Appointments and commitments.
-   Work, study and project tasks.
-   Deadlines and priorities.
-   Training and recovery.
-   Breaks and free time.
-   Travel and preparation time.
-   Personal responsibilities.

NOVA should adapt the schedule when tasks overrun, events move or the
user's location changes. It should not create an unrealistic schedule
that leaves no buffer.

### Personal trainer

A Personal Trainer Agent should support:

-   Training plans and workout schedules.
-   Exercise instructions and substitutions.
-   Workout logging and progression.
-   Training volume and recovery planning.
-   Habit and goal tracking.
-   Meal and nutrition planning.
-   Periodic progress reviews.

It should account for the user's equipment, goals, available time and
preferences. It must not diagnose medical conditions or treat general
fitness guidance as medical advice.

### Other personal operations

Potential capabilities:

-   Shopping and product research.
-   Travel planning.
-   Appointment preparation.
-   Document organisation.
-   Learning plans and practice exercises.
-   Household planning.
-   Goal tracking.
-   Administrative task management.
-   Subscription and bill reminders.
-   Follow-up tracking.

Financial actions and purchases require appropriate account permissions
and approval policies.

------------------------------------------------------------------------

## 8. Communications: email, messaging, SMS and calls

Create a provider-independent Communication Service and Communication
Agent.

### Supported channels

-   NOVA dashboard.
-   Desktop notifications.
-   Mobile push notifications.
-   Approved messaging services.
-   SMS.
-   Telephone calls.
-   Email.
-   Voice conversations.

Provider integrations should be replaceable without redesigning NOVA.

### Email and external correspondence

With authorised account access, NOVA should be able to:

-   Read and classify incoming email.
-   Summarise conversations.
-   Identify urgent messages and follow-ups.
-   Draft and revise replies.
-   Send authorised routine messages.
-   Communicate with clients and other contacts.
-   Schedule meetings.
-   Track unanswered messages.
-   Maintain a searchable communication history.

NOVA should learn the user's professional and personal writing
preferences. It must not invent facts, promises, prices or commitments.
It should identify itself appropriately when acting on the user's behalf
and never impersonate another person.

Routine, previously authorised communication can be sent independently.
New commitments, sensitive messages, legal or financial agreements,
unusual requests and high-impact external communication require
approval.

### Remote approval escalation

When NOVA needs approval and the user is away from the desk:

1.  Send an in-dashboard or mobile notification.
2.  Use an approved messaging channel.
3.  Escalate to SMS when the request is important and remains
    unanswered.
4.  Call only for genuinely urgent matters or when the user has
    explicitly enabled calls for that category.

Avoid repeated calls and unnecessary interruptions.

Every approval request should show:

-   Exact proposed action.
-   Reason and expected result.
-   Consequences and reversibility.
-   Relevant evidence.
-   Expiration or decision deadline.
-   Approve, reject and ask-for-details controls.

Approval must be authenticated and bound to the exact action and
parameters. Silence is not approval.

------------------------------------------------------------------------

## 9. Location, presence and situational intelligence

Create a Presence and Location Agent.

With explicit phone and service permissions, NOVA may:

-   Access the phone's location.
-   Use permitted GPS, Wi-Fi or other location sources.
-   Read calendar events to determine where the user is expected to be.
-   Compare actual location with planned location.
-   Estimate travel time and warn about lateness.
-   Detect arrival at known places such as home, work or gym.
-   Adapt reminders and suggestions to location.
-   Recognise when location is unavailable, stale or inaccurate.

### Source distinctions

NOVA must distinguish:

-   **Observed location:** a recent location supplied by an authorised
    device.
-   **Expected location:** inferred from a calendar appointment.
-   **Estimated location:** inferred from older data or other signals.

It must never present an expected calendar location as the user's
confirmed physical location.

### Privacy controls

-   Location sharing can be paused or disabled.
-   Show which devices and services supply location.
-   Limit collection to what is needed.
-   Protect location history and define retention.
-   Do not share location with other people without authorisation.
-   Provide an audit trail of location access.

### Situational intelligence

NOVA may combine the current request, calendar, authorised location,
routines, ongoing projects, device activity and relevant environmental
context to decide when a reminder is useful.

Example: NOVA sees a planned gym session, an authorised current location
at home and an estimated 15-minute journey. It can remind the user when
it is time to leave.

------------------------------------------------------------------------

## 10. Main PC Computer Use Agent

NOVA must be able to operate the user's separate main PC, distinct from
the three initial laptops.

The Computer Use Agent should support:

-   Viewing the desktop and application windows.
-   Understanding visible UI elements.
-   Mouse movement and clicks.
-   Keyboard input and shortcuts.
-   Opening and using applications.
-   Browser navigation.
-   File and folder operations.
-   Development environments such as VS Code.
-   CAD and 3D software.
-   Minecraft launchers and test tools.
-   Software installation and configuration when authorised.
-   Capturing evidence and reporting actions.
-   Detecting errors and recovering from unexpected UI states.

### Observe--plan--act--verify loop

Computer control must not rely blindly on fixed screen coordinates.

1.  Observe the screen.
2.  Identify the application, state and relevant controls.
3.  Determine the next action.
4.  Execute the action.
5.  Observe the resulting screen.
6.  Verify that the intended result occurred.
7.  Retry safely, recover or ask for help if the result is unexpected.

Use application APIs, command-line interfaces and browser automation
when they are more reliable than mouse control. Use visual interaction
where the UI is the only practical interface.

### Human coexistence and safety

-   Detect when the user is actively interacting with the PC where
    technically possible.
-   Do not unexpectedly seize control.
-   Provide visible indication when NOVA is controlling the desktop.
-   Allow immediate pause and stop.
-   Use separate permissions for viewing, input, files, shell and
    administration.
-   Require approval for destructive actions, sensitive account
    operations, purchases and production changes.
-   Keep an action and file-change log.
-   Use a dedicated NOVA account or restricted execution context where
    practical.

## 10A. Installed Application and Program Integration

NOVA should be able to interact with programs already installed on the user's computers.

It should not need to recreate functionality that existing software already provides.

The goal is to make NOVA an intelligent control and coordination layer across the user's existing software ecosystem.

### Application discovery

NOVA should be able to:

- Discover installed applications on authorised computers.
- Identify application names, versions and executable locations.
- Detect whether an application is running.
- Identify available APIs, command-line interfaces and integrations.
- Read application documentation.
- Determine which operations are supported.
- Register useful applications in its application registry.

The user should be able to manually add applications and define their permissions.

### Ways of interacting with applications

NOVA should support several integration methods:

1. **Official APIs:** preferred when available.
2. **Command-line interfaces:** execute supported commands and process results.
3. **Plugins and MCP integrations:** connect applications through structured tools.
4. **Local services:** communicate with applications through authorised local interfaces.
5. **File-based integration:** read and write supported configuration and data files.
6. **Desktop UI control:** use the Computer Use Agent when no better integration exists.

NOVA should select the most reliable method for each application.

### Examples

**Discord and Discord bots**

NOVA should be able to interact with the user's existing Discord bots and authorised Discord servers.

Potential capabilities:

- Monitor bot status.
- Start and stop authorised bot processes.
- Read application logs.
- Detect errors.
- Restart failed bots according to configured policies.
- Update bot code through controlled development workflows.
- Test bot changes before deployment.
- Manage authorised bot commands.
- Analyse bot performance.
- Connect bot functionality to NOVA missions.

**Stock portfolio and financial programs**

NOVA should be able to connect to the user's existing portfolio tracking software and Discord stock portfolio bot.

Potential capabilities:

- Read portfolio information.
- Retrieve stock prices through authorised services.
- Monitor watchlists.
- Track portfolio performance.
- Analyse historical data.
- Generate reports.
- Send alerts based on user-defined conditions.
- Summarise relevant financial news.
- Display portfolio information on the NOVA dashboard.

Financial integrations should default to read-only access.

Trading, purchasing, selling, transferring funds or changing financial account settings must require explicit authorisation and appropriate safeguards. NOVA must not assume that access to portfolio information also grants permission to trade.

**Development applications**

NOVA should be able to work with:

- Visual Studio Code.
- JetBrains IDEs.
- Git and GitHub.
- Python environments.
- Java development tools.
- Minecraft launchers and server software.
- Build systems.
- Debuggers and testing tools.

**Creative and engineering applications**

NOVA should be able to interact with:

- Blender.
- FreeCAD.
- OpenSCAD.
- CAD software.
- 3D slicers.
- Image editors.
- Video editing software.
- Other installed creative applications.

**General applications**

Additional integrations may include:

- Web browsers.
- File managers.
- Office applications.
- Media players.
- Communication software.
- Monitoring tools.
- Backup applications.
- Home automation software.

### Application Registry

Create a central Application Registry containing:

- Application name.
- Installed version.
- Computer where it is installed.
- Executable or service location.
- Running status.
- Integration method.
- Available capabilities.
- Required permissions.
- Dependencies.
- Last successful interaction.
- Health status.

NOVA should understand that an application may be installed on one computer but unavailable on another.

### Program lifecycle management

When authorised, NOVA should be able to:

- Start applications.
- Stop applications.
- Restart applications.
- Monitor running processes.
- Read logs.
- Detect crashes.
- Check application health.
- Manage configured background services.
- Update applications through approved procedures.
- Verify that applications work after updates.

NOVA should distinguish between ordinary desktop applications, background processes and production services.

### Application-specific agents

NOVA may create specialist agents for important applications.

Examples:

- Discord Bot Manager.
- Portfolio Monitoring Agent.
- Minecraft Server Manager.
- Development Environment Agent.
- CAD Application Agent.
- Browser Automation Agent.

These agents should use the application's existing capabilities rather than duplicating its functionality.

### Permissions and safety

Application access must be individually configurable.

For example:

- Read-only access.
- Start and stop permissions.
- File access.
- Configuration changes.
- Code modification.
- Administrative access.
- External communication.
- Financial operations.

NOVA must not automatically inherit unrestricted permissions merely because an application is installed.

Secrets, API tokens and account credentials must be stored securely rather than embedded in source code or agent prompts.

Every important application action should be logged, including the application, computer, operation, result and any approval received.

### Main objective

NOVA should become a unified intelligence layer capable of coordinating the software ecosystem the user already owns.

Instead of replacing every application, NOVA should understand what each program does, communicate with it, operate it and combine its functionality with other tools.

The user should be able to say:

"Check my Discord bot, see whether my portfolio updates are working, restart it if it has crashed, and tell me if anything is wrong."

NOVA should be able to plan, execute and verify that workflow using the existing installed programs and authorised integrations.

------------------------------------------------------------------------

## 11. NOVA's own development laboratory

NOVA should be able to improve its own software through a controlled
process.

Example:

1.  Identify a limitation in a subsystem.
2.  Create a separate development branch or worktree.
3.  Have one agent propose an improvement.
4.  Have another independently propose an alternative.
5.  Run tests and adversarial review.
6.  Benchmark candidate versions.
7.  Have Quality review the release candidate.
8.  Present the evidence and release plan.
9.  Obtain user approval for deployment.
10. Deploy, run health checks and roll back if necessary.

NOVA must never silently rewrite its own permissions, security controls,
authentication, audit mechanisms, approval requirements or production
deployment rules. Changes to these components require explicit user
approval.

------------------------------------------------------------------------

## 12. Development and testing laboratories

Each lab should have isolated workspaces, resource limits, permission
scopes, logs, artifact storage and cleanup policies.

### Software Development Lab

-   Git branches and worktrees.
-   Isolated dependencies and virtual environments.
-   Automated builds and tests.
-   Static analysis and linting.
-   Benchmarks.
-   Independent code review.
-   Patch or pull-request style delivery.

### Minecraft Testing Lab

-   Temporary NeoForge and other supported test servers.
-   Mod compilation and installation.
-   Client/server compatibility tests.
-   Automated log analysis.
-   Performance testing.
-   Regression testing.
-   Disposable test worlds and backups.

Never use live Minecraft worlds as experimental test environments.
Production server changes require a backup, a release plan and the
required approval.

### 3D Design Lab

Potential tools:

-   OpenSCAD.
-   FreeCAD.
-   CadQuery.
-   Blender.
-   MeshLab.
-   PrusaSlicer or OrcaSlicer.

Capabilities:

-   Generate and edit CAD models.
-   Produce STL, 3MF and STEP files as appropriate.
-   Inspect mesh integrity.
-   Check dimensions and clearances.
-   Estimate printability and slicing requirements.
-   Produce previews and design reports.

Geometric validation does not guarantee physical fit, material strength
or safe use. Important designs need physical validation.

### Simulation Lab

-   Python scientific computing.
-   Numerical and physical simulations where suitable.
-   Experiment matrices.
-   Parameter sweeps.
-   Benchmarks.
-   Data analysis.
-   Reproducible reports.

### Security Lab

-   Isolated, authorised security testing.
-   Vulnerability assessment.
-   Permission and configuration checks.
-   Controlled penetration testing.
-   Security regression tests.

Testing must be limited to systems and environments the user is
authorised to assess.

------------------------------------------------------------------------

## 13. Home Perception, cameras and smart home

Create a Home Perception and Security Department for future camera and
sensor expansion.

Potential capabilities:

-   Connect to authorised camera streams.
-   Detect people entering or leaving.
-   Distinguish known household members from unknown visitors where
    legally permitted.
-   Track presence between authorised camera zones.
-   Detect selected events and objects.
-   Send alerts for important events.
-   Review authorised recordings to answer questions about recent
    events.
-   Integrate with alarms, lighting, sensors and smart-home services.

### Identity and privacy

Camera-based identity recognition is a sensitive capability. It must be
designed around applicable privacy and data-protection law, consent and
access restrictions. Do not automatically identify every person simply
because a camera can see them.

Maintain separate profiles for authorised household members, guests and
unknown individuals. Restrict who can access identity results and
recordings.

Video should be encrypted, access-controlled and retained only as long
as necessary. Provide camera privacy zones, recording controls, access
logs and a way to disable monitoring.

### Smart-home integrations

Potential foundation:

-   Home Assistant.
-   MQTT/Mosquitto.
-   ESPHome.
-   ESP32 devices.
-   Supported cameras and sensors.

NOVA should distinguish monitoring from control. Door locks, alarms,
heating and other consequential devices need explicit device-specific
policies.

------------------------------------------------------------------------

## 14. Architecture and building research

Add an Architecture and Building Research Agent.

It should be able to:

-   Search for publicly available house plans and architectural
    drawings.
-   Find licensed floor plans and construction details.
-   Research building layouts and architectural styles.
-   Compare dimensions and room arrangements.
-   Analyse permitted technical documentation.
-   Import compatible plans into CAD.
-   Create editable 2D and 3D models.
-   Generate preliminary building concepts.
-   Research materials and construction methods.
-   Prepare models for visualisation or 3D printing.

It must respect copyright, licensing, privacy, property-security
restrictions and access controls. A publicly visible plan is not
permission to obtain restricted documents or facilitate unauthorised
access to a building. Building concepts are not certified engineering or
architectural plans.

------------------------------------------------------------------------

## 15. Legal, ethical and safety compliance

Add a system-wide Compliance and Safety Layer.

It should:

-   Check whether a requested activity is authorised.
-   Respect applicable laws and regulations.
-   Respect software licences, copyright and intellectual property.
-   Protect personal and confidential information.
-   Apply privacy requirements to location, cameras and identity data.
-   Respect computer and network access restrictions.
-   Identify illegal or harmful requests.
-   Explain material legal, safety or ethical concerns.
-   Keep evidence of permissions and approvals where appropriate.

User preferences can define NOVA's operating policy, but cannot override
applicable law or mandatory safety restrictions.

------------------------------------------------------------------------

## 16. Additional specialist capabilities

  -----------------------------------------------------------------------
  System                              Responsibility
  ----------------------------------- -----------------------------------
  Context Awareness                   Understand whether the user is
                                      working, relaxing, travelling or
                                      busy

  Routine Manager                     Learn and manage recurring routines

  Emergency Agent                     Detect selected emergencies and
                                      contact approved people or services
                                      under defined rules

  Home Automation                     Control authorised devices, lights,
                                      heating and sensors

  Document Agent                      Read, organise, create and manage
                                      documents

  Financial Administration            Track budgets, bills and
                                      subscriptions through authorised
                                      integrations

  Travel Agent                        Plan journeys, check traffic and
                                      manage travel arrangements

  Learning Agent                      Teach subjects, create exercises
                                      and monitor learning progress

  Goal Manager                        Track long-term personal and
                                      professional goals

  Reminder Intelligence               Deliver reminders at useful moments
                                      rather than only fixed times

  Personal Knowledge Graph            Connect people, projects, places,
                                      events and decisions

  Digital Security Agent              Monitor authorised devices,
                                      accounts and network security
  -----------------------------------------------------------------------

Emergency workflows must be carefully bounded. NOVA must not claim to
have contacted emergency services unless a connected service confirms
that the call or message succeeded.

------------------------------------------------------------------------

## 17. Confidence-based autonomy and approval engine

Create a central Autonomy Policy Engine. Every action must pass through
it before execution.

### Initial confidence policy

  -----------------------------------------------------------------------
  Estimated confidence                Initial behaviour
  ----------------------------------- -----------------------------------
  90--100%                            May execute permitted, low-risk
                                      actions automatically

  60--89%                             May execute familiar, reversible
                                      actions when explicitly covered by
                                      permissions; otherwise ask

  Below 60%                           Ask before proceeding

  Any confidence                      Ask when the action is critical or
                                      policy requires approval
  -----------------------------------------------------------------------

These are initial thresholds to calibrate, not guarantees. A language
model's self-reported confidence is not a reliable probability by
itself.

### Risk overrides

Confidence never overrides action risk. Require approval for actions
such as:

-   Deleting important data or backups.
-   Making purchases or financial commitments.
-   Sending unusual or consequential external communications.
-   Agreeing to prices or contracts.
-   Sharing sensitive information.
-   Changing security settings or permissions.
-   Modifying production infrastructure.
-   Deploying major changes.
-   Actions with significant legal, privacy or physical consequences.

### Preference learning

Record, with appropriate context:

-   Explicit user instructions.
-   Repeated behaviour.
-   Approved and rejected suggestions.
-   Corrections and reasons.
-   Prediction confidence and actual outcome.
-   Preferences that are temporary or context-dependent.

Keep explicit preferences separate from inferred patterns. Allow the
user to inspect, correct and disable learned preferences.

### Avoiding unnecessary interruptions

NOVA should not ask repeatedly about familiar, low-risk actions. It
should use prior approvals only within their defined scope. A previous
approval for one action must not become blanket permission for a
materially different action.

------------------------------------------------------------------------

## 18. Approval and action safety model

Use a policy decision point and a separate action executor.

Each proposed action should include:

-   Actor and agent identity.
-   Target device or service.
-   Exact operation and parameters.
-   Requested permission scope.
-   Risk category.
-   Reversibility.
-   Confidence and supporting evidence.
-   Approval requirement.
-   Expiration time.
-   Audit correlation ID.

Approval must be tied to the exact operation and parameters. If the
operation changes after approval, request approval again.

Support: - Approve once. - Approve a narrowly defined recurring
workflow. - Reject. - Ask for more information. - Pause the mission. -
Revoke future permissions.

Never interpret silence, an unanswered phone call or a failed
notification as approval.

------------------------------------------------------------------------

## 19. Agent Control Center dashboard

A dedicated dashboard should expose NOVA's operation.

### Overview

-   Connected computers.
-   Online, idle, working, blocked and failed agents.
-   Active missions.
-   Pending approvals.
-   CPU, RAM, GPU and disk use.
-   Important alerts.

### Mission management

-   Objective and priority.
-   Assigned agents.
-   Dependencies.
-   Progress and current stage.
-   Results and artifacts.
-   Tests and verification.
-   Errors, retries and approvals.

### Agent details

-   Role and department.
-   Current task and plan.
-   Tools being used.
-   Files created or modified.
-   Recent actions.
-   Collaborating agents.
-   Resource consumption.
-   Logs and errors.

### Controls

-   Pause.
-   Resume.
-   Cancel.
-   Reassign.
-   Approve.
-   Reject.
-   Request explanation.

### Personal assistant view

-   Today's schedule.
-   Upcoming appointments.
-   Tasks and deadlines.
-   Reminders.
-   Travel and location context, if enabled.
-   Approval requests.
-   Communication follow-ups.
-   Training and personal goals.

### Computer-use view

-   Current controlled computer.
-   Screen preview when enabled.
-   Active application.
-   Recent mouse and keyboard actions.
-   Files changed.
-   Pause/stop controls.
-   Approval prompts.

Dashboard data must be permission-filtered. A department or agent should
not automatically see private information unrelated to its task.

------------------------------------------------------------------------

## 20. Multi-computer infrastructure

NOVA should initially support three laptops and a separate main PC, with
future migration to a dedicated homelab.

Each machine receives a lightweight authenticated NOVA Node Agent
responsible for:

-   Secure registration and identity.
-   System and resource monitoring.
-   Task execution within assigned workspaces.
-   Controlled file operations.
-   Reporting results and health.
-   Receiving signed or authenticated task instructions.
-   Enforcing local permission boundaries.

### Known hardware and workload constraints

**Laptop 1 --- Minecraft server** - Ubuntu 26.04.1 LTS. - Intel Core
i7-11800H. - 16 GB DDR4-3200. - NVIDIA RTX 3050 Laptop GPU, 4 GB VRAM. -
512 GB SSD. - Primarily dedicated to Minecraft server workloads. - NOVA
node should remain lightweight and must not compete with Minecraft for
substantial inference resources.

**Laptop 2 --- ThinkPad E595** - Windows. - AMD Ryzen 5 3500U with
Radeon Vega Mobile. - 8 GB RAM. - 256 GB SK hynix SSD. - Potential
future RAM and storage upgrades. - Candidate for development or central
hosting only after comparison with Laptop 3.

**Laptop 3 --- Linux Mint** - 1 TB storage. - CPU, RAM and GPU still
need to be inventoried. - Final role not yet assigned.

**Separate main PC** - A fourth, distinct computer. - Intended for full
NOVA desktop UI control. - Hardware details and operating system still
need to be inventoried.

Do not finalise central-host placement until Laptop 3 and the main PC
are inventoried. Preserve the Minecraft server's priority.

### Resource scheduling

The Resource Manager should evaluate CPU, RAM, GPU memory, disk, current
workload, thermal state and task urgency. It should queue or move work
when a machine is overloaded.

The design must support migration to a dedicated homelab without
rebuilding NOVA.

------------------------------------------------------------------------

## 21. Technical foundation

Initial candidates, to be validated against the actual machines:

-   **Backend:** Python and FastAPI.
-   **Local model runtime:** Ollama behind a model-independent adapter.
-   **Agent workflows:** LangGraph for durable workflows, checkpoints
    and human-in-the-loop steps.
-   **Structured state:** SQLite initially; PostgreSQL when concurrency
    and scale justify it.
-   **Vector retrieval:** add Qdrant or another suitable vector store
    when the knowledge library requires it.
-   **Live updates:** WebSockets.
-   **Background work:** persistent task queue and worker processes.
-   **Version control:** Git branches and worktrees.
-   **Private networking:** Tailscale or another authenticated private
    network.
-   **Voice:** openWakeWord, Whisper and Piper, subject to Dutch/English
    quality and hardware tests.
-   **Computer use:** controlled desktop automation, screen capture and
    application-specific APIs.
-   **Browser automation:** Playwright where appropriate.
-   **Smart home:** Home Assistant, MQTT and ESPHome.
-   **Monitoring:** node-level metrics and structured logs.

Use a model router so small models can handle routine classification and
simple tasks while more capable models are reserved for difficult
reasoning. Some tasks should use deterministic scripts or conventional
software rather than an LLM.

Do not assume the initial laptops can run large models and all agents
simultaneously. Benchmark actual performance before selecting models and
host placement.

------------------------------------------------------------------------

## 22. Security architecture

Security is foundational, not a later feature.

-   Per-agent and per-node identities.
-   Least-privilege permissions.
-   Separate read, write, execute, admin and external-communication
    scopes.
-   Authenticated and encrypted network communication.
-   Secret storage outside source code.
-   Isolated workspaces and containers where appropriate.
-   Audit logs for sensitive actions.
-   Rate limits and spending limits for external services.
-   Backups and tested restoration.
-   Human approval for consequential operations.
-   Revocation of node and provider access.
-   Monitoring for unexpected agent behaviour.
-   No public exposure of internal APIs by default.

A compromised agent must not automatically gain access to every
connected computer or account.

------------------------------------------------------------------------

## 23. Controlled release and recovery

All meaningful software changes should use version control and a release
process.

A release should include:

-   Version and change summary.
-   Build artifacts and hashes.
-   Test and security results.
-   Compatibility information.
-   Backup or migration plan.
-   Deployment approval where required.
-   Health checks.
-   Rollback instructions.

NOVA should detect failed deployments and execute only pre-authorised
recovery actions. Destructive recovery or changes to production data may
require user approval.

------------------------------------------------------------------------

## 24. Implementation roadmap

Build incrementally, validating each stage before adding the next.

1.  **Hardware and network inventory:** inspect all four computers,
    operating systems, resources and network connectivity.
2.  **NOVA Core:** backend, configuration, database, model adapter,
    logging and basic memory.
3.  **Supervisor and Agent Framework:** registry, roles, permissions,
    missions, persistent queue and messaging.
4.  **Autonomy and Approval Engine:** action policies, confidence
    records, approvals and audit history.
5.  **Agent Control Center:** live status, missions, logs, resources and
    controls.
6.  **Multi-Computer Nodes:** authenticated node agents and
    resource-aware scheduling.
7.  **Development and QA Labs:** Git workspaces, builds, tests,
    independent review and artifact storage.
8.  **Minecraft Lab:** isolated temporary servers and mod regression
    testing.
9.  **3D and Simulation Labs:** CAD, mesh validation, slicing and
    reproducible experiments.
10. **Personal Operations:** calendar, tasks, daily planning and
    reminders.
    Personal Knowledge Library and Document Intelligence
11. **Communications:** email, messaging, mobile notifications, SMS and
    calls with approval policies.
12. **Location and Presence:** phone location and calendar-based context
    with privacy controls.
13. **Main PC Computer Use:** screen understanding, mouse/keyboard
    control, verification and stop controls.
    Installed Application Integration and Application Registry.
14. **Adaptive Learning and NOVA's Spine:** preference learning,
    calibrated predictions and accountable behaviour.
15. **Voice and Mobile Experience:** voice interaction and remote
    control.
16. **Home Perception:** cameras, identity and event detection, subject
    to legal and privacy safeguards.
17. **Advanced Departments:** research, architecture, personal training,
    travel, finance administration and other capabilities.
18. **Autonomous Operations:** scheduled and event-driven missions,
    controlled recovery and proactive assistance.
19. **Homelab Expansion:** migrate services and workloads to dedicated
    hardware.

Do not create a large tree of empty modules at the beginning. Implement
one working vertical slice at a time, with tests, documentation and
rollback.

------------------------------------------------------------------------

## 25. First implementation milestone

The first usable NOVA milestone should demonstrate:

1.  A working backend and persistent database.
2.  A local model connection through a replaceable adapter.
3.  A conversation interface with persistent project context.
4.  A supervisor that can create and track a mission.
5.  At least two specialist agents with distinct roles and permissions.
6.  A persistent task queue.
7.  A real tool execution inside a restricted workspace.
8.  An independent verification step.
9.  An approval request for a protected action.
10. A dashboard showing agent status, mission progress, logs and
    results.

Only after this vertical slice works reliably should the system expand
to the other departments and devices.

------------------------------------------------------------------------

## 26. Outstanding decisions and information

These are implementation details to establish when the relevant stage
begins:

-   Laptop 3's exact CPU, RAM and GPU.
-   Main PC operating system and hardware.
-   Preferred calendar and email providers.
-   Preferred messaging/SMS/telephone provider and associated costs.
-   Phone platform and location-sharing method.
-   Camera hardware, placement, household consent and retention
    requirements.
-   Which computer should host the central services after benchmarking.
-   Which actions may be pre-authorised and for how long.
-   Which contacts may receive automated messages or urgent calls.
-   Whether NOVA should have a mobile app, progressive web app or both.

Do not delay the core architecture while waiting for every future
integration decision. Use provider-independent interfaces and add
integrations incrementally.

------------------------------------------------------------------------

## 27. Final design objective

NOVA should be proactive without being uncontrollable, assertive without
being coercive, autonomous without being careless, and capable without
pretending to know what it does not know.

It should plan, delegate, execute, communicate, observe, learn and
improve.

ALWAYS HAVE A KILL SWITCH TO GET NOVA OFFLINE AND OFF AND PAUZE ALL TASKS,
after restart keep pauze unless user restarts it again

**High autonomy. Verifiable results. Clear boundaries. User authority.**
