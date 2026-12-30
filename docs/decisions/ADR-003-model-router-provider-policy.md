# ADR-003: Model router and provider policy

**Status:** Proposed  
**Date:** 2026-12-30  
**Deciders:** NOVA project

## Context

NOVA must remain useful when every hosted provider is unavailable (non-negotiable rule 12). Model integrations must be provider-neutral (non-negotiable rule 4), with no hidden spend (rule 2) and no quota evasion (rule 3). The technology stack proposes Ollama as the local model runtime, with LiteLLM or a NOVA-owned router for provider routing, fallbacks, and budget controls.

Tier strategy from the implementation spec:
- Tier 0 — Local inference (default): Ollama, llama.cpp, vLLM.
- Tier 1 — Legitimately free hosted options: optional, terms-verified, changeable.
- Tier 2 — Paid hosted providers: disabled by default, explicit budget required, never silent fallback.

## Decision

Use a **model-independent adapter** with a **model router** that:
- Defaults to local inference (Ollama) as Tier 0.
- Routes to Tier 1 free providers only when local is unsuitable and the provider is explicitly enabled.
- Keeps Tier 2 paid providers **disabled by default** (`NOVA_ALLOW_PAID_PROVIDERS=false`, `NOVA_MAX_SPEND_EUR=0`).
- Never silently falls back from free to paid.
- Honours HTTP 429 / quota exhaustion with `Retry-After`, exponential backoff with jitter, and circuit-breaking before routing to another permitted provider or queuing.
- Maintains per-provider and per-key rate/concurrency limits.
- Never exposes provider keys to browser clients, agents, logs, prompts, or Git.

The Model Intelligence Department maintains a provider/model catalogue and runs department-specific evaluation suites (Dutch conversation, code generation, Minecraft/Java debugging, document QA with citations, tool calling, structured output, reasoning, vision, summarisation) using a weighted scorecard: correctness 35%, reliability 15%, latency 15%, memory 15%, privacy 10%, cost 10%. Hard constraints (licence, data residency, tool-call safety, context length, hardware capacity, zero-paid budget) override weighted scores.

## Alternatives considered

1. **Hardcode a single provider (e.g., only Ollama)** — rejected: violates provider-neutrality; no fallback when local model is unavailable or unsuitable.
2. **LiteLLM proxy as the router** — acceptable implementation choice; prototype with NOVA-owned router first, adopt LiteLLM only if its routing/fallback/budget features are needed and vetted.
3. **Multiple provider accounts to multiply free quotas** — rejected: violates no-quota-evasion rule.

## Consequences

- NOVA degrades gracefully (queue, reduce task, ask user) when no model is available rather than spending money unexpectedly.
- Paid provider usage requires explicit configuration and budget; cannot happen by accident.
- Model selection is evidence-based (benchmarks), not based on leaderboard position or vendor claims.
