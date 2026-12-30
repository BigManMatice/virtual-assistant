"""Agent service — logical agents + evaluator for task execution.

Two agent roles are defined for basic NOVA:

* Planner — breaks a mission objective into concrete task steps.
* Executor — carries out a single task using the model adapter and optional tools.

An Evaluator reviews executor output against the task's acceptance criteria.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from nova.approval.service import ApprovalEngine
from nova.database import get_session
from nova.llm.adapter import ModelResponse, default_adapter
from nova.models.enums import TaskStatus
from nova.models.task import Task

logger = logging.getLogger("nova.agent")


class Agent:
    """A logical agent with a name, role, and concurrency limit."""

    def __init__(self, agent_id: str, name: str, role: str, concurrency_limit: int = 1) -> None:
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.concurrency_limit = concurrency_limit

    def __repr__(self) -> str:
        return f"<Agent(id={self.agent_id}, name={self.name}, role={self.role})>"


# Canonical logical agents for basic NOVA.
PLANNER = Agent(agent_id="planner-1", name="Planner", role="planner", concurrency_limit=1)
EXECUTOR = Agent(agent_id="executor-1", name="Executor", role="executor", concurrency_limit=1)


class Evaluator:
    """Judges whether a task result meets its acceptance criteria."""

    def __init__(self, adapter: ModelAdapter = default_adapter) -> None:
        self.adapter = adapter

    def evaluate(
        self,
        task: Task,
        output_text: str,
    ) -> tuple[bool, str]:
        """Return (passes, reason) by comparing output to acceptance criteria."""
        criteria = task.acceptance_criteria or []
        if not criteria:
            return True, "No acceptance criteria defined — accepting output."

        criteria_text = "\n".join(f"- {c}" for c in criteria)
        prompt = (
            "You are an evaluator. Decide whether the task output satisfies ALL "
            "acceptance criteria. Answer with exactly one line: PASS or FAIL, "
            "followed by a one-sentence reason.\n\n"
            f"Task objective: {task.objective}\n"
            f"Acceptance criteria:\n{criteria_text}\n\n"
            f"Task output:\n{output_text}\n"
        )
        response = self.adapter.generate(prompt, system="You are a strict evaluator.")
        text = response.text.strip()
        passes = text.upper().startswith("PASS")
        return passes, text


class AgentService:
    """Orchestrates planning and execution of tasks via agents."""

    def __init__(
        self,
        session: Session | None = None,
        adapter: ModelAdapter = default_adapter,
    ) -> None:
        self._session = session
        self.adapter = adapter
        self.evaluator = Evaluator(adapter=adapter)

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = get_session()
        return self._session

    def plan_mission(
        self,
        mission_title: str,
        mission_objective: str,
    ) -> str:
        """Use the planner agent to break a mission objective into steps."""
        prompt = (
            "You are the Planner agent. Break the mission objective into a "
            "numbered list of concrete, executable steps. Each step should be "
            "a single action with a clear outcome. Keep it short.\n\n"
            f"Mission: {mission_title}\n"
            f"Objective: {mission_objective}\n"
        )
        response = self.adapter.generate(
            prompt, system="You are the Planner agent for NOVA."
        )
        return response.text

    def execute_task(
        self,
        task: Task,
        agent: Agent = EXECUTOR,
    ) -> dict[str, Any]:
        """Execute a single task via the executor agent + model adapter.

        Returns a dict with keys: output, model, provider, token_in,
        token_out, cost_eur, latency_ms, passes, reason.
        """
        prompt = (
            f"You are the Executor agent ({agent.name}). Carry out the following "
            "task. Output only the result of the task, nothing else.\n\n"
            f"Task: {task.title}\n"
            f"Objective: {task.objective}\n"
        )
        if task.input_json:
            prompt += f"\nInput: {task.input_json}\n"

        response = self.adapter.generate(
            prompt, system=f"You are the {agent.role} agent for NOVA."
        )

        passes, reason = self.evaluator.evaluate(task, response.text)

        return {
            "output": response.text,
            "model": response.model,
            "provider": response.provider,
            "token_in": response.token_in,
            "token_out": response.token_out,
            "cost_eur": response.cost_eur,
            "latency_ms": response.latency_ms,
            "passes": passes,
            "reason": reason,
        }

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None
