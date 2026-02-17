"""Main entry point for the opn CLI wrapper.

Registers all subcommands so they can be invoked as:
    opn arp, opn dhcp, opn log, opn gw, opn fw, opn dns
"""

from __future__ import annotations

import typer

from opn_cli import __version__

app = typer.Typer(
    name="opn",
    help="CLI tools for OPNsense firewall API.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)


def _version_callback(value: bool) -> None:  # noqa: FBT001
    """Print version and exit.

    Args:
        value: Whether --version flag was passed.
    """
    if value:
        typer.echo(f"opn-cli {__version__}")
        raise typer.Exit


@app.callback()
def main(
    version: bool = typer.Option(  # noqa: ARG001, B008
        False,
        "--version",
        "-V",
        help="Show version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """OPNsense CLI -- manage your firewall from the terminal."""


def _register_commands() -> None:
    """Import and register all subcommand modules."""
    from opn_cli.cmd_arp import app as arp_app
    from opn_cli.cmd_dhcp import app as dhcp_app
    from opn_cli.cmd_dns import app as dns_app
    from opn_cli.cmd_fw import app as fw_app
    from opn_cli.cmd_gw import app as gw_app
    from opn_cli.cmd_logs import app as logs_app

    app.add_typer(arp_app, name="arp", help="View ARP/NDP neighbor tables.")
    app.add_typer(dhcp_app, name="dhcp", help="View DHCP leases.")
    app.add_typer(logs_app, name="log", help="View firewall logs.")
    app.add_typer(gw_app, name="gw", help="View gateway status.")
    app.add_typer(fw_app, name="fw", help="View firewall rules.")
    app.add_typer(dns_app, name="dns", help="View Unbound DNS info.")


_register_commands()
