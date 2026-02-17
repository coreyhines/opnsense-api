"""DHCP lease viewer for OPNsense.

Queries the DHCPv4 lease table via direct API call and displays
results with filtering, sorting, and color-coded lease status.
"""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, Annotated, Any

import typer

from opn_cli.client import get_client

if TYPE_CHECKING:
    from opn_cli.client import OPNClient
from opn_cli.output import make_table, print_json, print_table, status_style

app = typer.Typer(help="View DHCP lease information.")


class SortField(str, Enum):
    """Available sort fields for DHCP output."""

    ip = "address"
    hostname = "hostname"
    mac = "mac"
    start = "starts"
    end = "ends"
    status = "state"


def _get_leases(client: OPNClient) -> list[dict[str, Any]]:
    """Fetch DHCP leases from the OPNsense API.

    Args:
        client: Configured OPNsense API client.

    Returns:
        List of lease dictionaries.
    """
    data = client.get("/dhcp/leases4/searchLease")
    if isinstance(data, dict) and "rows" in data:
        return data["rows"]
    if isinstance(data, list):
        return data
    return []


def _lease_status(lease: dict[str, Any]) -> str:
    """Determine display status of a lease.

    Args:
        lease: Lease dictionary from API.

    Returns:
        Human-readable status string.
    """
    state = lease.get("state", "").lower()
    if state == "active":
        return "active"
    if state == "free":
        return "expired"
    if state in ("backup", "expired"):
        return state
    return state or "unknown"


def _filter_leases(leases: list[dict[str, Any]], search: str) -> list[dict[str, Any]]:
    """Filter leases by substring match on key fields.

    Args:
        leases: Leases to filter.
        search: Case-insensitive search term.

    Returns:
        Filtered list of leases.
    """
    term = search.lower()
    return [
        lease
        for lease in leases
        if any(
            term in str(lease.get(field, "")).lower()
            for field in ("address", "hostname", "mac", "if_descr", "descr")
        )
    ]


@app.callback(invoke_without_command=True)
def dhcp(
    search: Annotated[
        str | None,
        typer.Option("--search", "-s", help="Filter by hostname, IP, or MAC."),
    ] = None,
    active_only: Annotated[
        bool,
        typer.Option("--active-only", "-a", help="Show only active leases."),
    ] = False,
    sort: Annotated[
        SortField,
        typer.Option("--sort", "-S", help="Sort output by field."),
    ] = SortField.ip,
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display DHCP leases from OPNsense."""
    client = get_client()
    leases = _get_leases(client)

    if active_only:
        leases = [lease for lease in leases if _lease_status(lease) == "active"]

    if search:
        leases = _filter_leases(leases, search)

    leases.sort(key=lambda e: str(e.get(sort.value, "")).lower())

    if as_json:
        print_json(leases)
        return

    table = make_table(
        "DHCP Leases",
        [
            ("IP Address", "green"),
            ("Hostname", "white"),
            ("MAC Address", "yellow"),
            ("Interface", "cyan"),
            ("Status", "bold"),
            ("Start", "dim"),
            ("End", "dim"),
            ("Description", "dim"),
        ],
    )

    for lease in leases:
        state = _lease_status(lease)
        table.add_row(
            lease.get("address", ""),
            lease.get("hostname", "") or "[dim]--[/]",
            lease.get("mac", ""),
            lease.get("if_descr", lease.get("if", "")),
            status_style(state),
            lease.get("starts", lease.get("start", "")),
            lease.get("ends", lease.get("end", "")),
            lease.get("descr", lease.get("description", "")) or "[dim]--[/]",
        )

    print_table(table)
