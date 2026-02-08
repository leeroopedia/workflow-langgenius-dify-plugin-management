"""Plugin installation — install from marketplace, GitHub, or local files."""

from src.installation.installer import PluginInstaller
from src.installation.task_tracker import TaskTracker

__all__ = ["PluginInstaller", "TaskTracker"]
