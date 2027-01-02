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
from datetime import UTC
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from nova.config import settings
from nova.llm.adapter import default_adapter
from nova.models.agent import Agent as AgentModel
from nova.models.enums import MissionStatus, TaskAttemptOutcome, TaskStatus
from nova.models.mission import Mission
from nova.models.task import Task
from nova.services.audit import AuditService
from nova.services.base import BaseService
from nova.tools.registry import get as get_tool
from nova.tools.registry import list_tools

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
REVIEWER = Agent(agent_id="reviewer-1", name="Independent Reviewer", role="reviewer", concurrency_limit=1)


class SupervisorTeam:
    """Supervisor orchestration that delegates difficult work to subagents."""

    def __init__(self, adapter=default_adapter) -> None:
        self.adapter = adapter

    @staticmethod
    def is_task_request(message: str) -> bool:
        lowered = message.lower()
        task_markers = (
            "aanmaken", "analyseer", "bouw", "controleer", "maak",
            "plan", "onderzoek", "programme", "refactor", "research",
            "review", "test", "write", "create", "build", "check",
            "implement", "debug", "fix", "analyse",
        )
        return any(marker in lowered for marker in task_markers)

    def answer(
        self,
        message: str,
        language: str,
    ) -> dict[str, str]:
        """Answer directly or use independent subagents for substantive tasks."""
        if not self.is_task_request(message):
            system = (
                "Je bent NOVA. Antwoord in het Nederlands."
                if language == "nl"
                else "You are NOVA. Answer in English."
            )
            response = self.adapter.generate(
                message,
                model=settings.nova_subagent_model,
                system=(
                    system
                    + " Be concise, factual, and distinguish assumptions "
                    "from verified information."
                ),
                temperature=0.3,
            )
            return {
                "response": response.text,
                "model": response.model,
                "provider": response.provider,
            }

        if language == "nl":
            proposal_prompt = (
                "Werk als zelfstandig uitvoerende specialist. Produceer een "
                "concrete aanpak voor deze opdracht:\n\n"
                + message
            )
            review_prompt_template = (
                "Werk als onafhankelijke reviewer. Controleer deze aanpak op "
                "juistheid, risico, ontbrekende verificatie en scope:\n\n{proposal}"
            )
            synthesis_system = (
                "Je bent de NOVA Supervisor. Geef een Nederlandstalige synthese "
                "gebaseerd op het voorstel en de onafhankelijke review."
            )
        else:
            proposal_prompt = (
                "Work as an independent implementation specialist. Produce a "
                "concrete approach for this request:\n\n"
                + message
            )
            review_prompt_template = (
                "Work as an independent reviewer. Check this proposal for "
                "correctness, risk, missing verification and scope:\n\n{proposal}"
            )
            synthesis_system = (
                "You are the NOVA Supervisor. Produce an English synthesis "
                "based on the proposal and independent review."
            )

        proposal = self.adapter.generate(
            proposal_prompt,
            model=settings.nova_subagent_model,
            system="You are a specialist subagent for NOVA.",
            temperature=0.3,
        )
        review = self.adapter.generate(
            review_prompt_template.format(proposal=proposal.text),
            model=settings.nova_subagent_model,
            system="You are an independent reviewer subagent for NOVA.",
            temperature=0.2,
        )
        synthesis = self.adapter.generate(
            (
                f"User request:\n{message}\n\n"
                f"Subagent proposal:\n{proposal.text}\n\n"
                f"Independent review:\n{review.text}"
            ),
            model=settings.nova_supervisor_model,
            system=synthesis_system,
            temperature=0.3,
        )
        return {
            "response": synthesis.text,
            "model": synthesis.model,
            "provider": synthesis.provider,
        }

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


class AgentService(BaseService):
    """Orchestrates planning and execution of tasks via agents."""

    def __init__(
        self,
        session: Session | None = None,
        adapter=default_adapter,
    ) -> None:
        super().__init__(session)
        self.adapter = adapter
        self.evaluator = Evaluator(adapter=adapter)
        self.audit = AuditService(session=session)

    def agent_for_task(self, task: Task) -> Agent:
        """Resolve a persisted or role-based assignment to a logical agent."""
        if task.assigned_agent_id:
            persisted = None
            try:
                persisted = self.session.query(AgentModel).filter_by(
                    id=UUID(task.assigned_agent_id),
                    enabled=True,
                ).first()
            except (ValueError, AttributeError):
                persisted = self.session.query(AgentModel).filter_by(
                    role=str(task.assigned_agent_id).replace("-", "_"),
                    enabled=True,
                ).first()
            if persisted:
                return Agent(
                    agent_id=str(persisted.id),
                    name=persisted.name,
                    role=persisted.role,
                    concurrency_limit=persisted.concurrency_limit,
                )
        return EXECUTOR

    # ------------------------------------------------------------------
    # Planner
    # ------------------------------------------------------------------

    def plan_mission(
        self,
        mission_id: UUID,
        mission_title: str,
        mission_objective: str,
    ) -> list[Task]:
        """Decompose a mission into typed tasks and assign specialist subagents."""
        prompt = (
            "You are NOVA's planning supervisor. Decompose the user's original "
            "request into an executable mission plan for specialist subagents.\n"
            "Use parallel branches only when work is genuinely independent.\n"
            "Assign every task to one role: supervisor, planner, executor, "
            "reviewer, bug_hunter, test_engineer, knowledge_curator, or "
            "resource_manager.\n"
            "Include dependencies with parent_index values based on a zero-based "
            "task index. Return exactly one JSON object and no Markdown.\n"
            "Schema:\n"
            '{"tasks":[{"title":"...","objective":"...","acceptance":"...",'
            '"agent_role":"executor","parent_index":null}]}\n\n'
            f"Mission: {mission_title}\n"
            f"Original user request: {mission_objective}\n"
        )
        response = self.adapter.generate(
            prompt,
            model=settings.nova_supervisor_model,
            system="You are the Planner agent for NOVA. Output only valid JSON.",
            temperature=0.2,
        )
        plan_text = response.text

        plan_items: list[dict[str, Any]] = []
        try:
            start = plan_text.find("{")
            end = plan_text.rfind("}")
            if start >= 0 and end > start:
                decoded = json.loads(plan_text[start : end + 1])
                candidate_items = decoded.get("tasks", [])
                if isinstance(candidate_items, list):
                    plan_items = [
                        item
                        for item in candidate_items
                        if isinstance(item, dict)
                        and str(item.get("title", "")).strip()
                    ]
        except json.JSONDecodeError:
            plan_items = []

        if not plan_items:
            plan_items = [
                {
                    "title": "Clarify requirements",
                    "objective": f"Analyse and define acceptance criteria for: {mission_objective}",
                    "acceptance": "Requirements, constraints and success criteria are explicit.",
                    "agent_role": "planner",
                    "parent_index": None,
                },
                {
                    "title": "Implement solution",
                    "objective": f"Complete the requested work: {mission_objective}",
                    "acceptance": "The implementation satisfies the clarified requirements.",
                    "agent_role": "executor",
                    "parent_index": 0,
                },
                {
                    "title": "Independent review",
                    "objective": "Review the implementation for correctness, risk and missing verification.",
                    "acceptance": "Confirmed findings or no unresolved findings are reported.",
                    "agent_role": "reviewer",
                    "parent_index": 1,
                },
                {
                    "title": "Verify and test",
                    "objective": "Run available tests and verify the implementation.",
                    "acceptance": "Relevant tests run and results are recorded.",
                    "agent_role": "test_engineer",
                    "parent_index": 1,
                },
            ]

        mission = self.session.query(Mission).filter_by(id=mission_id).first()
        root_task = None
        if mission:
            root_task = next(
                (
                    task
                    for task in mission.tasks
                    if task.parent_task_id is None
                ),
                None,
            )

        tasks: list[Task] = []
        created_by_index: dict[int, Task] = {}
        role_cache: dict[str, AgentModel | None] = {}

        for index, item in enumerate(plan_items):
            role = str(item.get("agent_role", "executor")).strip().lower()
            role = role.replace("-", "_").replace(" ", "_")
            if role not in role_cache:
                role_cache[role] = (
                    self.session.query(AgentModel)
                    .filter_by(role=role, enabled=True)
                    .first()
                )
            agent = role_cache[role]

            parent_index = item.get("parent_index")
            parent_task = None
            if isinstance(parent_index, int) and parent_index in created_by_index:
                parent_task = created_by_index[parent_index]
            elif root_task is not None:
                parent_task = root_task

            acceptance = str(item.get("acceptance", "")).strip()
            objective = str(item.get("objective", "")).strip()
            title = str(item.get("title", "")).strip()
            if not objective:
                objective = title

            task = Task(
                mission_id=mission_id,
                parent_task_id=parent_task.id if parent_task else None,
                title=title,
                objective=objective,
                status=TaskStatus.PENDING,
                assigned_agent_id=str(agent.id) if agent else role,
                input_json={
                    "source": "mission_plan",
                    "agent_role": role,
                    "mission_prompt": mission_objective,
                },
                acceptance_criteria=[acceptance] if acceptance else None,
                timeout_seconds=900,
            )
            self.session.add(task)
            self.session.flush()
            created_by_index[index] = task
            tasks.append(task)

        self.session.commit()
        for t in tasks:
            self.session.refresh(t)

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
        from datetime import datetime

        from nova.models.task_attempt import TaskAttempt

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
            started_at=datetime.now(UTC),
            ended_at=datetime.now(UTC),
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

