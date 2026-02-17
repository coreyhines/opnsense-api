"""API client wrapper for OPNsense.

Provides both pyopnsense client access and direct REST API calls
for endpoints not covered by pyopnsense.
"""

from __future__ import annotations

import sys
from typing import Any

import requests
import urllib3
from pyopnsense import diagnostics, firewall, routes
from rich.console import Console

from opn_cli.config import OPNsenseConfig, load_config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

err = Console(stderr=True)


class OPNClient:
    """Unified OPNsense API client.

    Provides access to pyopnsense library clients and a fallback
    method for direct REST API calls.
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

    @property
    def interface(self) -> diagnostics.InterfaceClient:
        """Get pyopnsense InterfaceClient for ARP/NDP queries."""
        return diagnostics.InterfaceClient(
            self.config.key,
            self.config.secret,
            self.config.url,
            verify_cert=self.config.verify_ssl,
        )

    @property
    def gateway(self) -> routes.GatewayClient:
        """Get pyopnsense GatewayClient for gateway status."""
        return routes.GatewayClient(
            self.config.key,
            self.config.secret,
            self.config.url,
            verify_cert=self.config.verify_ssl,
        )

    @property
    def firewall(self) -> firewall.FirewallClient:
        """Get pyopnsense FirewallClient for rule management."""
        return firewall.FirewallClient(
            self.config.key,
            self.config.secret,
            self.config.url,
            verify_cert=self.config.verify_ssl,
        )

    def get(self, endpoint: str, params: dict[str, Any] | None = None) -> Any:
        """Make a GET request to the OPNsense API.

        Args:
            endpoint: API path (e.g. '/diagnostics/firewall/log').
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
