"""API client wrapper for OPNsense.

All API calls go through a single requests.Session with connection
pooling and keep-alive, avoiding the overhead of pyopnsense creating
separate sessions per client. Supports parallel fetching for commands
that need multiple endpoints.
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import requests
import urllib3
from requests.adapters import HTTPAdapter
from rich.console import Console

from opn_cli.config import OPNsenseConfig, load_config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

err = Console(stderr=True)

_default_client: OPNClient | None = None


def get_client() -> OPNClient:
    """Return a module-level singleton OPNClient.

    Reuses the same Session and TLS connection across calls within
    a single CLI invocation.

    Returns:
        Shared OPNClient instance.
    """
    global _default_client  # noqa: PLW0603
    if _default_client is None:
        _default_client = OPNClient()
    return _default_client


class OPNClient:
    """Unified OPNsense API client.

    Uses a single requests.Session with connection pooling for all
    API calls, and provides a parallel fetch helper for commands
    that query multiple endpoints.
    """

    def __init__(self, config: OPNsenseConfig | None = None) -> None:
        """Initialize the API client.

        Args:
            config: OPNsense connection config. Loaded from .env if None.
        """
        self.config = config or load_config()
        self._session = requests.Session()
        self._session.auth = (self.config.key, self.config.secret)
        self._session.verify = self.config.verify_ssl

        adapter = HTTPAdapter(pool_connections=4, pool_maxsize=4)
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)

    def get(self, endpoint: str, params: dict[str, Any] | None = None) -> Any:
        """Make a GET request to the OPNsense API.

        Args:
            endpoint: API path (e.g. '/diagnostics/interface/getArp').
            params: Optional query parameters.

        Returns:
            Parsed JSON response.

        Raises:
            SystemExit: On connection or API errors.
        """
        url = f"{self.config.url}{endpoint}"
        try:
            resp = self._session.get(url, params=params, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            err.print(
                f"[bold red]Error:[/] Cannot connect to {self.config.url}\n"
                "Check OPNSENSE_URL in your .env file."
            )
            sys.exit(1)
        except requests.exceptions.HTTPError as exc:
            err.print(f"[bold red]API Error:[/] {exc.response.status_code} - {exc}")
            sys.exit(1)
        except requests.exceptions.JSONDecodeError:
            err.print("[bold red]Error:[/] Invalid JSON response from API")
            sys.exit(1)

    def get_many(self, endpoints: dict[str, str]) -> dict[str, Any]:
        """Fetch multiple API endpoints concurrently.

        Uses a thread pool to issue requests in parallel, sharing the
        same underlying Session (and its keep-alive TCP connections).

        Args:
            endpoints: Mapping of label -> API path. Example:
                {"arp": "/diagnostics/interface/getArp",
                 "ndp": "/diagnostics/interface/getNdp"}

        Returns:
            Mapping of label -> parsed JSON response.
        """
        results: dict[str, Any] = {}
        with ThreadPoolExecutor(max_workers=len(endpoints)) as pool:
            futures = {pool.submit(self.get, path): label for label, path in endpoints.items()}
            for future in as_completed(futures):
                label = futures[future]
                results[label] = future.result()
        return results

    def post(self, endpoint: str, data: dict[str, Any] | None = None) -> Any:
        """Make a POST request to the OPNsense API.

        Args:
            endpoint: API path.
            data: Optional JSON body.

        Returns:
            Parsed JSON response.

        Raises:
            SystemExit: On connection or API errors.
        """
        url = f"{self.config.url}{endpoint}"
        try:
            resp = self._session.post(url, json=data or {}, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            err.print(
                f"[bold red]Error:[/] Cannot connect to {self.config.url}\n"
                "Check OPNSENSE_URL in your .env file."
            )
            sys.exit(1)
        except requests.exceptions.HTTPError as exc:
            err.print(f"[bold red]API Error:[/] {exc.response.status_code} - {exc}")
            sys.exit(1)
        except requests.exceptions.JSONDecodeError:
            err.print("[bold red]Error:[/] Invalid JSON response from API")
            sys.exit(1)
