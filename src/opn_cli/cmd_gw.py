"""Gateway status viewer for OPNsense.

Displays gateway status, latency, and packet loss information
using the pyopnsense GatewayClient.
"""

from __future__ import annotations

from typing import Annotated, Any

import typer

from opn_cli.client import OPNClient
from opn_cli.output import make_table, print_json, print_table, status_style

app = typer.Typer(help="View gateway status.")


def _normalize_gateways(data: Any) -> list[dict[str, str]]:
    """Normalize gateway status data into a consistent list.

    Args:
        data: Raw gateway data from pyopnsense (dict or list).

    Returns:
        List of gateway dictionaries.
    """
    if isinstance(data, dict):
        if "items" in data:
            return (
                list(data["items"].values()) if isinstance(data["items"], dict) else data["items"]
            )
        return list(data.values())
    if isinstance(data, list):
        return data
    return []


@app.callback(invoke_without_command=True)
def gw(
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display gateway status from OPNsense."""
    client = OPNClient()
    raw = client.gateway.status()
    gateways = _normalize_gateways(raw)

    if as_json:
        print_json(gateways)
        return

    table = make_table(
        "Gateway Status",
        [
            ("Name", "white"),
            ("Address", "green"),
            ("Status", "bold"),
            ("RTT", "cyan"),
            ("RTTd", "cyan"),
            ("Loss", "yellow"),
        ],
    )

    for gw_entry in gateways:
        status = gw_entry.get("status_translated", gw_entry.get("status", ""))
        table.add_row(
            gw_entry.get("name", ""),
            gw_entry.get("address", gw_entry.get("gateway", "")),
            status_style(status),
            gw_entry.get("delay", gw_entry.get("rtt", "")),
            gw_entry.get("stddev", ""),
            gw_entry.get("loss", ""),
        )

    print_table(table)
