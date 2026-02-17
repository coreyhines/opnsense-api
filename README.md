# opn-cli

A suite of CLI tools for managing and querying your OPNsense firewall from the terminal. Built with [Typer](https://typer.tiangolo.com/) and [Rich](https://rich.readthedocs.io/) for beautiful, color-coded output.

## Features

| Command     | Description                              |
| ----------- | ---------------------------------------- |
| `opn arp`   | View ARP (IPv4) and NDP (IPv6) neighbors |
| `opn dhcp`  | Browse and search DHCP leases            |
| `opn log`   | View firewall log entries                |
| `opn gw`    | Check gateway status, RTT, and loss      |
| `opn fw`    | List firewall automation rules           |
| `opn dns`   | Inspect Unbound DNS cache, stats, and host overrides |

Every command supports `--json` for machine-readable output, and most include `--sort`, `--filter`, or `--search` options.

## Prerequisites

- Python 3.10+
- An OPNsense firewall with API access enabled
- An API key/secret pair ([how to create one](https://docs.opnsense.org/development/how-tos/api.html))

## Installation

```bash
# Clone the repo
git clone https://github.com/coreyhines/opnsense-api.git
cd opnsense-api

# Create a virtual environment and install
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# Or with uv (faster)
uv venv .venv
uv pip install -e .
```

## Configuration

Copy the example environment file and fill in your OPNsense API credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```ini
OPNSENSE_URL=https://fw.example.com/api
OPNSENSE_KEY=your_api_key_here
OPNSENSE_SECRET=your_api_secret_here
OPNSENSE_VERIFY_SSL=false
```

The CLI searches for `.env` in the current directory first, then falls back to `~/.config/opnsense-api/.env` for a system-wide default.

## Usage

### ARP / NDP Neighbor Table

```bash
# Show all neighbors (IPv4 + IPv6)
opn arp

# IPv4 only, sorted by hostname
opn arp --ipv4-only --sort hostname

# Filter by substring
opn arp --filter "192.168.1"

# JSON output
opn arp --json
```

### DHCP Leases

```bash
# Show all leases
opn dhcp

# Active leases only, search by hostname
opn dhcp --active-only --search "desktop"

# Sort by expiration
opn dhcp --sort end
```

### Firewall Logs

```bash
# Last 50 entries (default)
opn log

# Last 200 entries, blocked only
opn log --lines 200 --action block

# Filter by interface and source
opn log --interface igb0 --src 10.0.0.5
```

### Gateway Status

```bash
opn gw
opn gw --json
```

### Firewall Rules

```bash
# All automation rules
opn fw

# Enabled only
opn fw --enabled-only
```

### DNS (Unbound)

```bash
# View cache entries
opn dns cache --search "google"

# Resolver statistics
opn dns stats

# Host overrides
opn dns overrides
```

### Standalone Commands

Each command is also available as a standalone binary:

```bash
opn-arp --help
opn-dhcp --help
opn-log --help
opn-gw --help
opn-fw --help
opn-dns --help
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Format
black src/

# Lint
ruff check src/

# Auto-fix lint issues
ruff check --fix src/

# Run tests
pytest
```

## Project Structure

```
opnsense-api/
├── .env.example              # Credential template
├── pyproject.toml             # Package config, deps, entry points
├── README.md
└── src/
    └── opn_cli/
        ├── __init__.py
        ├── __main__.py        # python -m opn_cli
        ├── main.py            # Typer wrapper (opn command)
        ├── config.py          # .env credential loading
        ├── client.py          # API client (pyopnsense + direct REST)
        ├── output.py          # Rich table formatting helpers
        ├── cmd_arp.py         # opn arp
        ├── cmd_dhcp.py        # opn dhcp
        ├── cmd_logs.py        # opn log
        ├── cmd_gw.py          # opn gw
        ├── cmd_fw.py          # opn fw
        └── cmd_dns.py         # opn dns
```

## License

MIT
