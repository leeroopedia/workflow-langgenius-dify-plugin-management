"""Unit tests for the plugin installer."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.installation.installer import InstallResult, InstallSource, PluginInstaller


class TestPluginInstaller:
    """Tests for PluginInstaller."""

    def setup_method(self) -> None:
        self.mock_client = MagicMock()
        self.installer = PluginInstaller(self.mock_client)

    def test_install_from_marketplace(self) -> None:
        self.mock_client.post.return_value = {"task_id": "t1", "all_installed": False}
        result = self.installer.install_from_marketplace("org/plugin@1.0")
        assert isinstance(result, InstallResult)
        assert result.task_id == "t1"
        assert result.all_installed is False
        self.mock_client.post.assert_called_once()

    def test_install_from_marketplace_sync(self) -> None:
        self.mock_client.post.return_value = {"task_id": "", "all_installed": True}
        result = self.installer.install_from_marketplace("org/plugin@1.0")
        assert result.all_installed is True
        assert result.task_id == ""

    def test_install_from_local(self) -> None:
        self.mock_client.post.return_value = {"task_id": "t2", "all_installed": False}
        result = self.installer.install_from_local("uid-123")
        assert result.task_id == "t2"

    def test_install_source_enum(self) -> None:
        assert InstallSource.MARKETPLACE.value == "marketplace"
        assert InstallSource.GITHUB.value == "github"
        assert InstallSource.LOCAL.value == "local"
