"""Plugin lifecycle management — list, uninstall, permissions, and preferences.

Mirrors the frontend hooks for plugin uninstallation, permission management,
and reference-setting preferences from ``use-plugins.ts`` and ``plugins.ts``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any

from src.client.dify_client import DifyClient

logger = logging.getLogger(__name__)


class PermissionLevel(str, Enum):
    """Who is allowed to perform a workspace-level action."""

    EVERYONE = "everyone"
    ADMIN = "admin"
    NOBODY = "nobody"


@dataclass
class PluginPermissions:
    """Workspace-level plugin permission settings.

    Attributes:
        install_permission: Who can install plugins.
        debug_permission: Who can use plugin debugging.
    """

    install_permission: PermissionLevel = PermissionLevel.EVERYONE
    debug_permission: PermissionLevel = PermissionLevel.ADMIN


@dataclass
class InstalledPlugin:
    """Summary of an installed plugin.

    Attributes:
        plugin_id: Unique installation identifier.
        name: Human-readable plugin name.
        version: Installed version string.
        category: Plugin category (tool, model, agent_strategy, etc.).
        unique_identifier: Global plugin identifier.
    """

    plugin_id: str
    name: str
    version: str
    category: str
    unique_identifier: str


class LifecycleManager:
    """Manage installed plugins, permissions, and workspace preferences.

    Args:
        client: An authenticated :class:`DifyClient`.
    """

    def __init__(self, client: DifyClient) -> None:
        self._client = client

    def list_installed(self, page: int = 1, page_size: int = 100) -> dict[str, Any]:
        """List all installed plugins in the workspace.

        Args:
            page: Page number (1-indexed).
            page_size: Number of plugins per page.

        Returns:
            Dict with ``plugins`` list and ``total`` count.
        """
        logger.info("Listing installed plugins (page=%d, page_size=%d)", page, page_size)
        return self._client.get(
            "/workspaces/current/plugin/list",
            params={"page": page, "page_size": page_size},
        )

    def check_installed(self, plugin_ids: list[str]) -> list[dict[str, Any]]:
        """Check installation status for specific plugin IDs.

        Args:
            plugin_ids: List of plugin IDs to check.

        Returns:
            List of plugin detail objects for installed plugins.
        """
        logger.info("Checking installed status for %d plugins", len(plugin_ids))
        resp = self._client.post(
            "/workspaces/current/plugin/list/installations/ids",
            json={"plugin_ids": plugin_ids},
        )
        return resp.get("plugins", [])

    def get_latest_versions(self, plugin_ids: list[str]) -> dict[str, Any]:
        """Fetch the latest available versions for installed plugins.

        Args:
            plugin_ids: List of installed plugin IDs.

        Returns:
            Dict mapping plugin identifiers to their latest version info.
        """
        logger.info("Fetching latest versions for %d plugins", len(plugin_ids))
        resp = self._client.post(
            "/workspaces/current/plugin/list/latest-versions",
            json={"plugin_ids": plugin_ids},
        )
        return resp.get("versions", {})

    def uninstall(self, plugin_installation_id: str) -> dict[str, Any]:
        """Uninstall a plugin from the workspace.

        Args:
            plugin_installation_id: The installation-specific ID.

        Returns:
            Server response confirming uninstallation.
        """
        logger.info("Uninstalling plugin: %s", plugin_installation_id)
        return self._client.post(
            "/workspaces/current/plugin/uninstall",
            json={"plugin_installation_id": plugin_installation_id},
        )

    def get_permissions(self) -> dict[str, Any]:
        """Fetch current workspace plugin permissions.

        Returns:
            Dict with ``install_permission`` and ``debug_permission`` fields.
        """
        logger.info("Fetching plugin permissions")
        return self._client.get("/workspaces/current/plugin/permission/permissions")

    def update_permissions(self, permissions: PluginPermissions) -> dict[str, Any]:
        """Update workspace-level plugin permissions.

        Args:
            permissions: New permission settings.

        Returns:
            Server response confirming the change.
        """
        logger.info(
            "Updating permissions: install=%s, debug=%s",
            permissions.install_permission.value,
            permissions.debug_permission.value,
        )
        return self._client.post(
            "/workspaces/current/plugin/permission/change",
            json={
                "install_permission": permissions.install_permission.value,
                "debug_permission": permissions.debug_permission.value,
            },
        )

    def get_preferences(self) -> dict[str, Any]:
        """Fetch plugin reference / auto-upgrade preferences.

        Returns:
            Current preference settings dict.
        """
        logger.info("Fetching plugin preferences")
        return self._client.get("/workspaces/current/plugin/preferences/fetch")

    def update_preferences(self, preferences: dict[str, Any]) -> dict[str, Any]:
        """Update plugin reference / auto-upgrade preferences.

        Args:
            preferences: New preference values.

        Returns:
            Server response.
        """
        logger.info("Updating plugin preferences")
        return self._client.post(
            "/workspaces/current/plugin/preferences/change",
            json=preferences,
        )

    def exclude_from_auto_upgrade(self, plugin_id: str) -> dict[str, Any]:
        """Exclude a specific plugin from automatic upgrades.

        Args:
            plugin_id: The plugin to exclude.

        Returns:
            Server response.
        """
        logger.info("Excluding plugin %s from auto-upgrade", plugin_id)
        return self._client.post(
            "/workspaces/current/plugin/preferences/autoupgrade/exclude",
            json={"plugin_id": plugin_id},
        )
