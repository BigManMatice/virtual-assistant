"""Agent service — logical agents + evaluator for task execution.

Two agent roles are defined for basic NOVA:

* Planner — breaks a mission objective into concrete task steps and creates
  Task records with acceptance criteria.
* Executor — carries out a single task using the model adapter and optional
  sandboxed tools.

An Evaluator reviews executor output against the task's acceptance criteria.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from nova.database import get_session
from nova.llm.adapter import ModelResponse, default_adapter
from nova.models.enums import TaskAttemptOutcome, TaskStatus
from nova.models.task import Task
from nova.services.audit import AuditService
from nova.tools.registry import get as get_tool, list_tools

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

# Tool-call pattern: TOOL_CALL: tool_name: {"arg": "value"}
_TOOL_CALL_RE = re.compile(
    r"TOOL_CALL:\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(\{.*?\})\s*$",
    re.DOTALL,
)


class Evaluator:
    """Judges whether a task result meets its acceptance criteria."""

    def __init__(self, adapter=default_adapter) -> None:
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
        adapter=default_adapter,
    ) -> None:
        self._session = session
        self.adapter = adapter
        self.evaluator = Evaluator(adapter=adapter)
        self.audit = AuditService(session=session)

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = get_session()
        return self._session

    # ------------------------------------------------------------------
    # Planner
    # ------------------------------------------------------------------

    def plan_mission(
        self,
        mission_id: UUID,
        mission_title: str,
        mission_objective: str,
    ) -> list[Task]:
        """Use the planner agent to break a mission objective into Task records.

        Creates one Task per step, links them to the mission, sets acceptance
        criteria, and transitions the mission DRAFT -> PLANNED.
        """
        prompt = (
            "You are the Planner agent. Break the mission objective into a "
            "numbered list of concrete, executable steps. Each step should be "
            "a single action with a clear outcome. For each step, also give a "
            "one-line acceptance criterion.\n\n"
            f'Format each step as:\n'
            f'  1. <step title>\n'
            f'     Objective: <what to accomplish>\n'
            f'     Acceptance: <how to verify it is done>\n\n'
            f"Mission: {mission_title}\n"
            f"Objective: {mission_objective}\n"
        )
        response = self.adapter.generate(
            prompt, system="You are the Planner agent for NOVA."
        )
        plan_text = response.text

        # Parse numbered steps: "1. title\n     Objective: ...\n     Acceptance: ..."
        tasks: list[Task] = []
        step_blocks = re.split(r"\n\s*\d+\.\s+", plan_text)
        for block in step_blocks[1:]:  # skip text before first number
            block = block.strip()
            if not block:
                continue
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if not lines:
                continue
            title = lines[0]
            objective = ""
            acceptance = ""
            for line in lines[1:]:
                if line.lower().startswith("objective:"):
                    objective = line.split(":", 1)[1].strip()
                elif line.lower().startswith("acceptance:"):
                    acceptance = line.split(":", 1)[1].strip()
            if not objective:
                objective = title
            task = Task(
                mission_id=mission_id,
                title=title,
                objective=objective,
                status=TaskStatus.PENDING,
                acceptance_criteria=[acceptance] if acceptance else None,
                timeout_seconds=900,
            )
            self.session.add(task)
            tasks.append(task)

        self.session.commit()
        for t in tasks:
            self.session.refresh(t)

        # Transition mission DRAFT -> PLANNED
        from nova.models.mission import Mission
        from nova.models.enums import MissionStatus

        mission = self.session.query(Mission).filter_by(id=mission_id).first()
        if mission and mission.status == MissionStatus.DRAFT:
            mission.transition(MissionStatus.PLANNED)
            self.session.add(mission)
            self.session.commit()

        # Audit log
        self.audit.log_event(
            mission_id=mission_id,
            actor_type="agent",
            actor_id=PLANNER.agent_id,
            event_type="mission_planned",
            target_type="mission",
            target_id=str(mission_id),
            result="ok",
            metadata_redacted={
                "plan": plan_text[:1000],
                "task_count": len(tasks),
            },
        )

        logger.info(
            "Planned mission %s into %d tasks", mission_id, len(tasks)
        )
        return tasks

    # ------------------------------------------------------------------
    # Executor
    # ------------------------------------------------------------------

    def execute_task(
        self,
        task: Task,
        agent: Agent = EXECUTOR,
    ) -> dict[str, Any]:
        """Execute a single task via the executor agent + model adapter + tools.

        The executor prompt lists available sandboxed tools. If the model asks
        to call a tool (TOOL_CALL: name: {args}), the tool is executed and the
        result is fed back for a final answer.

        Returns a dict with keys: output, model, provider, token_in,
        token_out, cost_eur, latency_ms, passes, reason.
        """
        from nova.models.task_attempt import TaskAttempt
        from datetime import datetime, timezone

        available_tools = "\n".join(
            f"- {name}: {get_tool(name).description}"
            for name in list_tools()
        )

        prompt = (
            f"You are the Executor agent ({agent.name}). Carry out the following "
            "task. You may use the tools listed below.\n\n"
            f"Task: {task.title}\n"
            f"Objective: {task.objective}\n"
        )
        if task.input_json:
            prompt += f"\nInput: {task.input_json}\n"
        prompt += (
            f"\nAvailable tools:\n{available_tools}\n"
            "\nTo use a tool, reply with exactly one line:\n"
            '  TOOL_CALL: tool_name: {"arg": "value"}\n'
            "\nOtherwise, output only the final result of the task, nothing else."
        )

        response = self.adapter.generate(
            prompt, system=f"You are the {agent.role} agent for NOVA."
        )

        tool_result: dict[str, Any] | None = None
        final_text = response.text

        # Check for a tool call request
        m = _TOOL_CALL_RE.search(response.text)
        if m:
            tool_name = m.group(1)
            try:
                args = json.loads(m.group(2))
            except json.JSONDecodeError:
                args = {}

            tool = get_tool(tool_name)
            if tool is None:
                tool_result = {"ok": False, "error": f"unknown tool: {tool_name}"}
            else:
                try:
                    tr = tool.call(args)
                    tool_result = {
                        "ok": tr.ok,
                        "output": tr.output,
                        "error": tr.error,
                    }
                except Exception as exc:  # noqa: BLE001
                    tool_result = {"ok": False, "error": str(exc)}

            # Feed tool result back for final answer
            follow_up = (
                f"Tool '{tool_name}' returned: {json.dumps(tool_result)}\n"
                "Now give the final answer to the task based on the tool result."
            )
            follow_up_resp = self.adapter.generate(
                follow_up,
                system=f"You are the {agent.role} agent for NOVA.",
            )
            final_text = follow_up_resp.text

            # Audit log the tool execution
            self.audit.log_tool_execution(
                task_id=task.id,
                actor_type="agent",
                actor_id=agent.agent_id,
                tool_name=tool_name,
                arguments=args or {},
                ok=bool(tool_result and tool_result.get("ok")),
                output=tool_result.get("output") if tool_result else None,
                error=tool_result.get("error") if tool_result else None,
            )

        # Evaluate against acceptance criteria
        passes, reason = self.evaluator.evaluate(task, final_text)

        # Record a task attempt
        attempt = TaskAttempt(
            task_id=task.id,
            agent_id=agent.agent_id,
            model_id=response.model,
            started_at=datetime.now(timezone.utc),
            ended_at=datetime.now(timezone.utc),
            outcome=TaskAttemptOutcome.SUCCESS if passes else TaskAttemptOutcome.FAILURE,
            error_code=None if passes else "evaluation_failed",
            token_in=response.token_in,
            token_out=response.token_out,
            estimated_cost_eur=response.cost_eur,
            latency_ms=response.latency_ms,
        )
        self.session.add(attempt)
        self.session.commit()

        # Audit log task execution
        self.audit.log_event(
            task_id=task.id,
            mission_id=task.mission_id,
            actor_type="agent",
            actor_id=agent.agent_id,
            event_type="task_executed",
            target_type="task",
            target_id=str(task.id),
            result="ok" if passes else "evaluation_failed",
            metadata_redacted={
                "passes": passes,
                "reason": reason,
                "model": response.model,
                "provider": response.provider,
                "tool_used": tool_name if m else None,
            },
        )

        return {
            "output": final_text,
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
