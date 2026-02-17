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
# Show all neighbors (IPv4 + IPv6, fetched in parallel)
opn arp

# IPv4 only, sorted by hostname
opn arp --ipv4-only --sort hostname

# Filter by substring match on any field
opn arp --filter "192.168.1"

# JSON output
opn arp --json
```

Example output:

```
                              Neighbor Table
┌───────┬──────────────────┬─────────────────┬───────────────────┬───────┬──────────────┐
│ Proto │ Hostname         │ IP Address      │ MAC Address       │ Intf  │ Manufacturer │
├───────┼──────────────────┼─────────────────┼───────────────────┼───────┼──────────────┤
│ IPv4  │ gateway          │ 10.0.1.1        │ aa:bb:cc:11:22:33 │ igb0  │ Cisco        │
│ IPv4  │ nas.lan          │ 10.0.1.10       │ aa:bb:cc:44:55:66 │ igb1  │ Synology     │
│ IPv4  │ desktop.lan      │ 10.0.1.50       │ aa:bb:cc:77:88:99 │ igb1  │ Intel        │
│ IPv4  │ printer.lan      │ 10.0.1.60       │ aa:bb:cc:aa:bb:cc │ igb1  │ HP           │
│ IPv4  │ --               │ 10.0.1.200      │ aa:bb:cc:dd:ee:ff │ igb1  │ Apple        │
│ IPv6  │ desktop.lan      │ fd00::50        │ aa:bb:cc:77:88:99 │ igb1  │ Intel        │
│ IPv6  │ --               │ fe80::1         │ aa:bb:cc:11:22:33 │ igb0  │ Cisco        │
└───────┴──────────────────┴─────────────────┴───────────────────┴───────┴──────────────┘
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

Example output:

```
                                     DHCP Leases
┌─────────────┬──────────────────┬───────────────────┬───────┬─────────┬─────────────────────┬─────────────────────┬─────────────┐
│ IP Address  │ Hostname         │ MAC Address       │ Intf  │ Status  │ Start               │ End                 │ Description │
├─────────────┼──────────────────┼───────────────────┼───────┼─────────┼─────────────────────┼─────────────────────┼─────────────┤
│ 10.0.1.50   │ desktop          │ aa:bb:cc:77:88:99 │ LAN   │ active  │ 2026/02/16 08:00:00 │ 2026/02/17 08:00:00 │ --          │
│ 10.0.1.51   │ laptop           │ aa:bb:cc:11:22:33 │ LAN   │ active  │ 2026/02/16 09:30:00 │ 2026/02/17 09:30:00 │ --          │
│ 10.0.1.100  │ phone            │ aa:bb:cc:44:55:66 │ IOT   │ active  │ 2026/02/16 07:15:00 │ 2026/02/17 07:15:00 │ --          │
│ 10.0.1.200  │ --               │ aa:bb:cc:dd:ee:ff │ LAN   │ expired │ 2026/02/14 12:00:00 │ 2026/02/15 12:00:00 │ --          │
└─────────────┴──────────────────┴───────────────────┴───────┴─────────┴─────────────────────┴─────────────────────┴─────────────┘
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

Example output:

```
                                Firewall Log (last 50)
┌─────────────────────┬────────┬─────┬───────┬───────┬─────────────────────┬──────────────────────────┬───────────────┐
│ Time                │ Action │ Dir │ Intf  │ Proto │ Source              │ Destination              │ Label         │
├─────────────────────┼────────┼─────┼───────┼───────┼─────────────────────┼──────────────────────────┼───────────────┤
│ 2026-02-16 14:32:01 │ pass   │ in  │ igb1  │ TCP   │ 10.0.1.50:48372     │ 93.184.216.34:443       │ Default allow │
│ 2026-02-16 14:32:00 │ block  │ in  │ igb0  │ TCP   │ 198.51.100.5:12345  │ 10.0.1.1:22             │ Block SSH     │
│ 2026-02-16 14:31:58 │ pass   │ in  │ igb1  │ UDP   │ 10.0.1.51:5353      │ 224.0.0.251:5353        │ Allow mDNS    │
│ 2026-02-16 14:31:55 │ block  │ in  │ igb0  │ ICMP  │ 203.0.113.10        │ 10.0.1.1                │ --            │
│ 2026-02-16 14:31:50 │ pass   │ in  │ igb1  │ TCP   │ 10.0.1.10:443       │ 10.0.1.50:52100         │ Default allow │
└─────────────────────┴────────┴─────┴───────┴───────┴─────────────────────┴──────────────────────────┴───────────────┘
```

### Gateway Status

```bash
opn gw
opn gw --json
```

Example output:

```
                       Gateway Status
┌──────────────┬───────────────┬────────┬─────────┬────────┬───────┐
│ Name         │ Address       │ Status │ RTT     │ RTTd   │ Loss  │
├──────────────┼───────────────┼────────┼─────────┼────────┼───────┤
│ WAN_DHCP     │ 203.0.113.1   │ online │ 4.2 ms  │ 0.3 ms │ 0.0% │
│ WAN2_DHCP    │ 198.51.100.1  │ online │ 8.7 ms  │ 1.1 ms │ 0.0% │
└──────────────┴───────────────┴────────┴─────────┴────────┴───────┘
```

### Firewall Rules

```bash
# All automation rules
opn fw

# Enabled only
opn fw --enabled-only
```

Example output:

```
                              Firewall Automation Rules
┌──────────┬───────────────────────────┬──────────┬────────┬───────┬─────────────┬─────────────┐
│ UUID     │ Description               │ Status   │ Action │ Intf  │ Source      │ Destination │
├──────────┼───────────────────────────┼──────────┼────────┼───────┼─────────────┼─────────────┤
│ a1b2c3d4 │ Allow LAN to any          │ enabled  │ pass   │ igb1  │ 10.0.1.0/24 │ any        │
│ e5f6a7b8 │ Block IOT to management   │ enabled  │ block  │ igb2  │ 10.0.2.0/24 │ 10.0.0.0/24│
│ c9d0e1f2 │ Allow DNS out             │ enabled  │ pass   │ igb1  │ any         │ any        │
│ 1a2b3c4d │ Old test rule             │ disabled │ pass   │ igb1  │ any         │ any        │
└──────────┴───────────────────────────┴──────────┴────────┴───────┴─────────────┴─────────────┘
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

Example `opn dns cache` output:

```
                         DNS Cache
┌──────────────────────────┬──────┬────────┬────────────────┐
│ Name                     │ Type │ TTL    │ Data           │
├──────────────────────────┼──────┼────────┼────────────────┤
│ www.google.com.          │ A    │ 245    │ 142.250.80.4   │
│ www.google.com.          │ AAAA │ 245    │ 2607:f8b0::04  │
│ mail.google.com.         │ A    │ 120    │ 142.250.80.5   │
└──────────────────────────┴──────┴────────┴────────────────┘
```

Example `opn dns stats` output:

```
            Unbound DNS Statistics
┌─────────────────────────────┬───────────┐
│ Metric                      │ Value     │
├─────────────────────────────┼───────────┤
│ total.num.queries           │ 148203    │
│ total.num.queries_ip_ratelimited │ 0    │
│ total.num.cachehits         │ 121847    │
│ total.num.cachemiss         │ 26356     │
│ total.num.recursivereplies  │ 26350     │
│ total.requestlist.avg       │ 0.42      │
│ total.requestlist.max       │ 12        │
└─────────────────────────────┴───────────┘
```

Example `opn dns overrides` output:

```
                        DNS Host Overrides
┌────────────┬─────────────┬──────┬─────────────┬─────────────────┐
│ Hostname   │ Domain      │ Type │ Server/IP   │ Description     │
├────────────┼─────────────┼──────┼─────────────┼─────────────────┤
│ nas        │ home.lan    │ A    │ 10.0.1.10   │ Synology NAS    │
│ printer    │ home.lan    │ A    │ 10.0.1.60   │ HP LaserJet     │
│ pi         │ home.lan    │ A    │ 10.0.1.70   │ Raspberry Pi    │
│ media      │ home.lan    │ A    │ 10.0.1.80   │ Plex server     │
└────────────┴─────────────┴──────┴─────────────┴─────────────────┘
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
        ├── client.py          # API client (direct REST, connection pooling)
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
