"""ARP/NDP table viewer for OPNsense.

Displays IPv4 ARP and IPv6 NDP neighbor tables with sorting,
filtering, and color-coded output.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated

import typer

from opn_cli.client import OPNClient
from opn_cli.output import make_table, print_json, print_table, protocol_badge

app = typer.Typer(help="View ARP (IPv4) and NDP (IPv6) neighbor tables.")


class SortField(str, Enum):
    """Available sort fields for ARP/NDP output."""

    hostname = "hostname"
    ip = "ip"
    mac = "mac"
    intf = "intf"


def _normalize_arp(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    """Normalize ARP entries to a common format.

    Args:
        entries: Raw ARP entries from pyopnsense.

    Returns:
        Normalized entries with protocol field added.
    """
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


def _normalize_ndp(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    """Normalize NDP entries to a common format.

    Args:
        entries: Raw NDP entries from pyopnsense.

    Returns:
        Normalized entries with protocol field added.
    """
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
    client = OPNClient()
    entries: list[dict[str, str]] = []

    if not ipv6_only:
        arp_data = client.interface.get_arp()
        entries.extend(_normalize_arp(arp_data))

    if not ipv4_only:
        ndp_data = client.interface.get_ndp()
        entries.extend(_normalize_ndp(ndp_data))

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
