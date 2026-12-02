"""TOML configuration at $XDG_CONFIG_HOME/maga/config.toml."""

from __future__ import annotations

import os
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    tomllib = None

DEFAULTS: dict = {
    "general": {"color": "auto", "slogan": ""},
    "notify": {"battery_threshold": 15, "disk_threshold": 95, "cooldown_minutes": 30},
    "waybar": {"format": "MAGA · APPROVAL {approval}%"},
}


def path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / "maga" / "config.toml"


def load(p: Path | None = None) -> dict:
    cfg = {k: dict(v) for k, v in DEFAULTS.items()}
    p = p or path()
    if tomllib and p.is_file():
        try:
            with p.open("rb") as f:
                user = tomllib.load(f)
        except (OSError, tomllib.TOMLDecodeError):
            user = {}
        for section, values in user.items():
            if isinstance(values, dict):
                cfg.setdefault(section, {}).update(values)
    return cfg
