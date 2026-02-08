"""Unit tests for the HTTP client modules."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from src.client.dify_client import DifyClient
from src.client.marketplace_client import MarketplaceClient


class TestDifyClient:
    """Tests for DifyClient."""

    def setup_method(self) -> None:
        self.client = DifyClient(
            base_url="http://localhost/console/api",
            api_key="test-key",
            timeout=5,
            max_retries=0,
        )

    def test_url_building(self) -> None:
        assert self.client._url("/workspaces/current/plugin/list") == (
            "http://localhost/console/api/workspaces/current/plugin/list"
        )

    def test_url_strips_trailing_slash(self) -> None:
        client = DifyClient(base_url="http://example.com/api/", api_key="k")
        assert client.base_url == "http://example.com/api"

    def test_repr(self) -> None:
        assert "DifyClient" in repr(self.client)

    def test_get_sets_auth_header(self) -> None:
        """Verify the Authorization header is set on session creation."""
        client = DifyClient(base_url="http://x", api_key="my-token")
        assert client._session.headers["Authorization"] == "Bearer my-token"


class TestMarketplaceClient:
    """Tests for MarketplaceClient."""

    def test_default_base_url(self) -> None:
        client = MarketplaceClient()
        assert "marketplace.dify.ai" in client.base_url

    def test_repr(self) -> None:
        client = MarketplaceClient(base_url="http://test")
        assert "MarketplaceClient" in repr(client)
