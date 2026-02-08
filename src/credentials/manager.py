"""Manage plugin authentication credentials.

Plugins may require API keys, OAuth tokens, or other authentication.
This module provides CRUD operations for plugin credentials and supports
the OAuth authorization flow.

Mirrors the frontend hooks in ``use-plugins-auth.ts``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.client.dify_client import DifyClient

logger = logging.getLogger(__name__)


class CredentialType(str, Enum):
    """Authentication type for a plugin credential."""

    API_KEY_HEADER = "api_key_header"
    API_KEY_QUERY = "api_key_query"
    OAUTH = "oauth"
    NONE = "none"


@dataclass
class CredentialSchema:
    """Describes a single field in a plugin's credential form.

    Attributes:
        name: Field identifier.
        label: Human-readable label.
        field_type: Input type (``text``, ``secret``, ``select``, etc.).
        required: Whether the field is mandatory.
        placeholder: Hint text.
    """

    name: str
    label: str
    field_type: str = "text"
    required: bool = True
    placeholder: str = ""


@dataclass
class Credential:
    """An instantiated credential record.

    Attributes:
        credential_id: Server-assigned ID for this credential.
        name: User-assigned display name.
        credential_type: The auth mechanism used.
        values: Key-value pairs of credential fields.
    """

    credential_id: str
    name: str
    credential_type: CredentialType
    values: dict[str, Any] = field(default_factory=dict)


class CredentialManager:
    """CRUD operations for plugin credentials.

    Args:
        client: An authenticated :class:`DifyClient`.
    """

    def __init__(self, client: DifyClient) -> None:
        self._client = client

    def get_credential_info(self, plugin_id: str) -> dict[str, Any]:
        """Fetch credential info and supported types for a plugin.

        Args:
            plugin_id: Installed plugin identifier.

        Returns:
            Dict with ``supported_credential_types``, ``credentials``,
            ``allow_custom_token``, and ``is_oauth_custom_client_enabled``.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/credentials/info"
        logger.info("Fetching credential info for plugin %s", plugin_id)
        return self._client.get(url)

    def get_credential_schema(self, plugin_id: str) -> list[dict[str, Any]]:
        """Fetch the credential form schema for a plugin.

        Args:
            plugin_id: Installed plugin identifier.

        Returns:
            List of form field schema objects describing required credentials.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/credentials/schema"
        logger.info("Fetching credential schema for plugin %s", plugin_id)
        return self._client.get(url)

    def add_credential(
        self,
        plugin_id: str,
        credentials: dict[str, Any],
        credential_type: CredentialType,
        name: str = "",
    ) -> dict[str, Any]:
        """Add a new credential for a plugin.

        Args:
            plugin_id: Installed plugin identifier.
            credentials: Key-value pairs matching the credential schema.
            credential_type: The authentication mechanism.
            name: Optional display name for the credential.

        Returns:
            Server response with the created credential details.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/credentials/add"
        body: dict[str, Any] = {
            "credentials": credentials,
            "type": credential_type.value,
        }
        if name:
            body["name"] = name
        logger.info("Adding credential for plugin %s (type=%s)", plugin_id, credential_type.value)
        return self._client.post(url, json=body)

    def update_credential(
        self,
        plugin_id: str,
        credential_id: str,
        credentials: dict[str, Any] | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Update an existing credential.

        Args:
            plugin_id: Installed plugin identifier.
            credential_id: ID of the credential to update.
            credentials: Updated key-value pairs (optional).
            name: Updated display name (optional).

        Returns:
            Server response.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/credentials/update"
        body: dict[str, Any] = {"credential_id": credential_id}
        if credentials is not None:
            body["credentials"] = credentials
        if name is not None:
            body["name"] = name
        logger.info("Updating credential %s for plugin %s", credential_id, plugin_id)
        return self._client.post(url, json=body)

    def delete_credential(self, plugin_id: str, credential_id: str) -> dict[str, Any]:
        """Delete a credential from a plugin.

        Args:
            plugin_id: Installed plugin identifier.
            credential_id: ID of the credential to delete.

        Returns:
            Server response confirming deletion.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/credentials/delete"
        logger.info("Deleting credential %s from plugin %s", credential_id, plugin_id)
        return self._client.post(url, json={"credential_id": credential_id})

    def set_default_credential(self, plugin_id: str, credential_id: str) -> dict[str, Any]:
        """Set a credential as the default for a plugin.

        Args:
            plugin_id: Installed plugin identifier.
            credential_id: ID of the credential to set as default.

        Returns:
            Server response.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/credentials/default"
        logger.info("Setting default credential %s for plugin %s", credential_id, plugin_id)
        return self._client.post(url, json={"id": credential_id})

    def get_oauth_url(self, plugin_id: str) -> dict[str, Any]:
        """Initiate an OAuth authorization flow for a plugin.

        Args:
            plugin_id: Installed plugin identifier.

        Returns:
            Dict with ``authorization_url``, ``state``, and ``context_id``.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/oauth/url"
        logger.info("Getting OAuth URL for plugin %s", plugin_id)
        return self._client.get(url)

    def configure_oauth_client(
        self,
        plugin_id: str,
        client_params: dict[str, Any],
        enable: bool = True,
    ) -> dict[str, Any]:
        """Set custom OAuth client configuration for a plugin.

        Args:
            plugin_id: Installed plugin identifier.
            client_params: OAuth client parameters (client_id, client_secret, etc.).
            enable: Whether to enable the custom OAuth client.

        Returns:
            Server response.
        """
        url = f"/workspaces/current/plugin/{plugin_id}/oauth/custom-client"
        logger.info("Configuring OAuth client for plugin %s (enable=%s)", plugin_id, enable)
        return self._client.post(
            url,
            json={
                "client_params": client_params,
                "enable_oauth_custom_client": enable,
            },
        )
