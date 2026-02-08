"""Unit tests for the lifecycle manager."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.lifecycle.manager import LifecycleManager, PermissionLevel, PluginPermissions


class TestLifecycleManager:
    """Tests for LifecycleManager."""

    def setup_method(self) -> None:
        self.mock_client = MagicMock()
        self.mgr = LifecycleManager(self.mock_client)

    def test_list_installed(self) -> None:
        self.mock_client.get.return_value = {"plugins": [{"plugin_id": "p1"}], "total": 1}
        resp = self.mgr.list_installed()
        assert resp["total"] == 1

    def test_uninstall(self) -> None:
        self.mock_client.post.return_value = {"success": True}
        resp = self.mgr.uninstall("install-id-1")
        self.mock_client.post.assert_called_once_with(
            "/workspaces/current/plugin/uninstall",
            json={"plugin_installation_id": "install-id-1"},
        )

    def test_update_permissions(self) -> None:
        self.mock_client.post.return_value = {}
        perms = PluginPermissions(
            install_permission=PermissionLevel.ADMIN,
            debug_permission=PermissionLevel.NOBODY,
        )
        self.mgr.update_permissions(perms)
        self.mock_client.post.assert_called_once_with(
            "/workspaces/current/plugin/permission/change",
            json={"install_permission": "admin", "debug_permission": "nobody"},
        )
