"""Query and configure tool providers exposed by installed plugins.

Once a plugin is installed its tools appear in the Dify workflow editor and
agent configuration.  This module wraps the ``/tool-providers`` and
``/tool-provider/`` API surface.

Mirrors the frontend hooks in ``use-tools.ts`` and the service functions
in ``tools.ts``.
"""

from __future__ import annotations

import logging
from typing import Any

from src.client.dify_client import DifyClient

logger = logging.getLogger(__name__)


class ToolProviderManager:
    """Manage tool providers and their tools within a Dify workspace.

    Args:
        client: An authenticated :class:`DifyClient`.
    """

    def __init__(self, client: DifyClient) -> None:
        self._client = client

    # ---- Provider listing ------------------------------------------------

    def list_providers(self) -> list[dict[str, Any]]:
        """List all tool providers in the current workspace.

        Returns all collection types (built-in, custom API, workflow, MCP).

        Returns:
            List of provider/collection objects.
        """
        logger.info("Listing all tool providers")
        return self._client.get("/workspaces/current/tool-providers")

    def list_builtin_tools(self) -> list[dict[str, Any]]:
        """List all built-in tools (from plugin-supplied providers)."""
        logger.info("Listing built-in tools")
        return self._client.get("/workspaces/current/tools/builtin")

    def list_custom_tools(self) -> list[dict[str, Any]]:
        """List all custom API tools."""
        logger.info("Listing custom API tools")
        return self._client.get("/workspaces/current/tools/api")

    def list_workflow_tools(self) -> list[dict[str, Any]]:
        """List all workflow-as-tool providers."""
        logger.info("Listing workflow tools")
        return self._client.get("/workspaces/current/tools/workflow")

    def list_mcp_tools(self) -> list[dict[str, Any]]:
        """List all MCP (Model Context Protocol) tools."""
        logger.info("Listing MCP tools")
        return self._client.get("/workspaces/current/tools/mcp")

    # ---- Provider details ------------------------------------------------

    def get_provider_detail(self, provider_name: str) -> dict[str, Any]:
        """Fetch details of a specific tool provider.

        Args:
            provider_name: Provider slug (e.g. ``google_search``).

        Returns:
            Provider info including description, icon, and credential requirements.
        """
        logger.info("Fetching provider detail: %s", provider_name)
        return self._client.get(f"/workspaces/current/tool-provider/{provider_name}/info")

    def get_provider_tools(self, provider_name: str) -> list[dict[str, Any]]:
        """List tools offered by a specific built-in provider.

        Args:
            provider_name: Provider slug.

        Returns:
            List of tool objects with name, description, and parameters.
        """
        logger.info("Fetching tools for provider: %s", provider_name)
        return self._client.get(
            f"/workspaces/current/tool-provider/builtin/{provider_name}/tools"
        )

    # ---- Provider credentials --------------------------------------------

    def get_credential_schema(self, provider_name: str) -> list[dict[str, Any]]:
        """Fetch the credential schema for a built-in tool provider.

        Args:
            provider_name: Provider slug.

        Returns:
            List of credential field schemas.
        """
        logger.info("Fetching credential schema for provider: %s", provider_name)
        return self._client.get(
            f"/workspaces/current/tool-provider/builtin/{provider_name}/credentials_schema"
        )

    def update_credentials(
        self, provider_name: str, credentials: dict[str, Any]
    ) -> dict[str, Any]:
        """Set or update credentials for a built-in tool provider.

        Args:
            provider_name: Provider slug.
            credentials: Key-value credential data matching the schema.

        Returns:
            Server response confirming the update.
        """
        logger.info("Updating credentials for provider: %s", provider_name)
        return self._client.post(
            f"/workspaces/current/tool-provider/builtin/{provider_name}/update",
            json={"credentials": credentials},
        )

    def remove_credentials(self, provider_name: str) -> dict[str, Any]:
        """Remove all credentials from a built-in tool provider.

        Args:
            provider_name: Provider slug.

        Returns:
            Server response confirming deletion.
        """
        logger.info("Removing credentials for provider: %s", provider_name)
        return self._client.post(
            f"/workspaces/current/tool-provider/builtin/{provider_name}/delete",
            json={},
        )

    # ---- MCP servers -----------------------------------------------------

    def create_mcp_server(
        self,
        name: str,
        server_url: str,
        icon: str = "",
        icon_type: str = "emoji",
        icon_background: str | None = None,
        timeout: int | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Register a new MCP server as a tool provider.

        Args:
            name: Display name for the MCP server.
            server_url: The MCP server endpoint URL.
            icon: Icon identifier or emoji.
            icon_type: Icon type (``emoji`` or ``image``).
            icon_background: Background colour for the icon.
            timeout: Connection timeout in seconds.
            headers: Extra HTTP headers to send with MCP requests.

        Returns:
            Created MCP provider object.
        """
        body: dict[str, Any] = {
            "name": name,
            "server_url": server_url,
            "icon": icon,
            "icon_type": icon_type,
        }
        if icon_background:
            body["icon_background"] = icon_background
        if timeout is not None:
            body["timeout"] = timeout
        if headers:
            body["headers"] = headers
        logger.info("Creating MCP server: %s at %s", name, server_url)
        return self._client.post("workspaces/current/tool-provider/mcp", json=body)

    def delete_mcp_server(self, provider_id: str) -> dict[str, Any]:
        """Remove an MCP server from the workspace.

        Args:
            provider_id: MCP provider ID.

        Returns:
            Server response.
        """
        logger.info("Deleting MCP server: %s", provider_id)
        return self._client.delete(
            "workspaces/current/tool-provider/mcp",
            json={"provider_id": provider_id},
        )
