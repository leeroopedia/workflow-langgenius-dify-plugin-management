"""Browse and search the Dify plugin marketplace.

Mirrors the frontend ``useMarketplaceCollectionsAndPlugins`` and
``useMutationPluginsFromMarketplace`` hooks.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from src.client.marketplace_client import MarketplaceClient

logger = logging.getLogger(__name__)


@dataclass
class PluginSummary:
    """Lightweight representation of a marketplace plugin listing."""

    name: str
    org: str
    version: str
    category: str
    description: str
    icon: str = ""
    unique_identifier: str = ""

    def __repr__(self) -> str:
        return f"PluginSummary({self.org}/{self.name}@{self.version})"


@dataclass
class SearchParams:
    """Parameters for an advanced marketplace search."""

    query: str = ""
    category: str = "all"
    sort_by: str = "created_at"
    sort_order: str = "desc"
    tags: list[str] = field(default_factory=list)
    page: int = 1
    page_size: int = 40
    plugin_type: str = "plugin"  # "plugin" or "bundle"
    exclude: list[str] = field(default_factory=list)


class MarketplaceDiscovery:
    """Discover plugins from the Dify marketplace.

    Args:
        client: An initialized :class:`MarketplaceClient`.
    """

    def __init__(self, client: MarketplaceClient) -> None:
        self._client = client

    def list_collections(self) -> list[dict[str, Any]]:
        """Fetch all marketplace plugin collections.

        Returns:
            List of collection objects with ``name``, ``plugins``, etc.
        """
        logger.info("Fetching marketplace collections")
        resp = self._client.get("/collections")
        return resp.get("data", {}).get("collections", [])

    def list_collection_plugins(self, collection_name: str, limit: int = 15) -> list[dict[str, Any]]:
        """Fetch plugins belonging to a specific collection.

        Args:
            collection_name: Slug of the collection (e.g. ``__recommended-plugins-tools``).
            limit: Maximum number of plugins to return.

        Returns:
            List of plugin objects from the collection.
        """
        logger.info("Fetching plugins from collection %s (limit=%d)", collection_name, limit)
        resp = self._client.post(
            f"/collections/{collection_name}/plugins",
            json={"limit": limit},
        )
        return resp.get("data", {}).get("plugins", [])

    def search(self, params: SearchParams) -> dict[str, Any]:
        """Run an advanced search against the marketplace.

        Args:
            params: Search parameters including query, category, and pagination.

        Returns:
            Raw response dict with ``plugins`` list and pagination metadata.
        """
        endpoint = "bundles" if params.plugin_type == "bundle" else "plugins"
        body: dict[str, Any] = {
            "page": params.page,
            "page_size": params.page_size,
            "query": params.query,
            "sort_by": params.sort_by,
            "sort_order": params.sort_order,
            "category": "" if params.category == "all" else params.category,
            "tags": params.tags,
            "exclude": params.exclude,
            "type": params.plugin_type,
        }
        logger.info("Searching marketplace: query=%r category=%s", params.query, params.category)
        resp = self._client.post(f"/{endpoint}/search/advanced", json=body)
        return resp.get("data", {})

    def get_plugin_info(self, org: str, name: str) -> dict[str, Any]:
        """Fetch full details for a single marketplace plugin.

        Args:
            org: Organization or author name.
            name: Plugin name.

        Returns:
            Plugin info dict with ``plugin`` and ``version`` keys.
        """
        logger.info("Fetching plugin info: %s/%s", org, name)
        resp = self._client.get(f"/plugins/{org}/{name}")
        return resp.get("data", {})

    def get_bundle_info(self, org: str, name: str, version: str) -> dict[str, Any]:
        """Fetch bundle details including dependencies.

        Args:
            org: Organization name.
            name: Bundle name.
            version: Specific bundle version.

        Returns:
            Bundle info with nested ``dependencies`` list.
        """
        logger.info("Fetching bundle info: %s/%s@%s", org, name, version)
        resp = self._client.get(f"/bundles/{org}/{name}/{version}")
        return resp.get("data", {})
