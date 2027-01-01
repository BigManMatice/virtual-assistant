# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

The primary user is the owner/operator of NOVA. The dashboard is used on a personal or technical workstation to monitor, intervene in, and configure autonomous work across local computers.

## Product Purpose

NOVA is a local-first personal AI operations system. The dashboard is its command centre: it exposes missions, agents, devices, approvals, models, audit history, and system health while giving the user explicit control.

## Positioning

The dashboard makes invisible agent work visible and controllable. Every status, task, approval, and action is traceable to its source rather than presented as unexplained AI output.

## Operating Context

The dashboard runs beside the NOVA FastAPI backend on a private network. It must remain useful for desktop and mobile monitoring, even while full desktop control or remote-node features are not implemented.

## Capabilities and Constraints

- First dashboard phase: overview, live activity, missions, agents, approvals, models, and chat.
- Mission and approval controls must preserve the existing policy and state-machine rules.
- Destructive or security-sensitive actions require explicit approval.
- Emergency stop must halt NOVA work and remain visible.
- Unimplemented device and integration capabilities must not be presented as live.
- The attached dashboard brief is a future roadmap; implement the available vertical slice first.

## Brand Commitments

- NOVA is direct, calm, assertive and privacy-focused.
- No fabricated live hardware data.
- Evidence and audit trails take priority over model confidence.

## Evidence on Hand

- FastAPI backend and SQLite prototype
- Mission, task, approval, artifact and audit database models
- Local Ollama model adapter
- Dutch/English voice chat
- Pasted NOVA dashboard product brief

## Product Principles

1. Scanability before decoration
2. User authority over consequential action
3. Real state and evidence over synthetic claims
4. Consistent, familiar operations UI
5. Responsive monitoring from desktop to mobile
