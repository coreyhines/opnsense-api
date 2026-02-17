"""Firewall rules viewer for OPNsense.

Displays firewall automation rules with status badges via
direct API call to /firewall/filter/searchRule.
"""

from __future__ import annotations

from typing import Annotated, Any

import typer

from opn_cli.client import get_client
from opn_cli.output import make_table, print_json, print_table, status_style

app = typer.Typer(help="View firewall rules.")


def _normalize_rules(data: Any) -> list[dict[str, Any]]:
    """Normalize firewall rules data into a consistent list.

    Args:
        data: Raw rules data from the API (dict or list).

    Returns:
        List of rule dictionaries.
    """
    if isinstance(data, dict):
        if "rows" in data:
            return data["rows"]
        return [
            {"uuid": k, **v} if isinstance(v, dict) else {"uuid": k, "data": v}
            for k, v in data.items()
        ]
    if isinstance(data, list):
        return data
    return []


def _is_enabled(rule: dict[str, Any]) -> bool:
    """Check if a firewall rule is enabled.

    Args:
        rule: Rule dictionary.

    Returns:
        True if the rule is enabled.
    """
    enabled = rule.get("enabled", rule.get("status", ""))
    if isinstance(enabled, bool):
        return enabled
    return str(enabled).lower() in ("1", "true", "enabled", "yes")


@app.callback(invoke_without_command=True)
def fw(
    enabled_only: Annotated[
        bool,
        typer.Option("--enabled-only", "-e", help="Show only enabled rules."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display firewall automation rules from OPNsense."""
    client = get_client()
    raw = client.get("/firewall/filter/searchRule")
    rules = _normalize_rules(raw)

    if enabled_only:
        rules = [r for r in rules if _is_enabled(r)]

    if as_json:
        print_json(rules)
        return

    table = make_table(
        "Firewall Automation Rules",
        [
            ("UUID", "dim"),
            ("Description", "white"),
            ("Status", "bold"),
            ("Action", "cyan"),
            ("Interface", "green"),
            ("Source", "yellow"),
            ("Destination", "yellow"),
        ],
    )

    for rule in rules:
        enabled = _is_enabled(rule)
        status = "enabled" if enabled else "disabled"
        uuid_short = str(rule.get("uuid", ""))[:8]

        table.add_row(
            uuid_short,
            rule.get("description", rule.get("descr", "")) or "[dim]--[/]",
            status_style(status),
            rule.get("action", ""),
            rule.get("interface", ""),
            rule.get("source_net", rule.get("source", "")) or "[dim]any[/]",
            rule.get("destination_net", rule.get("destination", "")) or "[dim]any[/]",
        )

    print_table(table)
