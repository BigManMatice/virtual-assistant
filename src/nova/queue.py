"""Durable task queue — database-backed, single-leaser per task.

Tasks flow: PENDING -> READY (enqueue) -> LEASED (dequeue) -> RUNNING ->
SUCCEEDED / RETRYABLE_FAILURE / PERMANENT_FAILURE / WAITING_APPROVAL.

A task is leased to a single processor at a time; lease expiry is not
implemented in this Phase 1 slice (simple in-process polling loop).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from nova.models.enums import TaskStatus
from nova.models.task import Task
from nova.services.base import BaseService

logger = logging.getLogger("nova.queue")


class QueueService(BaseService):
    """Durable queue backed by the tasks table."""

    def __init__(self, session: Session | None = None) -> None:
        super().__init__(session)

    def enqueue(self, task: Task) -> None:
        """Mark a PENDING task as READY for processing."""
        if task.status != TaskStatus.PENDING:
            raise ValueError(
                f"Cannot enqueue task {task.id} in status {task.status}"
            )
        task.transition(TaskStatus.READY)
        self.session.add(task)
        self.session.commit()
        logger.info("Enqueued task %s (%s)", task.id, task.title)

    def dequeue(self) -> Task | None:
        """Claim the next READY task, marking it LEASED.

        Returns None when the queue is empty.
        """
        task = (
            self.session.query(Task)
            .filter_by(status=TaskStatus.READY)
            .order_by(Task.created_at.asc())
            .first()
        )
        if task is None:
            return None
        task.transition(TaskStatus.LEASED)
        self.session.add(task)
        self.session.commit()
        logger.info("Leased task %s (%s)", task.id, task.title)
        return task

    def complete(self, task: Task, output: dict[str, Any] | None = None) -> None:
        """Mark a LEASED/RUNNING task as SUCCEEDED and store output."""
        if task.status not in (TaskStatus.LEASED, TaskStatus.RUNNING):
            raise ValueError(
                f"Cannot complete task {task.id} in status {task.status}"
            )
        if task.status == TaskStatus.LEASED:
            task.transition(TaskStatus.RUNNING)
        task.transition(TaskStatus.SUCCEEDED)
        if output is not None:
            task.output_json = output
        self.session.add(task)

        if task.status == TaskStatus.SUCCEEDED:
            child_tasks = (
                self.session.query(Task)
                .filter_by(parent_task_id=task.id, status=TaskStatus.PENDING)
                .all()
            )
            for child_task in child_tasks:
                child_task.transition(TaskStatus.READY)
                self.session.add(child_task)
        self.session.commit()
        logger.info("Completed task %s (%s)", task.id, task.title)

    def fail(
        self,
        task: Task,
        error_code: str,
        retryable: bool = True,
        output: dict[str, Any] | None = None,
    ) -> None:
        """Mark a task as failed. Retryable failures go back to READY."""
        if task.status not in (TaskStatus.LEASED, TaskStatus.RUNNING):
            raise ValueError(
                f"Cannot fail task {task.id} in status {task.status}"
            )
        if task.status == TaskStatus.LEASED:
            task.transition(TaskStatus.RUNNING)
        if retryable:
            task.transition(TaskStatus.RETRYABLE_FAILURE)
            logger.warning(
                "Task %s (%s) failed retryably: %s", task.id, task.title, error_code
            )
        else:
            task.transition(TaskStatus.PERMANENT_FAILURE)
            logger.error(
                "Task %s (%s) failed permanently: %s", task.id, task.title, error_code
            )
        if output is not None:
            task.output_json = output
        self.session.add(task)
        self.session.commit()

    def waiting_approval(self, task: Task) -> None:
        """Mark a task as waiting for approval before it can run."""
        if task.status != TaskStatus.RUNNING:
            raise ValueError(
                f"Cannot set waiting_approval on task {task.id} in status {task.status}"
            )
        task.transition(TaskStatus.WAITING_APPROVAL)
        self.session.add(task)
        self.session.commit()
        logger.info("Task %s (%s) waiting for approval", task.id, task.title)

    def process_once(
        self,
        handler: callable,
    ) -> Task | None:
        """Dequeue one task, run handler(task), then complete or fail it.

        Returns the processed task or None if the queue was empty.
        """
        task = self.dequeue()
        if task is None:
            return None
        try:
            task.transition(TaskStatus.RUNNING)
            self.session.add(task)
            self.session.commit()
            result = handler(task)
            self.complete(task, output=result if isinstance(result, dict) else None)
            return task
        except Exception as exc:  # noqa: BLE001 — record and continue
            logger.exception("Handler failed for task %s", task.id)
            self.fail(task, error_code=type(exc).__name__, retryable=True)
            return task

    def run_polling_loop(
        self,
        handler: Callable[[Task], Any],
        poll_interval_seconds: float = 2.0,
        stop_after_empty: bool = False,
    ) -> None:
        """Continuously poll the queue and process READY tasks.

        Runs until interrupted (Ctrl+C). Each iteration dequeues the next
        READY task, runs handler(task), then commits the result.

        Args:
            handler: Callable that takes a Task and processes it.
            poll_interval_seconds: Seconds to sleep when the queue is empty.
            stop_after_empty: If True, stop after one empty poll (useful for tests).
        """
        logger.info("Starting queue polling loop (interval=%ss)", poll_interval_seconds)
        while True:
            task = self.dequeue()
            if task is None:
                if stop_after_empty:
                    logger.info("Queue empty — stopping polling loop")
                    return
                time.sleep(poll_interval_seconds)
                continue
            try:
                handler(task)
            except Exception:  # noqa: BLE001 — keep polling on handler errors
                logger.exception("Handler failed for task %s", task.id)

