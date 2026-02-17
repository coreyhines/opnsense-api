"""Configuration management for OPNsense CLI tools.

Loads credentials and settings from .env files, searching the current
directory first, then ~/.config/opnsense-api/.env as a fallback.
Config is cached after first load to avoid repeated file I/O.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values
from rich.console import Console

err = Console(stderr=True)

_cached_config: OPNsenseConfig | None = None


@dataclass
class OPNsenseConfig:
    """OPNsense API connection configuration."""

    url: str
    key: str
    secret: str
    verify_ssl: bool = False


def _find_env_file() -> Path | None:
    """Search for .env file in standard locations.

    Returns:
        Path to the .env file, or None if not found.
    """
    candidates = [
        Path.cwd() / ".env",
        Path.home() / ".config" / "opnsense-api" / ".env",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def load_config() -> OPNsenseConfig:
    """Load OPNsense configuration from .env file.

    Results are cached after the first call to avoid repeated disk I/O.
    Searches for .env in the current directory first, then
    ~/.config/opnsense-api/.env.

    Returns:
        OPNsenseConfig with connection details.

    Raises:
        SystemExit: If .env file is not found or required values are missing.
    """
    global _cached_config  # noqa: PLW0603
    if _cached_config is not None:
        return _cached_config

    env_path = _find_env_file()
    if env_path is None:
        err.print(
            "[bold red]Error:[/] No .env file found.\n"
            "Create one from .env.example or place it at "
            "~/.config/opnsense-api/.env"
        )
        sys.exit(1)

    values = dotenv_values(env_path)

    url = values.get("OPNSENSE_URL", "")
    key = values.get("OPNSENSE_KEY", "")
    secret = values.get("OPNSENSE_SECRET", "")
    verify_ssl = values.get("OPNSENSE_VERIFY_SSL", "false").lower() == "true"

    missing = []
    if not url:
        missing.append("OPNSENSE_URL")
    if not key:
        missing.append("OPNSENSE_KEY")
    if not secret:
        missing.append("OPNSENSE_SECRET")

    if missing:
        err.print(
            f"[bold red]Error:[/] Missing required .env values: {', '.join(missing)}\n"
            f"File: {env_path}"
        )
        sys.exit(1)

    _cached_config = OPNsenseConfig(url=url, key=key, secret=secret, verify_ssl=verify_ssl)
    return _cached_config
