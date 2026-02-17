"""Rich output helpers for OPNsense CLI tools.

Provides consistent table formatting, color schemes, and
JSON output support across all commands.
"""

from __future__ import annotations

import json
from typing import Any

from rich.console import Console
from rich.table import Table

console = Console()


def print_json(data: list[dict[str, Any]] | dict[str, Any]) -> None:
    """Print data as formatted JSON to stdout.

    Args:
        data: Data to serialize as JSON.
    """
    console.print_json(json.dumps(data, default=str))


def make_table(title: str, columns: list[tuple[str, str]]) -> Table:
    """Create a consistently styled Rich table.

    Args:
        title: Table title displayed above.
        columns: List of (column_name, style) tuples.

    Returns:
        A configured Rich Table ready for row insertion.
    """
    table = Table(title=title, show_lines=False, pad_edge=True, expand=False)
    for name, style in columns:
        table.add_column(name, style=style, no_wrap=True)
    return table


def print_table(table: Table) -> None:
    """Print a Rich table to the console.

    Args:
        table: Rich Table to display.
    """
    console.print(table)


def status_style(status: str) -> str:
    """Return a Rich markup string for a status value.

    Args:
        status: Status text (e.g. 'online', 'offline', 'enabled').

    Returns:
        Rich-formatted status string.
    """
    status_lower = status.lower()
    if status_lower in ("online", "active", "enabled", "pass", "up"):
        return f"[bold green]{status}[/]"
    if status_lower in ("offline", "inactive", "disabled", "block", "down"):
        return f"[bold red]{status}[/]"
    if status_lower in ("warning", "pending", "expiring"):
        return f"[bold yellow]{status}[/]"
    return status


def protocol_badge(protocol: str) -> str:
    """Return a colored badge for IPv4/IPv6 protocol.

    Args:
        protocol: Protocol name ('IPv4' or 'IPv6').

    Returns:
        Rich-formatted protocol badge.
    """
    if "6" in protocol:
        return "[bold cyan]IPv6[/]"
    return "[bold blue]IPv4[/]"
