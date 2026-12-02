"""Real health checks. Every finding carries a fact and, where possible, the fix.

The jokes live in commands.py. Nothing in this module changes the system.
"""

from __future__ import annotations

import glob
import os
import re
import shutil
import socket
import struct
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import pkg, sysinfo
from .distro import Distro

LEVELS = ("ok", "info", "warn", "crit")


@dataclass
class Finding:
    key: str
    level: str  # ok | info | warn | crit
    fact: str
    fix: str = ""
    details: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


def human_bytes(n: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(n) < 1024 or unit == "TiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TiB"


def dir_size(path: str, budget: float = 3.0) -> tuple[int, bool]:
    """(bytes on disk, complete?). Stops after `budget` seconds; never follows symlinks."""
    total, deadline = 0, time.monotonic() + budget
    stack = [path]
    while stack:
        if time.monotonic() > deadline:
            return total, False
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += e.stat(follow_symlinks=False).st_blocks * 512
                    except OSError:
                        continue
        except OSError:
            continue
    return total, True


# ── listening sockets (no root needed; process names only for own processes) ──

def _inode_to_process() -> dict[str, str]:
    mapping: dict[str, str] = {}
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return mapping
    for pid in pids:
        try:
            name = Path(f"/proc/{pid}/comm").read_text().strip()
            for fd in os.listdir(f"/proc/{pid}/fd"):
                target = os.readlink(f"/proc/{pid}/fd/{fd}")
                if target.startswith("socket:["):
                    mapping[target[8:-1]] = name
        except OSError:
            continue
    return mapping


def _decode_addr(hexaddr: str) -> tuple[str, int]:
    ip_hex, port_hex = hexaddr.split(":")
    raw = bytes.fromhex(ip_hex)
    if len(raw) == 4:
        ip = socket.inet_ntop(socket.AF_INET, struct.pack("<I", int(ip_hex, 16)))
    else:
        words = struct.unpack("<4I", raw)
        ip = socket.inet_ntop(socket.AF_INET6, struct.pack(">4I", *words))
    return ip, int(port_hex, 16)


@dataclass
class Listener:
    proto: str
    addr: str
    port: int
    process: str

    @property
    def exposed(self) -> bool:
        a = self.addr
        return not (a.startswith("127.") or a == "::1" or a.startswith("::ffff:127."))


def listeners() -> list[Listener]:
    procs = _inode_to_process()
    seen: dict[tuple, Listener] = {}
    for proto, listen_state in (("tcp", "0A"), ("tcp6", "0A"), ("udp", "07"), ("udp6", "07")):
        try:
            lines = Path(f"/proc/net/{proto}").read_text().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            cols = line.split()
            if len(cols) < 10 or cols[3] != listen_state:
                continue
            try:
                addr, port = _decode_addr(cols[1])
            except (ValueError, OSError):
                continue
            if proto.startswith("udp") and port in (0,):
                continue
            item = Listener(proto.rstrip("6"), addr, port, procs.get(cols[9], "?"))
            seen.setdefault((item.proto, addr, port), item)
    return sorted(seen.values(), key=lambda l: (not l.exposed, l.proto, l.port))


# ── individual checks ─────────────────────────────────────────────────────

def check_updates(adapter: pkg.Adapter | None) -> Finding:
    pending = adapter.pending() if adapter else None
    if pending is None:
        hint = adapter.pending_hint() if adapter else ""
        return Finding("updates", "info", "Pending updates could not be checked without a refresh.", hint)
    if not pending:
        return Finding("updates", "ok", "System is up to date.")
    level = "crit" if len(pending) >= 100 else "warn"
    return Finding("updates", level, f"{len(pending)} updates pending.", "maga update",
                   details=pending[:5] + ([f"... and {len(pending) - 5} more"] if len(pending) > 5 else []))


def check_failed() -> Finding:
    failed = sysinfo.failed_units(strict=True)
    if failed is None:
        return Finding("failed", "info", "systemd not running here; failed units unknown.")
    if not failed:
        return Finding("failed", "ok", "No failed systemd units.")
    return Finding("failed", "crit", f"{len(failed)} failed unit(s): {', '.join(failed[:4])}.",
                   f"systemctl status {failed[0]}   # then: journalctl -b -u {failed[0]}")


REAL_FS = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "zfs", "vfat", "exfat", "jfs", "reiserfs", "bcachefs"}


def mounts() -> list[tuple[str, str]]:
    out, seen = [], set()
    try:
        for line in Path("/proc/mounts").read_text().splitlines():
            dev, mnt, fstype, opts = line.split()[:4]
            mnt = mnt.replace("\\040", " ")
            if fstype in REAL_FS and dev not in seen and "ro" not in opts.split(","):
                seen.add(dev)
                out.append((mnt, fstype))
    except OSError:
        pass
    return out or [("/", "?")]


def check_disks() -> list[Finding]:
    findings = []
    for mnt, _ in mounts():
        pct = sysinfo.disk_percent(mnt)
        try:
            free = shutil.disk_usage(mnt).free
        except OSError:
            continue
        fact = f"{mnt} is {pct:.0f}% full ({human_bytes(free)} free)."
        if pct >= 90:
            findings.append(Finding("disk", "crit", fact, "maga doge   # find what to clean"))
        elif pct >= 80:
            findings.append(Finding("disk", "warn", fact, "maga doge"))
        else:
            findings.append(Finding("disk", "ok", fact))
    return findings


def check_memory() -> Finding:
    mem, swap = sysinfo.mem_percent(), sysinfo.swap_percent()
    fact = f"Memory {mem:.0f}% used, swap {swap:.0f}% used."
    if mem >= 90 or swap >= 50:
        return Finding("memory", "warn", fact, "ps -eo pid,comm,rss --sort=-rss | head   # biggest consumers")
    return Finding("memory", "ok", fact)


def check_reboot() -> Finding:
    reasons = []
    if os.path.exists("/var/run/reboot-required"):
        reasons.append("/var/run/reboot-required exists")
    running = sysinfo.kernel()
    if os.path.isdir("/usr/lib/modules") and os.listdir("/usr/lib/modules") \
            and not os.path.isdir(f"/usr/lib/modules/{running}"):
        reasons.append(f"running kernel {running} is no longer installed (modules missing)")
    if reasons:
        return Finding("reboot", "warn", "Reboot required: " + "; ".join(reasons) + ".", "systemctl reboot")
    return Finding("reboot", "ok", "No reboot required.")


def check_firewall(fw: tuple[str, bool | None, str], exposed: list[Listener]) -> Finding:
    backend, active, detail = fw
    if active:
        return Finding("firewall", "ok", f"Firewall active ({backend}: {detail}).")
    if active is None:
        return Finding("firewall", "info", f"Firewall state unknown ({backend}: {detail}).", "sudo maga wall")
    level = "crit" if exposed else "warn"
    fix = {"ufw": "sudo ufw enable"}.get(backend, "sudo ufw enable   # or firewalld / nftables")
    return Finding("firewall", level,
                   f"No active firewall, {len(exposed)} port(s) reachable from the network.", fix)


def check_ports(items: list[Listener]) -> Finding:
    exposed = [l for l in items if l.exposed]
    if not exposed:
        return Finding("ports", "ok", "No ports open to the network (only localhost).")
    details = [f"{l.proto}/{l.port:<5} on {l.addr:<15} {l.process}" for l in exposed[:10]]
    return Finding("ports", "info", f"{len(exposed)} port(s) listening on the network.",
                   "ss -tulpn   # check each one is intended", details)


DRIFT_SUFFIXES = (".pacnew", ".pacsave", ".rpmnew", ".rpmsave", ".dpkg-dist", ".dpkg-new", ".ucf-dist")


def config_drift(root: str = "/etc", budget: float = 2.0) -> list[str]:
    """New config versions a package update left next to your edited files."""
    found, deadline = [], time.monotonic() + budget
    for dirpath, dirnames, filenames in os.walk(root, onerror=lambda e: None):
        if time.monotonic() > deadline:
            break
        found += [os.path.join(dirpath, f) for f in filenames if f.endswith(DRIFT_SUFFIXES)]
    return sorted(found)


def check_config_drift(adapter: pkg.Adapter | None) -> Finding:
    files = config_drift()
    if not files:
        return Finding("config", "ok", "No unmerged config files in /etc.")
    fix = adapter.merge_configs_cmd() if adapter else ""
    return Finding("config", "warn", f"{len(files)} unmerged config file(s) waiting in /etc.",
                   fix or f"sudo diff {files[0].rsplit('.', 1)[0]} {files[0]}   # merge, then delete",
                   details=files[:6])


def check_orphans(adapter: pkg.Adapter | None) -> Finding:
    orphans = adapter.orphans() if adapter else None
    if orphans is None:
        return Finding("orphans", "info", "Orphaned packages could not be determined.")
    if not orphans:
        return Finding("orphans", "ok", "No orphaned packages.")
    return Finding("orphans", "info", f"{len(orphans)} orphaned package(s).", adapter.remove_orphans_cmd(),
                   details=orphans[:6])


# ── reclaimable space (maga doge) ─────────────────────────────────────────

@dataclass
class Waste:
    name: str
    size: int | None  # None = unknown
    fix: str
    note: str = ""


def journal_usage() -> int | None:
    rc, out = sysinfo.run(["journalctl", "--disk-usage"])
    m = re.search(r"take up ([\d.]+)\s*([KMGT]?)i?B?", out)
    if rc != 0 or not m:
        return None
    mult = {"": 1, "K": 1024, "M": 1024 ** 2, "G": 1024 ** 3, "T": 1024 ** 4}[m.group(2)]
    return int(float(m.group(1)) * mult)


def _isdir(path: str) -> bool:  # indirection so demo mode can fake it without touching os.path
    return os.path.isdir(path)


def waste(adapter: pkg.Adapter | None) -> list[Waste]:
    home = os.path.expanduser("~")
    items: list[Waste] = []
    if adapter and adapter.cache_dir and _isdir(adapter.cache_dir):
        size, _ = dir_size(adapter.cache_dir)
        items.append(Waste(f"Package cache ({adapter.cache_dir})", size, adapter.clean_cache_cmd()))
    j = journal_usage()
    if j is not None:
        items.append(Waste("systemd journal", j, "sudo journalctl --vacuum-time=2weeks"))
    for path, label, fix in (
        (f"{home}/.cache", "User cache (~/.cache)", "du -sh ~/.cache/* | sort -h | tail   # review, then delete"),
        (f"{home}/.local/share/Trash", "Trash", "gio trash --empty"),
        ("/var/lib/systemd/coredump", "Core dumps", "sudo rm /var/lib/systemd/coredump/*"),
    ):
        if _isdir(path):
            size, complete = dir_size(path)
            items.append(Waste(label, size, fix, "" if complete else "partial count (very big)"))
    if shutil.which("flatpak"):
        items.append(Waste("Unused Flatpak runtimes", None, "flatpak uninstall --unused"))
    if shutil.which("docker"):
        items.append(Waste("Docker images/build cache", None, "docker system df   # then: docker system prune"))
    orphans = adapter.orphans() if adapter else None
    if orphans:
        items.append(Waste(f"{len(orphans)} orphaned packages", None, adapter.remove_orphans_cmd()))
    return sorted(items, key=lambda w: -(w.size or 0))


def check_waste(items: list[Waste]) -> Finding:
    total = sum(w.size or 0 for w in items)
    level = "warn" if total >= 5 * 1024 ** 3 else "info" if total >= 1024 ** 3 else "ok"
    return Finding("waste", level, f"{human_bytes(total)} reclaimable in caches, journal and trash.",
                   "maga doge" if level != "ok" else "")


def mirror_age(adapter: pkg.Adapter | None) -> float | None:
    """Days since the mirror list was updated (Arch-style mirrorlist only)."""
    if not adapter or adapter.name != "pacman":
        return None
    try:
        return (time.time() - os.path.getmtime("/etc/pacman.d/mirrorlist")) / 86400
    except OSError:
        return None


def briefing(d: Distro, fw: tuple[str, bool | None, str]) -> list[Finding]:
    adapter = pkg.detect(d)
    items = listeners()
    findings = [
        check_updates(adapter),
        check_failed(),
        *check_disks(),
        check_memory(),
        check_reboot(),
        check_config_drift(adapter),
        check_firewall(fw, [l for l in items if l.exposed]),
        check_ports(items),
        check_orphans(adapter),
        check_waste(waste(adapter)),
    ]
    return sorted(findings, key=lambda f: -LEVELS.index(f.level))
