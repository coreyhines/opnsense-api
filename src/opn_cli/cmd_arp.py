"""ARP/NDP table viewer for OPNsense.

Displays IPv4 ARP and IPv6 NDP neighbor tables with sorting,
filtering, and color-coded output. Fetches both tables in parallel
when showing combined results.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any

import typer

from opn_cli.client import get_client
from opn_cli.output import make_table, print_json, print_table, protocol_badge

app = typer.Typer(help="View ARP (IPv4) and NDP (IPv6) neighbor tables.")


class SortField(str, Enum):
    """Available sort fields for ARP/NDP output."""

    hostname = "hostname"
    ip = "ip"
    mac = "mac"
    intf = "intf"


def _normalize_arp(data: Any) -> list[dict[str, str]]:
    """Normalize ARP response to a common format.

    Args:
        data: Raw ARP JSON response (list or dict with rows).

    Returns:
        Normalized entries with protocol field added.
    """
    entries = data if isinstance(data, list) else data.get("rows", [])
    return [
        {
            "protocol": "IPv4",
            "hostname": entry.get("hostname", ""),
            "ip": entry.get("ip", ""),
            "mac": entry.get("mac", ""),
            "intf": entry.get("intf", ""),
            "manufacturer": entry.get("manufacturer", ""),
        }
        for entry in entries
    ]


def _normalize_ndp(data: Any) -> list[dict[str, str]]:
    """Normalize NDP response to a common format.

    Args:
        data: Raw NDP JSON response (list or dict with rows).

    Returns:
        Normalized entries with protocol field added.
    """
    entries = data if isinstance(data, list) else data.get("rows", [])
    return [
        {
            "protocol": "IPv6",
            "hostname": entry.get("hostname", ""),
            "ip": entry.get("ip", ""),
            "mac": entry.get("mac", ""),
            "intf": entry.get("intf", ""),
            "manufacturer": entry.get("manufacturer", ""),
        }
        for entry in entries
    ]


def _filter_entries(entries: list[dict[str, str]], pattern: str) -> list[dict[str, str]]:
    """Filter entries by substring match on any field.

    Args:
        entries: Entries to filter.
        pattern: Case-insensitive substring to match.

    Returns:
        Filtered list of entries.
    """
    pattern_lower = pattern.lower()
    return [e for e in entries if any(pattern_lower in str(v).lower() for v in e.values())]


def _sort_entries(entries: list[dict[str, str]], field: SortField) -> list[dict[str, str]]:
    """Sort entries by the specified field.

    Args:
        entries: Entries to sort.
        field: Field name to sort by.

    Returns:
        Sorted list of entries.
    """
    return sorted(entries, key=lambda e: e.get(field.value, "").lower())


@app.callback(invoke_without_command=True)
def arp(
    ipv4_only: Annotated[
        bool, typer.Option("--ipv4-only", "-4", help="Show only IPv4 ARP entries.")
    ] = False,
    ipv6_only: Annotated[
        bool, typer.Option("--ipv6-only", "-6", help="Show only IPv6 NDP entries.")
    ] = False,
    sort: Annotated[
        SortField,
        typer.Option("--sort", "-s", help="Sort output by field."),
    ] = SortField.ip,
    filter_str: Annotated[
        str | None,
        typer.Option("--filter", "-f", help="Filter by substring match on any field."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display ARP and NDP neighbor tables from OPNsense."""
    client = get_client()
    entries: list[dict[str, str]] = []

    need_arp = not ipv6_only
    need_ndp = not ipv4_only

    if need_arp and need_ndp:
        # Parallel fetch -- single TLS connection, both requests at once
        results = client.get_many(
            {
                "arp": "/diagnostics/interface/getArp",
                "ndp": "/diagnostics/interface/getNdp",
            }
        )
        entries.extend(_normalize_arp(results["arp"]))
        entries.extend(_normalize_ndp(results["ndp"]))
    elif need_arp:
        entries.extend(_normalize_arp(client.get("/diagnostics/interface/getArp")))
    elif need_ndp:
        entries.extend(_normalize_ndp(client.get("/diagnostics/interface/getNdp")))

    if filter_str:
        entries = _filter_entries(entries, filter_str)

    entries = _sort_entries(entries, sort)

    if as_json:
        print_json(entries)
        return

    table = make_table(
        "Neighbor Table",
        [
            ("Proto", "bold"),
            ("Hostname", "white"),
            ("IP Address", "green"),
            ("MAC Address", "yellow"),
            ("Interface", "cyan"),
            ("Manufacturer", "dim"),
        ],
    )

    for entry in entries:
        table.add_row(
            protocol_badge(entry["protocol"]),
            entry["hostname"] or "[dim]--[/]",
            entry["ip"],
            entry["mac"],
            entry["intf"],
            entry["manufacturer"] or "[dim]--[/]",
        )

    print_table(table)
