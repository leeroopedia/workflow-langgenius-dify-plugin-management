"""HTTP client for the Dify Marketplace public API.

The marketplace API is unauthenticated and provides browsing, searching,
and downloading of publicly listed plugins and bundles.
"""

from __future__ import annotations

import logging
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class MarketplaceClient:
    """Client for the Dify Marketplace REST API.

    Args:
        base_url: Marketplace API root (e.g. ``https://marketplace.dify.ai/api/v1``).
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str = "https://marketplace.dify.ai/api/v1",
        timeout: int = 30,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._session = requests.Session()
        retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
        self._session.mount("http://", HTTPAdapter(max_retries=retry))
        self._session.mount("https://", HTTPAdapter(max_retries=retry))

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Send a GET request to the marketplace API."""
        url = self._url(path)
        logger.debug("MARKETPLACE GET %s params=%s", url, params)
        resp = self._session.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        """Send a POST request to the marketplace API."""
        url = self._url(path)
        logger.debug("MARKETPLACE POST %s body=%s", url, json)
        resp = self._session.post(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def __repr__(self) -> str:
        return f"MarketplaceClient(base_url={self.base_url!r})"
