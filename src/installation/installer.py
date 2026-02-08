"""Install plugins from the marketplace, GitHub, or local package files.

Mirrors the frontend install mutations:
- ``installPackageFromMarketPlace``  -> POST /plugin/install/marketplace
- ``installPackageFromGitHub``       -> POST /plugin/install/github
- ``installPackageFromLocal``        -> POST /plugin/install/pkg
- ``uploadFile``                     -> POST /plugin/upload/pkg  (multipart)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from src.client.dify_client import DifyClient
from src.discovery.github_source import GitHubPluginRef

logger = logging.getLogger(__name__)


class InstallSource(str, Enum):
    """Supported plugin installation sources."""

    MARKETPLACE = "marketplace"
    GITHUB = "github"
    LOCAL = "local"
    BUNDLE = "bundle"


@dataclass
class InstallResult:
    """Result returned immediately after initiating an installation.

    Attributes:
        task_id: Async task identifier for polling progress (empty if ``all_installed`` is True).
        all_installed: Whether the installation completed synchronously.
    """

    task_id: str
    all_installed: bool


class PluginInstaller:
    """Install plugins through different channels.

    Args:
        client: An authenticated :class:`DifyClient`.
    """

    def __init__(self, client: DifyClient) -> None:
        self._client = client

    def install_from_marketplace(self, unique_identifier: str) -> InstallResult:
        """Install a plugin from the official marketplace.

        Args:
            unique_identifier: Plugin unique identifier from the marketplace listing.

        Returns:
            An :class:`InstallResult` with the installation task ID.
        """
        logger.info("Installing from marketplace: %s", unique_identifier)
        resp = self._client.post(
            "/workspaces/current/plugin/install/marketplace",
            json={"plugin_unique_identifiers": [unique_identifier]},
        )
        return InstallResult(
            task_id=resp.get("task_id", ""),
            all_installed=resp.get("all_installed", False),
        )

    def install_from_github(self, ref: GitHubPluginRef, unique_identifier: str) -> InstallResult:
        """Install a plugin from a GitHub repository.

        The plugin must first be uploaded via :meth:`GitHubSource.upload_from_github`
        to obtain the ``unique_identifier``.

        Args:
            ref: GitHub plugin reference with repo URL, version, and package.
            unique_identifier: Identifier returned from the upload step.

        Returns:
            An :class:`InstallResult` with the installation task ID.
        """
        logger.info("Installing from GitHub: %s@%s", ref.repo, ref.version)
        resp = self._client.post(
            "/workspaces/current/plugin/install/github",
            json={
                "repo": ref.repo,
                "version": ref.version,
                "package": ref.package,
                "plugin_unique_identifier": unique_identifier,
            },
        )
        return InstallResult(
            task_id=resp.get("task_id", ""),
            all_installed=resp.get("all_installed", False),
        )

    def install_from_local(self, unique_identifier: str) -> InstallResult:
        """Install a previously uploaded local plugin package.

        Args:
            unique_identifier: Identifier returned from the file upload step.

        Returns:
            An :class:`InstallResult`.
        """
        logger.info("Installing local package: %s", unique_identifier)
        resp = self._client.post(
            "/workspaces/current/plugin/install/pkg",
            json={"plugin_unique_identifiers": [unique_identifier]},
        )
        return InstallResult(
            task_id=resp.get("task_id", ""),
            all_installed=resp.get("all_installed", False),
        )

    def upload_local_package(self, file_path: str | Path, is_bundle: bool = False) -> dict[str, Any]:
        """Upload a local ``.difypkg`` or bundle file.

        Args:
            file_path: Path to the package file on disk.
            is_bundle: Set to ``True`` if the file is a bundle (multiple plugins).

        Returns:
            Response dict containing the ``unique_identifier`` for subsequent install.
        """
        field_name = "bundle" if is_bundle else "pkg"
        endpoint = f"/workspaces/current/plugin/upload/{field_name}"
        logger.info("Uploading local file: %s (bundle=%s)", file_path, is_bundle)
        return self._client.upload(endpoint, file_path, field_name=field_name)

    def upgrade_from_marketplace(
        self, original_identifier: str, new_identifier: str
    ) -> InstallResult:
        """Upgrade an installed plugin to a newer marketplace version.

        Args:
            original_identifier: Currently installed plugin identifier.
            new_identifier: Target version plugin identifier.

        Returns:
            An :class:`InstallResult` for the upgrade task.
        """
        logger.info("Upgrading marketplace plugin: %s -> %s", original_identifier, new_identifier)
        resp = self._client.post(
            "/workspaces/current/plugin/upgrade/marketplace",
            json={
                "original_plugin_unique_identifier": original_identifier,
                "new_plugin_unique_identifier": new_identifier,
            },
        )
        return InstallResult(
            task_id=resp.get("task_id", ""),
            all_installed=resp.get("all_installed", False),
        )

    def upgrade_from_github(
        self,
        ref: GitHubPluginRef,
        original_identifier: str,
        new_identifier: str,
    ) -> InstallResult:
        """Upgrade a plugin from a new GitHub release.

        Args:
            ref: GitHub plugin reference for the new version.
            original_identifier: Currently installed identifier.
            new_identifier: New version identifier.

        Returns:
            An :class:`InstallResult` for the upgrade task.
        """
        logger.info("Upgrading GitHub plugin: %s -> %s", original_identifier, new_identifier)
        resp = self._client.post(
            "/workspaces/current/plugin/upgrade/github",
            json={
                "repo": ref.repo,
                "version": ref.version,
                "package": ref.package,
                "original_plugin_unique_identifier": original_identifier,
                "new_plugin_unique_identifier": new_identifier,
            },
        )
        return InstallResult(
            task_id=resp.get("task_id", ""),
            all_installed=resp.get("all_installed", False),
        )
