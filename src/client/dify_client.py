"""HTTP client for the Dify console API.

Provides low-level HTTP methods (GET, POST, PUT, DELETE) authenticated
with an API key. All plugin management endpoints are workspace-scoped
under ``/workspaces/current/``.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class DifyClient:
    """Authenticated HTTP client for the Dify console REST API.

    Args:
        base_url: Root URL of the Dify console API (e.g. ``http://localhost/console/api``).
        api_key: Bearer token used in the ``Authorization`` header.
        timeout: Default request timeout in seconds.
        max_retries: Number of automatic retries on transient failures.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
        )

        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)

    def _url(self, path: str) -> str:
        """Build a full URL from a relative API path."""
        return f"{self.base_url}/{path.lstrip('/')}"

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Send an authenticated GET request.

        Args:
            path: API endpoint path relative to *base_url*.
            params: Optional query-string parameters.

        Returns:
            Parsed JSON response body.

        Raises:
            requests.HTTPError: On 4xx / 5xx responses.
        """
        url = self._url(path)
        logger.debug("GET %s params=%s", url, params)
        resp = self._session.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        """Send an authenticated POST request with a JSON body.

        Args:
            path: API endpoint path.
            json: Request body serialized as JSON.

        Returns:
            Parsed JSON response body.
        """
        url = self._url(path)
        logger.debug("POST %s body=%s", url, json)
        resp = self._session.post(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def put(self, path: str, json: dict[str, Any] | None = None) -> Any:
        """Send an authenticated PUT request."""
        url = self._url(path)
        logger.debug("PUT %s body=%s", url, json)
        resp = self._session.put(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def delete(self, path: str, json: dict[str, Any] | None = None) -> Any:
        """Send an authenticated DELETE request."""
        url = self._url(path)
        logger.debug("DELETE %s body=%s", url, json)
        resp = self._session.delete(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def upload(self, path: str, file_path: str | Path, field_name: str = "pkg") -> Any:
        """Upload a file via multipart form-data POST.

        Args:
            path: API endpoint path.
            file_path: Local path to the file to upload.
            field_name: Form field name for the file (``pkg`` or ``bundle``).

        Returns:
            Parsed JSON response body.
        """
        file_path = Path(file_path)
        url = self._url(path)
        logger.debug("UPLOAD %s file=%s field=%s", url, file_path, field_name)

        # Remove Content-Type so requests sets multipart boundary automatically
        headers = {k: v for k, v in self._session.headers.items() if k.lower() != "content-type"}
        with open(file_path, "rb") as fh:
            resp = self._session.post(
                url,
                files={field_name: (file_path.name, fh)},
                headers=headers,
                timeout=self.timeout,
            )
        resp.raise_for_status()
        return resp.json()

    def __repr__(self) -> str:
        return f"DifyClient(base_url={self.base_url!r})"
