"""Model adapter — local-first inference with zero-spend guarantee.

Talks to Ollama (http://localhost:11434) by default. Paid providers are
disabled unless NOVA_ALLOW_PAID_PROVIDERS=true. When Ollama is not reachable
(or no model is pulled yet), a deterministic local mock is used so NOVA can be
tested end-to-end without any external service.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from typing import Any

import httpx

from nova.config import settings

logger = logging.getLogger("nova.llm")


@dataclass
class ModelResponse:
    """Result from a model call."""

    text: str
    model: str
    provider: str  # "ollama" | "mock"
    token_in: int = 0
    token_out: int = 0
    cost_eur: float = 0.0
    latency_ms: int = 0


class ModelAdapter:
    """Chat/completion adapter bound to the zero-spend policy.

    Only local models (Ollama) are used by default. If NOVA_ALLOW_PAID_PROVIDERS
    is False (the default), any attempt to route to a paid provider raises.
    """

    def __init__(self, base_url: str | None = None, timeout: float = 300.0) -> None:
        self.base_url = (base_url or settings.nova_default_model_endpoint or "http://localhost:11434").rstrip(
            "/"
        )
        self.timeout = timeout
        self._client: httpx.Client | None = None

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(base_url=self.base_url, timeout=self.timeout)
        return self._client

    def _is_available(self) -> bool:
        """Return True if Ollama is reachable."""
        try:
            resp = self.client.get("/api/tags", timeout=3.0)
            return resp.status_code == 200
        except Exception:
            return False

    def generate(
        self,
        prompt: str,
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.7,
    ) -> ModelResponse:
        """Generate text for a prompt.

        Prefers Ollama. Falls back to a deterministic local mock when Ollama is
        unreachable so NOVA stays functional offline.
        """
        model = model or settings.nova_supervisor_model

        if self._is_available():
            try:
                return self._ollama_generate(prompt, model=model, system=system, temperature=temperature)
            except Exception as exc:  # noqa: BLE001 — fall back to mock on any Ollama error
                logger.warning("Ollama generation failed, falling back to mock: %s", exc)

        return self._mock_generate(
            prompt,
            model=model,
            provider="mock",
            system=system,
        )

    def _ollama_generate(
        self,
        prompt: str,
        model: str,
        system: str | None,
        temperature: float,
    ) -> ModelResponse:
        import time

        start = time.monotonic()
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system
        payload["options"] = {"temperature": temperature}

        resp = self.client.post("/api/generate", json=payload)
        resp.raise_for_status()
        data = resp.json()

        latency_ms = int((time.monotonic() - start) * 1000)
        return ModelResponse(
            text=data.get("response", ""),
            model=model,
            provider="ollama",
            token_in=data.get("prompt_eval_count", 0),
            token_out=data.get("eval_count", 0),
            cost_eur=0.0,  # local inference = zero spend
            latency_ms=latency_ms,
        )

    def _mock_generate(
        self,
        prompt: str,
        model: str,
        provider: str = "mock",
        system: str | None = None,
    ) -> ModelResponse:
        """Deterministic local mock — no external calls, zero spend."""
        # Hash-based pseudo-response so the same prompt always yields the same output.
        digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        snippet = digest[:12]
        dutch = bool(
            system
            and (
                "nederlands" in system.lower()
                or "het nederlands" in system.lower()
            )
        )

        if "approve" in prompt.lower() or "approval" in prompt.lower():
            text = f"[mock-approval] Task looks safe to proceed. (prompt hash {snippet})"
        elif "summar" in prompt.lower():
            text = f"[mock-summary] Summarized the given input. (prompt hash {snippet})"
        elif "plan" in prompt.lower():
            text = f"[mock-plan] Broken the objective into steps. (prompt hash {snippet})"
        elif dutch:
            text = (
                f"[mock-antwoord] Verwerkt: {prompt[:80]}... "
                f"(prompt hash {snippet})"
            )
        else:
            text = f"[mock-response] Processed: {prompt[:80]}... (prompt hash {snippet})"

        return ModelResponse(
            text=text,
            model=model,
            provider=provider,
            token_in=len(prompt.split()),
            token_out=len(text.split()),
            cost_eur=0.0,
            latency_ms=5,
        )


# Module-level singleton so services can import a shared adapter.
default_adapter = ModelAdapter()
