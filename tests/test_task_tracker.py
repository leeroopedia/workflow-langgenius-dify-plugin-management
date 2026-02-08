"""Unit tests for the task tracker."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.installation.task_tracker import TaskInfo, TaskStatus, TaskTracker


class TestTaskInfo:
    """Tests for TaskInfo dataclass."""

    def test_terminal_states(self) -> None:
        assert TaskInfo("t", TaskStatus.SUCCESS).is_terminal is True
        assert TaskInfo("t", TaskStatus.FAILED).is_terminal is True
        assert TaskInfo("t", TaskStatus.INSTALLED).is_terminal is True

    def test_non_terminal_states(self) -> None:
        assert TaskInfo("t", TaskStatus.RUNNING).is_terminal is False
        assert TaskInfo("t", TaskStatus.UPLOADING).is_terminal is False
        assert TaskInfo("t", TaskStatus.INSTALLING).is_terminal is False


class TestTaskTracker:
    """Tests for TaskTracker."""

    def setup_method(self) -> None:
        self.mock_client = MagicMock()
        self.tracker = TaskTracker(self.mock_client, poll_interval=0, timeout=1)

    def test_list_tasks(self) -> None:
        self.mock_client.get.return_value = {
            "tasks": [
                {"id": "t1", "status": "success", "plugin_unique_identifier": "p1", "message": "done"},
            ]
        }
        tasks = self.tracker.list_tasks()
        assert len(tasks) == 1
        assert tasks[0].task_id == "t1"
        assert tasks[0].status == TaskStatus.SUCCESS

    def test_get_task_status(self) -> None:
        self.mock_client.get.return_value = {
            "status": "running",
            "plugin_unique_identifier": "p1",
            "message": "",
        }
        info = self.tracker.get_task_status("t1")
        assert info.status == TaskStatus.RUNNING

    def test_clear_all_tasks(self) -> None:
        self.mock_client.post.return_value = {"success": True}
        assert self.tracker.clear_all_tasks() is True
