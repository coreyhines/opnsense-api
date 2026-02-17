"""Firewall log viewer for OPNsense.

Queries the firewall log via direct API call and displays entries
with color-coded actions and filtering options.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Any

import typer

from opn_cli.client import get_client

if TYPE_CHECKING:
    from opn_cli.client import OPNClient
from opn_cli.output import make_table, print_json, print_table, status_style

app = typer.Typer(help="View firewall logs.")


def _get_logs(client: OPNClient, limit: int) -> list[dict[str, Any]]:
    """Fetch firewall log entries from the OPNsense API.

    Args:
        client: Configured OPNsense API client.
        limit: Maximum number of log entries to retrieve.

    Returns:
        List of log entry dictionaries.
    """
    data = client.get("/diagnostics/firewall/log", params={"limit": limit})
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("rows", data.get("log", []))
    return []


def _filter_logs(
    logs: list[dict[str, Any]],
    action: str | None,
    interface: str | None,
    src: str | None,
    dst: str | None,
) -> list[dict[str, Any]]:
    """Filter log entries by action, interface, source, or destination.

    Args:
        logs: Log entries to filter.
        action: Filter by action (pass/block).
        interface: Filter by interface name.
        src: Filter by source IP substring.
        dst: Filter by destination IP substring.

    Returns:
        Filtered list of log entries.
    """
    result = logs

    if action:
        action_lower = action.lower()
        result = [log for log in result if log.get("action", "").lower() == action_lower]

    if interface:
        intf_lower = interface.lower()
        result = [
            log
            for log in result
            if intf_lower in log.get("interface", "").lower()
            or intf_lower in log.get("interface_name", "").lower()
        ]

    if src:
        result = [log for log in result if src in log.get("src", log.get("source", ""))]

    if dst:
        result = [log for log in result if dst in log.get("dst", log.get("destination", ""))]

    return result


def _format_endpoint(ip: str, port: str) -> str:
    """Format an IP:port endpoint for display.

    Args:
        ip: IP address.
        port: Port number.

    Returns:
        Formatted endpoint string.
    """
    if port:
        return f"{ip}:{port}"
    return ip


@app.callback(invoke_without_command=True)
def log(
    lines: Annotated[
        int,
        typer.Option("--lines", "-n", help="Number of log lines to retrieve."),
    ] = 50,
    action: Annotated[
        str | None,
        typer.Option("--action", "-a", help="Filter by action (pass, block)."),
    ] = None,
    interface: Annotated[
        str | None,
        typer.Option("--interface", "-i", help="Filter by interface (e.g. em0, igb0)."),
    ] = None,
    src: Annotated[
        str | None,
        typer.Option("--src", help="Filter by source IP."),
    ] = None,
    dst: Annotated[
        str | None,
        typer.Option("--dst", help="Filter by destination IP."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", "-j", help="Output as JSON.")] = False,
) -> None:
    """Display firewall log entries from OPNsense."""
    client = get_client()
    logs = _get_logs(client, lines)
    logs = _filter_logs(logs, action, interface, src, dst)

    if as_json:
        print_json(logs)
        return

    table = make_table(
        f"Firewall Log (last {lines})",
        [
            ("Time", "dim"),
            ("Action", "bold"),
            ("Dir", "white"),
            ("Interface", "cyan"),
            ("Proto", "magenta"),
            ("Source", "green"),
            ("Destination", "yellow"),
            ("Label", "dim"),
        ],
    )

    for entry in logs:
        act = entry.get("action", "")
        src_ip = entry.get("src", entry.get("source", ""))
        src_port = entry.get("srcport", entry.get("src_port", ""))
        dst_ip = entry.get("dst", entry.get("destination", ""))
        dst_port = entry.get("dstport", entry.get("dst_port", ""))

        table.add_row(
            entry.get("__timestamp__", entry.get("timestamp", entry.get("time", ""))),
            status_style(act),
            entry.get("dir", entry.get("direction", "")),
            entry.get("interface_name", entry.get("interface", "")),
            entry.get("protoname", entry.get("proto", entry.get("protocol", ""))),
            _format_endpoint(src_ip, src_port),
            _format_endpoint(dst_ip, dst_port),
            entry.get("label", entry.get("rule", "")) or "[dim]--[/]",
        )

    print_table(table)
