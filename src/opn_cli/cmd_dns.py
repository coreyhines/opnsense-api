"""Unbound DNS information viewer for OPNsense.

Provides subcommands for cache inspection, resolver statistics,
and host override management via the Unbound API.
"""

from __future__ import annotations

from typing import Annotated, Any

import typer

from opn_cli.client import get_client
from opn_cli.output import make_table, print_json, print_table

app = typer.Typer(help="View Unbound DNS information.")


@app.command()
def cache(
    search: Annotated[
        str | None,
        typer.Option("--search", "-s", help="Filter cache entries by name."),
    ] = None,
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Max entries to display."),
    ] = 100,
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display Unbound DNS cache contents."""
    client = get_client()
    data = client.get("/unbound/diagnostics/dumpcache")

    entries = _parse_cache(data)

    if search:
        term = search.lower()
        entries = [e for e in entries if term in e.get("name", "").lower()]

    entries = entries[:limit]

    if as_json:
        print_json(entries)
        return

    table = make_table(
        "DNS Cache",
        [
            ("Name", "green"),
            ("Type", "cyan"),
            ("TTL", "yellow"),
            ("Data", "white"),
        ],
    )

    for entry in entries:
        table.add_row(
            entry.get("name", ""),
            entry.get("type", ""),
            entry.get("ttl", ""),
            entry.get("data", ""),
        )

    print_table(table)


@app.command()
def stats(
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display Unbound DNS resolver statistics."""
    client = get_client()
    data = client.get("/unbound/diagnostics/stats")

    if as_json:
        print_json(data)
        return

    if isinstance(data, dict):
        table = make_table(
            "Unbound DNS Statistics",
            [
                ("Metric", "cyan"),
                ("Value", "white"),
            ],
        )
        _flatten_stats(data, table)
        print_table(table)
    else:
        print_json(data)


@app.command()
def overrides(
    search: Annotated[
        str | None,
        typer.Option("--search", "-s", help="Filter overrides by hostname or domain."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display Unbound host overrides."""
    client = get_client()
    data = client.get("/unbound/settings/searchHostOverride")

    entries: list[dict[str, Any]] = []
    if isinstance(data, dict) and "rows" in data:
        entries = data["rows"]
    elif isinstance(data, list):
        entries = data

    if search:
        term = search.lower()
        entries = [
            e
            for e in entries
            if term in str(e.get("hostname", "")).lower()
            or term in str(e.get("domain", "")).lower()
            or term in str(e.get("server", "")).lower()
        ]

    if as_json:
        print_json(entries)
        return

    table = make_table(
        "DNS Host Overrides",
        [
            ("Hostname", "green"),
            ("Domain", "cyan"),
            ("Type", "magenta"),
            ("Server/IP", "yellow"),
            ("Description", "dim"),
        ],
    )

    for entry in entries:
        table.add_row(
            entry.get("hostname", ""),
            entry.get("domain", ""),
            entry.get("rr", entry.get("type", "")),
            entry.get("server", entry.get("ip", "")),
            entry.get("description", entry.get("descr", "")) or "[dim]--[/]",
        )

    print_table(table)


def _parse_cache(data: Any) -> list[dict[str, str]]:
    """Parse cache dump response into structured entries.

    The cache dump can come in various formats depending on the
    OPNsense version. This handles both structured and text responses.

    Args:
        data: Raw cache dump response.

    Returns:
        List of parsed cache entry dictionaries.
    """
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        if "rows" in data:
            return data["rows"]
        entries = []
        for key, val in data.items():
            if isinstance(val, dict):
                entries.append({"name": key, **val})
            elif isinstance(val, str):
                entries.append({"name": key, "data": val})
        return entries

    if isinstance(data, str):
        entries = []
        for line in data.strip().splitlines():
            parts = line.split()
            if len(parts) >= 4:
                entries.append(
                    {
                        "name": parts[0],
                        "ttl": parts[1],
                        "type": parts[2],
                        "data": " ".join(parts[3:]),
                    }
                )
        return entries

    return []


def _flatten_stats(data: dict[str, Any], table: Any, prefix: str = "") -> None:
    """Recursively flatten nested stats dict into table rows.

    Args:
        data: Stats dictionary (possibly nested).
        table: Rich Table to add rows to.
        prefix: Key prefix for nested values.
    """
    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            _flatten_stats(value, table, full_key)
        else:
            table.add_row(full_key, str(value))
