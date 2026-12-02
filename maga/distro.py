"""Distribution detection via /etc/os-release — the only truly independent source."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass, field
from pathlib import Path

# Special slogans. Everything else becomes "Make <Name> Great Again".
SLOGANS = {
    "gentoo": "Make Compiling Great Again",
}

# Short names where NAME from os-release is too long or too modest.
SHORT_NAMES = {
    "arch": "Arch",
    "ubuntu": "Ubuntu",
    "debian": "Debian",
    "fedora": "Fedora",
    "linuxmint": "Mint",
    "nixos": "Nix",
    "opensuse-tumbleweed": "openSUSE",
    "opensuse-leap": "openSUSE",
    "manjaro": "Manjaro",
    "endeavouros": "EndeavourOS",
    "pop": "Pop!_OS",
    "void": "Void",
    "alpine": "Alpine",
    "gentoo": "Gentoo",
    "rhel": "Red Hat",
    "centos": "CentOS",
    "rocky": "Rocky",
    "almalinux": "Alma",
    "elementary": "Elementary",
    "zorin": "Zorin",
    "cachyos": "CachyOS",
    "kali": "Kali",
    "garuda": "Garuda",
}

WSL_SLOGAN = "Make Windows Linux Again"


@dataclass
class Distro:
    id: str = "linux"
    name: str = "Linux"
    pretty_name: str = "Linux"
    id_like: list[str] = field(default_factory=list)
    version: str = ""
    wsl: bool = False
    omarchy: bool = False

    @property
    def short_name(self) -> str:
        if self.id in SHORT_NAMES:
            return SHORT_NAMES[self.id]
        words = [w for w in self.name.split() if w not in ("Linux", "GNU/Linux")]
        return words[0] if words else "Linux"

    @property
    def family(self) -> list[str]:
        return [self.id, *self.id_like]


def parse_os_release(text: str) -> dict[str, str]:
    data: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        try:
            parts = shlex.split(value)
            value = parts[0] if parts else ""
        except ValueError:
            value = value.strip("\"'")
        data[key.strip()] = value
    return data


def _read(path: str) -> str:
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def detect(
    os_release: str = "/etc/os-release",
    proc_version: str = "/proc/version",
    home: str | None = None,
) -> Distro:
    text = _read(os_release) or _read("/usr/lib/os-release")
    info = parse_os_release(text)
    home = home or os.path.expanduser("~")
    return Distro(
        id=info.get("ID", "linux").lower(),
        name=info.get("NAME", "Linux"),
        pretty_name=info.get("PRETTY_NAME", info.get("NAME", "Linux")),
        id_like=info.get("ID_LIKE", "").lower().split(),
        version=info.get("VERSION_ID", ""),
        wsl="microsoft" in _read(proc_version).lower() or bool(os.environ.get("WSL_DISTRO_NAME")),
        omarchy=os.path.isdir(os.path.join(home, ".local/share/omarchy")),
    )


def slogan(d: Distro, override: str | None = None) -> str:
    if override:
        return override
    if d.wsl:
        return WSL_SLOGAN
    if d.id in SLOGANS:
        return SLOGANS[d.id]
    return f"Make {d.short_name} Great Again"


def office(d: Distro) -> str:
    short = d.short_name
    if short in ("Linux", "Nix") or short.endswith(("OS", "_OS")) or d.wsl:
        return f"Office of the President of {short}"
    return f"Office of the President of {short} Linux"
