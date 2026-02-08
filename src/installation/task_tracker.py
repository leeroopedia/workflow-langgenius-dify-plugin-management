"""Track asynchronous plugin installation tasks.

Dify installs plugins asynchronously.  After initiating an installation the
backend returns a ``task_id`` which can be polled until the task reaches a
terminal state (``success`` or ``failed``).

Mirrors the frontend ``usePluginTaskList`` polling hook.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any

from src.client.dify_client import DifyClient

logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    """Possible states of a plugin installation task."""

    UPLOADING = "uploading"
    READY_TO_INSTALL = "readyToInstall"
    INSTALLING = "installing"
    INSTALLED = "installed"
    SUCCESS = "success"
    FAILED = "failed"
    RUNNING = "running"


@dataclass
class TaskInfo:
    """Snapshot of a single installation task.

    Attributes:
        task_id: Unique task identifier.
        status: Current task status.
        plugin_unique_identifier: Identifier of the plugin being installed.
        message: Human-readable status message or error detail.
    """

    task_id: str
    status: TaskStatus
    plugin_unique_identifier: str = ""
    message: str = ""

    @property
    def is_terminal(self) -> bool:
        """Return ``True`` when the task has reached a final state."""
        return self.status in (TaskStatus.SUCCESS, TaskStatus.FAILED, TaskStatus.INSTALLED)


class TaskTracker:
    """Poll and track plugin installation task progress.

    Args:
        client: An authenticated :class:`DifyClient`.
        poll_interval: Seconds between status polls.
        timeout: Maximum seconds to wait before giving up.
    """

    def __init__(
        self,
        client: DifyClient,
        poll_interval: int = 5,
        timeout: int = 300,
    ) -> None:
        self._client = client
        self.poll_interval = poll_interval
        self.timeout = timeout

    def list_tasks(self, page: int = 1, page_size: int = 100) -> list[TaskInfo]:
        """Fetch the current list of plugin tasks.

        Args:
            page: Page number (1-indexed).
            page_size: Number of tasks per page.

        Returns:
            List of :class:`TaskInfo` objects.
        """
        resp = self._client.get(
            "/workspaces/current/plugin/tasks",
            params={"page": page, "page_size": page_size},
        )
        tasks: list[TaskInfo] = []
        for raw in resp.get("tasks", []):
            tasks.append(
                TaskInfo(
                    task_id=raw.get("id", ""),
                    status=TaskStatus(raw.get("status", "running")),
                    plugin_unique_identifier=raw.get("plugin_unique_identifier", ""),
                    message=raw.get("message", ""),
                )
            )
        return tasks

    def get_task_status(self, task_id: str) -> TaskInfo:
        """Fetch the status of a single task.

        Args:
            task_id: The task identifier returned at installation time.

        Returns:
            A :class:`TaskInfo` for the requested task.
        """
        resp = self._client.get(f"/workspaces/current/plugin/tasks/{task_id}")
        return TaskInfo(
            task_id=task_id,
            status=TaskStatus(resp.get("status", "running")),
            plugin_unique_identifier=resp.get("plugin_unique_identifier", ""),
            message=resp.get("message", ""),
        )

    def wait_for_completion(self, task_id: str) -> TaskInfo:
        """Block until the given task reaches a terminal state.

        Polls the task status at ``poll_interval`` intervals, up to
        ``timeout`` seconds.

        Args:
            task_id: Task to wait on.

        Returns:
            Final :class:`TaskInfo`.

        Raises:
            TimeoutError: If the task does not complete within ``timeout`` seconds.
        """
        logger.info("Waiting for task %s (timeout=%ds)", task_id, self.timeout)
        start = time.monotonic()
        while True:
            info = self.get_task_status(task_id)
            logger.info("Task %s status: %s", task_id, info.status.value)
            if info.is_terminal:
                return info
            elapsed = time.monotonic() - start
            if elapsed >= self.timeout:
                raise TimeoutError(
                    f"Task {task_id} did not complete within {self.timeout}s "
                    f"(last status: {info.status.value})"
                )
            time.sleep(self.poll_interval)

    def clear_task(self, task_id: str, plugin_id: str) -> bool:
        """Remove a completed task from the task list.

        Args:
            task_id: The task to clear.
            plugin_id: The plugin associated with the task.

        Returns:
            ``True`` if the task was cleared successfully.
        """
        resp = self._client.post(
            f"/workspaces/current/plugin/tasks/{task_id}/delete/{plugin_id}",
        )
        return resp.get("success", False)

    def clear_all_tasks(self) -> bool:
        """Remove all completed tasks from the task list."""
        resp = self._client.post("/workspaces/current/plugin/tasks/delete_all")
        return resp.get("success", False)
