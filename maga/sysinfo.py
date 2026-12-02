"""Real system data. No fake news in this file."""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


def run(cmd: list[str], timeout: float = 15, merge: bool = False) -> tuple[int, str]:
    """Run a command, return (exit code, stdout). 127 if not installed.

    stderr is kept out of the data (progress noise is not a package name); with merge=True
    it is used as a fallback when stdout is empty (some tools print --version there).
    """
    if not shutil.which(cmd[0]):
        return 127, ""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                           stdin=subprocess.DEVNULL, timeout=timeout)
        out = p.stdout or ""
        if merge and not out.strip():
            out = p.stderr or ""
        return p.returncode, out
    except subprocess.TimeoutExpired:
        return 124, ""
    except OSError:
        return 126, ""


def _cpu_times() -> tuple[int, int]:
    with open("/proc/stat") as f:
        vals = [int(v) for v in f.readline().split()[1:]]
    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
    return idle, sum(vals)


def cpu_percent(interval: float = 0.25) -> float:
    try:
        i1, t1 = _cpu_times()
        time.sleep(interval)
        i2, t2 = _cpu_times()
    except (OSError, ValueError, IndexError):
        return 0.0
    dt = t2 - t1
    return 0.0 if dt <= 0 else max(0.0, min(100.0, 100.0 * (1 - (i2 - i1) / dt)))


def meminfo() -> dict[str, int]:
    out: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, _, v = line.partition(":")
            out[k] = int(v.split()[0])
    except (OSError, ValueError, IndexError):
        pass
    return out


def mem_percent() -> float:
    m = meminfo()
    total = m.get("MemTotal", 0)
    avail = m.get("MemAvailable", m.get("MemFree", 0))
    return 0.0 if not total else 100.0 * (total - avail) / total


def swap_percent() -> float:
    m = meminfo()
    total = m.get("SwapTotal", 0)
    return 0.0 if not total else 100.0 * (total - m.get("SwapFree", 0)) / total


def disk_percent(path: str = "/") -> float:
    try:
        u = shutil.disk_usage(path)
        return 100.0 * u.used / u.total if u.total else 0.0
    except OSError:
        return 0.0


def uptime_seconds() -> float:
    try:
        return float(Path("/proc/uptime").read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return 0.0


def human_duration(seconds: float) -> str:
    s = int(seconds)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, _ = divmod(s, 60)
    parts = [f"{d} days" if d else "", f"{h} hours" if h else "", f"{m} minutes"]
    return ", ".join(p for p in parts if p)


def loadavg() -> tuple[float, float, float]:
    try:
        return os.getloadavg()
    except OSError:
        return (0.0, 0.0, 0.0)


def process_count() -> int:
    try:
        return sum(1 for p in os.listdir("/proc") if p.isdigit())
    except OSError:  # no procfs (not Linux)
        return 0


def kernel() -> str:
    return os.uname().release


@dataclass
class Battery:
    name: str
    capacity: int
    status: str  # Charging, Discharging, Full, Not charging, Unknown

    @property
    def discharging(self) -> bool:
        return self.status.lower() == "discharging"


def battery() -> Battery | None:
    for path in sorted(glob.glob("/sys/class/power_supply/BAT*")):
        try:
            cap = int(Path(path, "capacity").read_text().strip())
            status = Path(path, "status").read_text().strip()
            return Battery(os.path.basename(path), cap, status)
        except (OSError, ValueError):
            continue
    return None


def failed_units(strict: bool = False) -> list[str] | None:
    """Failed systemd units. With strict=True, None means 'could not determine'."""
    rc, out = run(["systemctl", "--failed", "--no-legend", "--plain", "--no-pager"])
    if rc != 0:
        return None if strict else []
    units = []
    for line in out.splitlines():
        parts = line.split()
        if parts and "." in parts[0] and not parts[0].startswith("Failed"):
            units.append(parts[0].lstrip("●").strip())
    return [u for u in units if u]


def last_error() -> str | None:
    """Most recent error-priority journal entry from the current boot."""
    rc, out = run(["journalctl", "-b", "-p", "3", "-n", "1", "-q", "--no-pager", "-o", "short"])
    if rc == 0 and out.strip() and "No entries" not in out:
        return out.strip().splitlines()[-1]
    return None


LOG_SOURCE = "journal"


def journal_tail(n: int = 15) -> list[str]:
    global LOG_SOURCE
    n = max(1, n)
    rc, out = run(["journalctl", "-b", "-n", str(n), "-q", "--no-pager", "-o", "short"])
    if rc == 0 and out.strip():
        LOG_SOURCE = "journal"
        return out.strip().splitlines()[-n:]
    rc, out = run(["dmesg", "--ctime"])
    if rc == 0 and out.strip():
        LOG_SOURCE = "dmesg"
        return out.strip().splitlines()[-n:]
    return []


def sessions() -> list[str]:
    """Installed desktop sessions (X11 + Wayland), by display name."""
    names: dict[str, None] = {}
    for d in ("/usr/share/wayland-sessions", "/usr/share/xsessions"):
        for f in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            name = Path(f).stem
            try:
                for line in Path(f).read_text(errors="replace").splitlines():
                    if line.startswith("Name="):
                        name = line[5:].strip()
                        break
            except OSError:
                pass
            names[name] = None
    return list(names)


def current_session() -> str:
    return (os.environ.get("XDG_CURRENT_DESKTOP")
            or os.environ.get("DESKTOP_SESSION")
            or ("Hyprland" if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") else ""))


def approval_score(cpu: float, mem: float, disk: float, failed: int, swap: float = 0.0) -> int:
    """An honest health score (0–100). It will never be shown as the official number."""
    score = 100.0
    score -= max(0.0, cpu - 70) * 0.6
    score -= max(0.0, mem - 80) * 1.0
    score -= max(0.0, disk - 80) * 1.2
    score -= swap * 0.1
    score -= failed * 8
    return int(max(0, min(100, round(score))))


def cpu_model() -> str:
    model = ""
    try:
        for line in Path("/proc/cpuinfo").read_text(errors="replace").splitlines():
            if line.startswith(("model name", "Hardware", "Model")):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    for noise in ("(R)", "(TM)", "CPU ", "Processor", "with Radeon Graphics"):
        model = model.replace(noise, "")
    model = " ".join(model.split()).split(" @ ")[0]
    return f"{model or 'Unknown CPU'} ({os.cpu_count() or 1})"


def shell() -> str:
    return os.path.basename(os.environ.get("SHELL", "")) or "sh"


def terminal() -> str:
    return (os.environ.get("TERM_PROGRAM") or os.environ.get("TERMINAL")
            or os.environ.get("TERM", "unknown"))


def identity() -> tuple[str, str]:
    import getpass
    import socket
    try:
        user = getpass.getuser()
    except Exception:
        user = "patriot"
    return user, socket.gethostname()


def cores() -> int:
    return os.cpu_count() or 1


def secrets() -> list[str]:
    """Identifying strings that `classified` must never show."""
    import socket
    user, host = identity()
    try:
        fqdn = socket.getfqdn()
    except OSError:
        fqdn = ""
    found = {user, host, host.split(".")[0], fqdn, fqdn.split(".")[0],
             os.environ.get("SUDO_USER", ""), os.environ.get("USER", ""), os.environ.get("LOGNAME", "")}
    return [x for x in found if x and x not in ("localhost", "root")]


def unit_result(unit: str) -> str:
    """Why a unit failed, e.g. 'exit-code (status 1) since Mon 09:14'."""
    rc, out = run(["systemctl", "show", unit, "-p", "Result", "-p", "ExecMainStatus",
                   "-p", "InactiveEnterTimestamp"])
    if rc != 0:
        return ""
    props = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    parts = [props.get("Result", "")]
    if props.get("ExecMainStatus", "0") not in ("", "0"):
        parts.append(f"(status {props['ExecMainStatus']})")
    if props.get("InactiveEnterTimestamp"):
        parts.append("since " + props["InactiveEnterTimestamp"])
    return " ".join(p for p in parts if p)
