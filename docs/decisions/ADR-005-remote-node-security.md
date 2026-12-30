# ADR-005: Remote node security — per-node identity, least privilege, authenticated transport

**Status:** Proposed  
**Date:** 2026-12-30  
**Deciders:** NOVA project

## Context

NOVA runs on multiple computers (Laptop 1, 2, 3, main PC) plus future homelab. Each machine receives a lightweight authenticated NOVA Node Agent. Security is foundational, not a later feature (non-negotiable rule 8). A compromised agent must not automatically gain access to every connected computer or account.

## Decision

Remote node security is built on:

1. **Per-node identity** — secure enrolment with revocable device credentials; each node has its own identity, not shared credentials.
2. **Mutual authentication and TLS** — encrypted transport between nodes and central API; no public exposure of internal APIs by default (Tailscale private network).
3. **Least privilege per node** — each node receives only the permissions needed for its current task; separate read, write, execute, admin, and external-communication scopes.
4. **Node-side enforcement** — node agents enforce local permissions even if the central controller is compromised; nodes never receive global database or provider master credentials.
5. **Task leases and heartbeats** — disconnected nodes do not leave missions permanently stuck; work stops on cancellation, policy revocation, or lease expiry.
6. **Node revocation** — if a device is lost or compromised, its credentials are revoked.

Laptop 1-specific rule: NOVA node must remain lightweight and must not compete with Minecraft for substantial inference resources. No desktop-control permissions on Laptop 1.

## Alternatives considered

1. **Shared credentials across all nodes** — rejected: a compromised node compromises everything; violates least privilege.
2. **No encryption / public API exposure** — rejected: violates security baseline; internal APIs must not be publicly exposed by default.
3. **Per-node identity with mutual TLS + Tailscale** — selected: matches security baseline and multi-computer infrastructure requirements.

## Consequences

- Node enrolment requires explicit device registration and identity provisioning.
- Revocation is possible per device without affecting other nodes.
- Central controller compromise does not automatically compromise all nodes.
- Laptop 1's Minecraft workloads are protected by resource caps and lightweight node scope.
