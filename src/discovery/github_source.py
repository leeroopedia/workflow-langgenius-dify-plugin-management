"""Discover and fetch plugin manifests from GitHub repositories.

Mirrors the frontend ``uploadGitHub`` and ``fetchManifest`` API calls
used when a user pastes a GitHub repo URL in the plugin installer.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from src.client.dify_client import DifyClient

logger = logging.getLogger(__name__)


@dataclass
class GitHubPluginRef:
    """Reference to a plugin hosted on GitHub.

    Attributes:
        repo: Repository URL (e.g. ``https://github.com/org/repo``).
        version: Release tag / version string.
        package: Package name within the repository.
    """

    repo: str
    version: str
    package: str


class GitHubSource:
    """Fetch plugin manifests and packages from GitHub repositories.

    Args:
        client: An authenticated :class:`DifyClient`.
    """

    def __init__(self, client: DifyClient) -> None:
        self._client = client

    def upload_from_github(self, ref: GitHubPluginRef) -> dict[str, Any]:
        """Upload a plugin package from a GitHub repository.

        This calls the Dify backend which clones the repo, extracts the
        package at the specified version, and returns a unique identifier
        for subsequent installation.

        Args:
            ref: GitHub plugin reference with repo, version, and package.

        Returns:
            Dict containing ``unique_identifier`` for the uploaded package.
        """
        logger.info("Uploading from GitHub: %s@%s pkg=%s", ref.repo, ref.version, ref.package)
        return self._client.post(
            "/workspaces/current/plugin/upload/github",
            json={
                "repo": ref.repo,
                "version": ref.version,
                "package": ref.package,
            },
        )

    def fetch_manifest(self, unique_identifier: str) -> dict[str, Any]:
        """Fetch the plugin manifest (declaration) by unique identifier.

        Args:
            unique_identifier: Plugin unique identifier returned after upload.

        Returns:
            Plugin declaration/manifest dict describing capabilities and requirements.
        """
        logger.info("Fetching manifest for %s", unique_identifier)
        return self._client.get(
            "/workspaces/current/plugin/fetch-manifest",
            params={"plugin_unique_identifier": unique_identifier},
        )
