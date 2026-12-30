# ADR-006: OpenUltron / OpenJarvis as architectural reference only

**Status:** Proposed  
**Date:** 2026-12-30  
**Deciders:** NOVA project

## Context

NOVA needs voice, screen perception, and desktop control capabilities. The OpenUltron / OpenJarvis project (https://github.com/codeWithNitish01/OpenUltron) explores related areas: local model catalog, engines, trace/evaluation, voice, screen perception, desktop interaction.

The NOVA master specification designates Phase 4 for auditing and prototyping OpenUltron/OpenJarvis before any integration.

## Decision

Use OpenUltron / OpenJarvis **as an architectural reference only**. Do **not** copy, import, or vendor any of its code into NOVA.

Specifically:

- Study its component structure, API contracts, and design patterns for inspiration.
- Build NOVA's own implementation from scratch with original code.
- If integration is eventually warranted, prefer a **narrow adapter** to its documented SDK/API over importing internals.
- Treat OpenUltron as an **optional capability provider**, never as NOVA's supervisor or source of truth.
- Main PC control remains a separate NOVA node with user-visible state, scoped permissions, and emergency stop — never installed on Laptop 1 (Minecraft priority).

## Audit requirements (Phase 4)

Before any code is even read for reference:

1. Pin a specific commit hash; do not track unreviewed `main`.
2. Review licence, dependency licences, release history, security policy, open issues.
3. Inspect install scripts and post-install hooks before execution.
4. Review network calls, telemetry, update behaviour, and data destinations.
5. Search for shell execution, privilege escalation, credential access, cookies, clipboard, screen capture, microphone, file-system access.
6. Run static analysis and dependency vulnerability scanning.
7. Test in a disposable VM or OS user with no access to NOVA secrets or production data.
8. Record reusable modules, API contracts, platform limits, and modifications in an ADR.

## Alternatives considered

- **Import OpenUltron internals directly** — rejected: licence risk, unknown code quality, tight coupling, violates "narrow adapter" principle.
- **Use OpenUltron as NOVA's supervisor** — rejected: NOVA's supervisor is its own component; OpenUltron is an optional capability provider.
- **Do not evaluate OpenUltron at all** — rejected: it may contain useful patterns for voice/screen/desktop; worth an audited reference review.

## Consequences

- NOVA's voice, screen perception, and desktop control subsystems are built with original code.
- Any future OpenUltron integration goes through an adapter behind the policy gate.
- Phase 4 must complete the audit before any reference work begins.
