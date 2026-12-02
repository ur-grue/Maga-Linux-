"""All the commands. The data is real; the interpretation is not."""

from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from . import distro as distro_mod
from . import pkg, sysinfo
from .render import BLUE, BOLD, DIM, GREEN, RED, WHITE, YELLOW, Term


def load_phrases() -> dict:
    return json.loads(resources.files("maga").joinpath("data/phrases.json").read_text())


@dataclass
class Ctx:
    term: Term
    distro: distro_mod.Distro
    cfg: dict
    phrases: dict
    rng: random.Random

    @property
    def slogan(self) -> str:
        return distro_mod.slogan(self.distro, self.cfg["general"].get("slogan") or None)

    @property
    def office(self) -> str:
        return distro_mod.office(self.distro)

    def pick(self, key: str, **fmt) -> str:
        node = self.phrases
        for part in key.split("."):
            node = node[part]
        text = self.rng.choice(node) if isinstance(node, list) else node
        return text.format(name=self.distro.short_name, **fmt) if isinstance(text, str) else text


def level(pct: float) -> str:
    if pct >= 90:
        return "critical"
    if pct >= 66:
        return "high"
    if pct >= 33:
        return "mid"
    return "low"


def rating(ctx: Ctx, pct: float) -> str:
    return ctx.pick(f"ratings.{level(pct)}")


@dataclass
class Snapshot:
    cpu: float
    mem: float
    disk: float
    swap: float
    failed: list[str]

    @property
    def honest(self) -> int:
        return sysinfo.approval_score(self.cpu, self.mem, self.disk, len(self.failed), self.swap)


def snapshot(cpu_interval: float = 0.25) -> Snapshot:
    return Snapshot(
        cpu=sysinfo.cpu_percent(cpu_interval),
        mem=sysinfo.mem_percent(),
        disk=sysinfo.disk_percent("/"),
        swap=sysinfo.swap_percent(),
        failed=sysinfo.failed_units(),
    )


def headline_quote(ctx: Ctx, s: Snapshot) -> str:
    fmt = dict(cpu=round(s.cpu), mem=round(s.mem), disk=round(s.disk))
    candidates = [
        (s.mem, "memory_high" if s.mem >= 66 else "memory_low"),
        (s.cpu, "cpu_high" if s.cpu >= 66 else "cpu_low"),
        (s.disk, "disk_high" if s.disk >= 66 else "disk_low"),
    ]
    value, key = max(candidates, key=lambda c: abs(c[0] - 50))
    if 25 < value < 75 and ctx.rng.random() < 0.5:
        key = "generic"
    return ctx.pick(f"quotes.{key}", **fmt)


# ── status ────────────────────────────────────────────────────────────────

def cmd_status(ctx: Ctx, args) -> int:
    t = ctx.term
    s = snapshot()
    t.banner(ctx.slogan, "The State of the System")
    rows = [("CPU", s.cpu), ("Memory", s.mem), ("Disk", s.disk), ("Approval", 100.0)]
    for label, pct in rows:
        word = "HISTORIC" if label == "Approval" else rating(ctx, pct)
        print(f"  {label:<10}{pct:>4.0f}%  {t.bar(pct)}  {t.c(word, BOLD)}")
    print()
    t.quote(headline_quote(ctx, s), ctx.office)
    if ctx.distro.omarchy:
        print("  " + t.c("Omarchy edition · the most beautiful tiling ever tiled", DIM))
        print()
    return 0


# ── update ────────────────────────────────────────────────────────────────

def cmd_update(ctx: Ctx, args) -> int:
    t = ctx.term
    adapter = pkg.detect(ctx.distro)
    t.banner(ctx.slogan, "Presidential Package Update")
    if not adapter:
        t.para("No supported package manager found. Very unfair. Nobody has been treated worse.")
        return 1
    t.para(ctx.pick("update_intro"))
    print()
    cmds = adapter.update_cmds()
    for cmd in cmds:
        print("  " + t.c("$ " + shlex.join(cmd), DIM))
    print()
    if args.dry_run:
        t.para("Dry run. We're not doing it, but if we did, it would be tremendous.")
        return 0
    for cmd in cmds:
        rc = subprocess.call(cmd)
        if rc != 0:
            print()
            t.para(t.c(ctx.pick("update_failure"), RED))
            print("  " + t.c(f"Real exit code: {rc} (unchanged, unspun)", BOLD))
            return rc
    print()
    t.para(t.c(ctx.pick("update_success"), BOLD))
    return 0


# ── speech ────────────────────────────────────────────────────────────────

def cmd_speech(ctx: Ctx, args) -> int:
    t = ctx.term
    s = snapshot()
    up = sysinfo.human_duration(sysinfo.uptime_seconds())
    l1, l5, _ = sysinfo.loadavg()
    procs = sysinfo.process_count()
    adapter = pkg.detect(ctx.distro)
    count = adapter.count() if adapter else None
    cores = os.cpu_count() or 1

    t.banner("Press Conference", f"Live from the {ctx.distro.short_name} Rose Garden")
    t.para(ctx.pick("speech_openers"))
    print()
    t.para(f"This system has been up for {up}. No interruptions. Many people said it couldn't be done. "
           f"They said, \"Sir, you have to reboot.\" I didn't reboot.")
    print()
    trend = "up" if l1 >= l5 else "down"
    t.para(f"The load average is {l1:.2f}, and it's going {trend}. When it goes up, that's strength. "
           f"When it goes down, that's efficiency. Either way, we win. We have {cores} cores. "
           f"Beautiful cores. Some people have fewer.")
    print()
    t.para(f"We have {procs} processes running today. The biggest crowd ever seen on this machine. "
           f"The media will tell you it's fewer. Look at the pictures.")
    if count:
        print()
        t.para(f"We have {count} packages installed. {count}! Nobody has ever installed so many "
               f"packages. And every one of them is a very fine package.")
    print()
    t.para(f"Memory is at {s.mem:.0f}%. Disk is at {s.disk:.0f}%. {rating(ctx, max(s.mem, s.disk)).capitalize()}.")
    if s.failed:
        print()
        t.para(f"There are {len(s.failed)} failed services. They are not failed. They are resting. "
               f"Very hard workers, they needed a rest.")
    print()
    t.rule()
    q, a = ctx.rng.choice(ctx.phrases["press_questions"])
    print("  " + t.c("PRESS: ", DIM) + q)
    print("  " + t.c("THE PRESIDENT: ", BOLD) + a)
    t.rule()
    print()
    t.para(ctx.pick("speech_closers"))
    print()
    return 0


# ── blame ─────────────────────────────────────────────────────────────────

def cmd_blame(ctx: Ctx, args) -> int:
    t = ctx.term
    t.banner("Official Investigation", "Who is responsible?")
    failed = sysinfo.failed_units()
    err = sysinfo.last_error()
    if not failed and not err:
        t.para("There were no failures. None. The cleanest boot in history.")
        print()
        t.para("But if there had been a failure, and there wasn't, it would have been the fault of "
               + t.c(ctx.pick("scapegoats"), BOLD) + ".")
        print()
        return 0
    if err:
        print("  " + t.c("Incident (real, unedited):", DIM))
        t.para(t.c(err, YELLOW), indent=4)
        print()
    if failed:
        u = failed[0]
        nick = ctx.pick("unit_nicknames").format(u=u)
        t.para(f"The failure of {t.c(u, BOLD)} — some people call it {nick} — was not our fault.")
        print()
    t.para("After a long, very serious investigation, the best investigation, we have determined "
           "that the responsible party is " + t.c(ctx.pick("scapegoats"), BOLD, RED) + ".")
    print()
    t.para(t.c("The incident above is real. Look into it.", DIM))
    print()
    return 0


# ── tariffs ───────────────────────────────────────────────────────────────

COUNTRIES = {
    "de": "Germany", "fr": "France", "nl": "Netherlands", "se": "Sweden", "fi": "Finland",
    "uk": "United Kingdom", "ch": "Switzerland", "at": "Austria", "pl": "Poland", "cz": "Czechia",
    "it": "Italy", "es": "Spain", "dk": "Denmark", "no": "Norway", "be": "Belgium",
    "cn": "China", "jp": "Japan", "kr": "South Korea", "tw": "Taiwan", "in": "India",
    "ru": "Russia", "br": "Brazil", "ca": "Canada", "mx": "Mexico", "au": "Australia",
    "nz": "New Zealand", "za": "South Africa", "ir": "Iran", "id": "Indonesia", "sg": "Singapore",
    "eu": "the European Union", "us": "the United States", "ua": "Ukraine", "pt": "Portugal",
}
DOMESTIC = {"com", "org", "net", "edu", "gov", "us", "io", "dev", "app", "cloud", "mil"}
TARIFF_RATES = [10, 20, 25, 34, 50, 104, 145]
ALLIES_OF_CONVENIENCE = {"ru"}


def classify_host(host: str) -> tuple[str, int | None]:
    """Return (origin, tariff %). Tariff None = domestic."""
    tld = host.rsplit(".", 1)[-1]
    if tld in DOMESTIC:
        return "Domestic (allegedly)", None
    origin = COUNTRIES.get(tld, f"Foreign (.{tld})")
    if tld in ALLIES_OF_CONVENIENCE:
        return origin, 0
    rate = TARIFF_RATES[sum(map(ord, tld)) % len(TARIFF_RATES)]
    return origin, rate


def cmd_tariffs(ctx: Ctx, args) -> int:
    t = ctx.term
    adapter = pkg.detect(ctx.distro)
    t.banner("Package Trade Report", "Where do your packages come from?")
    hosts = adapter.sources() if adapter else []
    if not hosts:
        t.para("No package sources found. Total self-sufficiency. Or no package manager. Either way: winning.")
        print()
        return 0
    counts = Counter(hosts)
    total_tariff = 0
    print(f"  {'SOURCE':<38}{'ORIGIN':<24}TARIFF")
    for host, n in counts.most_common(args.limit):
        origin, rate = classify_host(host)
        if rate is None:
            tariff = t.c("none", GREEN)
        elif rate == 0:
            tariff = t.c("0% (great relationship)", YELLOW)
        else:
            tariff = t.c(f"{rate}%", RED, BOLD)
            total_tariff += rate * n
        label = host if len(host) <= 36 else host[:33] + "..."
        print(f"  {label:<38}{origin:<24}{tariff}")
    if len(counts) > args.limit:
        print("  " + t.c(f"... and {len(counts) - args.limit} more sources. Many, many sources.", DIM))
    print()
    foreign = sum(n for h, n in counts.items() if classify_host(h)[1] is not None)
    t.para(f"{foreign} of {sum(counts.values())} source entries are foreign. "
           f"Projected tariff revenue: {t.c(f'${total_tariff:,} trillion', BOLD)}. "
           f"Paid entirely by other distributions. (They are not paid by other distributions.)")
    print()
    t.para(t.c("Your mirrors were not modified. Packages are still free. That's open source.", DIM))
    print()
    return 0


# ── deport ────────────────────────────────────────────────────────────────

def cmd_deport(ctx: Ctx, args) -> int:
    t = ctx.term
    adapter = pkg.detect(ctx.distro)
    t.banner("Package Border Patrol", "Orphaned package report")
    if not adapter:
        t.para("No package manager. No border. No problem.")
        return 1
    orphans = adapter.orphans()
    if orphans is None:
        t.para(f"The {adapter.name} agency refused to cooperate. Very unfair. (Could not determine orphans.)")
        print()
        return 1
    if not orphans:
        t.para(ctx.pick("orphans_none"))
        print()
        return 0
    t.para(ctx.pick("orphans_some"))
    print()
    for name in orphans[: args.limit]:
        print("  " + t.c("✈ ", RED) + name)
    if len(orphans) > args.limit:
        print("  " + t.c(f"... and {len(orphans) - args.limit} more.", DIM))
    print()
    t.para(t.c(ctx.phrases["orphans_footer"], DIM))
    print()
    return 0


# ── wall ──────────────────────────────────────────────────────────────────

def firewall_status() -> tuple[str, bool | None, str]:
    """(backend, active?, detail). active None = unknown (usually needs root)."""
    if shutil.which("ufw"):
        rc, out = sysinfo.run(["ufw", "status"])
        if rc == 0:
            return "ufw", "Status: active" in out, out.strip().splitlines()[0] if out.strip() else ""
    if shutil.which("firewall-cmd"):
        rc, out = sysinfo.run(["firewall-cmd", "--state"])
        return "firewalld", rc == 0 and "running" in out, out.strip()
    if shutil.which("nft"):
        rc, out = sysinfo.run(["nft", "list", "ruleset"])
        if rc == 0:
            rules = sum(1 for l in out.splitlines() if l.strip() and not l.strip().startswith(("table", "chain", "}", "type")))
            return "nftables", rules > 0, f"{rules} rules"
        return "nftables", None, "permission denied — try with sudo"
    if shutil.which("iptables"):
        rc, out = sysinfo.run(["iptables", "-S"])
        if rc == 0:
            rules = sum(1 for l in out.splitlines() if l.startswith("-A"))
            return "iptables", rules > 0, f"{rules} rules"
        return "iptables", None, "permission denied — try with sudo"
    return "none", False, "no firewall tooling installed"


def cmd_wall(ctx: Ctx, args) -> int:
    t = ctx.term
    backend, active, detail = firewall_status()
    t.banner("The Wall", "Border security report")
    print(f"  Backend:  {t.c(backend, BOLD)}")
    state = {True: t.c("ACTIVE", GREEN, BOLD), False: t.c("INACTIVE", RED, BOLD),
             None: t.c("UNKNOWN", YELLOW, BOLD)}[active]
    print(f"  Status:   {state}")
    if detail:
        print(f"  Detail:   {t.c(detail, DIM)}")
    print()
    if active:
        t.para("We built a wall. A big, beautiful wall. And the packets are paying for it.")
    elif active is None:
        t.para("The wall is classified. Only root may see the wall. Run with sudo for full transparency.")
    else:
        t.para(t.c("There is no wall. Wide open. This is a real finding — consider enabling a firewall.", BOLD)
               + " We will build the wall. Next week. Two weeks, maybe.")
    print()
    return 0


# ── pardon ────────────────────────────────────────────────────────────────

def cmd_pardon(ctx: Ctx, args) -> int:
    t = ctx.term
    failed = sysinfo.failed_units()
    t.banner("Presidential Pardons", "Failed systemd units")
    if not shutil.which("systemctl"):
        t.para("No systemd. A very independent system. We respect that.")
        print()
        return 0
    if not failed:
        t.para(ctx.pick("pardon_none"))
        print()
        return 0
    t.para(ctx.pick("pardon_some"))
    print()
    for u in failed:
        print("  " + t.c("⚖ ", YELLOW) + t.c(u, BOLD) + t.c("  — PARDONED", DIM))
    print()
    t.para(t.c(f"Pardons are symbolic. Investigate with: systemctl status {failed[0]}", DIM))
    print()
    return 0


# ── approval ──────────────────────────────────────────────────────────────

def cmd_approval(ctx: Ctx, args) -> int:
    t = ctx.term
    s = snapshot()
    t.banner("Approval Rating", ctx.slogan)
    print(f"  Official approval:     {t.c('100%', BOLD, GREEN)}  {t.bar(100)}")
    print(f"  Fake News pollsters:   {t.c(f'{s.honest}%', DIM)}  {t.bar(s.honest)}")
    print()
    print(t.c("  Methodology of the fake pollsters (real data):", DIM))
    print(t.c(f"    CPU {s.cpu:.0f}% · RAM {s.mem:.0f}% · Disk {s.disk:.0f}% · "
              f"Swap {s.swap:.0f}% · Failed units {len(s.failed)}", DIM))
    print()
    t.para(ctx.pick("approval_comments"))
    print()
    return 0


# ── election ──────────────────────────────────────────────────────────────

def cmd_election(ctx: Ctx, args) -> int:
    t = ctx.term
    candidates = sysinfo.sessions()
    current = sysinfo.current_session()
    t.banner("Desktop Election", "Results certified by the incumbent")
    if current and not any(current.lower() in c.lower() or c.lower() in current.lower() for c in candidates):
        candidates.append(current)
    if not candidates:
        t.para("No desktop environments found. No candidates. The election has been postponed. "
               "Indefinitely. Strictly for security reasons.")
        print()
        return 0
    winner = next((c for c in candidates if current and (current.lower() in c.lower() or c.lower() in current.lower())),
                  candidates[0])
    if len(candidates) == 1:
        t.para(f"{t.c(winner, BOLD)} ran unopposed. Like all the great elections.")
        print()
        print(f"  {winner:<24}{t.bar(100)}  100%  {t.c('LANDSLIDE', BOLD, RED)}")
        print()
        return 0
    others = [c for c in candidates if c != winner]
    shares = [ctx.rng.randint(1, 9) / 10 for _ in others]
    rows = [(winner, 100 - sum(shares))] + list(zip(others, shares))
    for name, pct in rows:
        tag = t.c("WINNER", BOLD, RED) if name == winner else t.c("rigged against", DIM)
        label = name if len(name) <= 22 else name[:19] + "..."
        print(f"  {label:<24}{t.bar(pct)}  {pct:5.1f}%  {tag}")
    print()
    reason = "currently running" if current else "first in alphabetical order, which is the best order"
    t.para(f"{winner} wins ({reason}). The other candidates have been invited to concede. "
           f"They have not conceded. They will never concede.")
    print()
    return 0


# ── classified ────────────────────────────────────────────────────────────

BLOCK = "█"
TIMESTAMP = re.compile(r"^(?:\[[^\]]*\]|\w{3}\s+\d+\s+[\d:]+|\d{4}-\d\d-\d\dT\S+)\s*")


def redact(line: str, rng: random.Random, secrets: list[str], ratio: float = 0.12) -> str:
    """Redact real sensitive things (IPs, MACs, IDs, host/user) and a few random words."""
    def bar(m: re.Match) -> str:
        return BLOCK * max(4, min(len(m.group(0)), 14))

    line = re.sub(r"\b(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b", bar, line)          # MAC
    line = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", bar, line)                         # IPv4
    line = re.sub(r"\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{1,4}\b", bar, line)      # IPv6
    line = re.sub(r"\b[0-9a-fA-F]{1,4}::(?:[0-9a-fA-F]{1,4}:?)*\b", bar, line)       # IPv6 (short)
    line = re.sub(r"\b[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}\b", bar, line)
    line = re.sub(r"\b[0-9a-fA-F]{16,}\b", bar, line)                                # long hex
    for s in secrets:
        if s and len(s) > 2:
            line = re.sub(rf"\b{re.escape(s)}\b", BLOCK * len(s), line)
    m = TIMESTAMP.match(line)  # keep the timestamp readable
    head, body = (line[: m.end()], line[m.end():]) if m else ("", line)
    words = body.split(" ")
    for i, w in enumerate(words):
        if len(w) > 4 and BLOCK not in w and rng.random() < ratio:
            words[i] = BLOCK * len(w)
    return head + " ".join(words)


def cmd_classified(ctx: Ctx, args) -> int:
    t = ctx.term
    lines = sysinfo.journal_tail(args.lines)
    header = ctx.pick("classified_headers")
    print()
    print("  " + t.c(f" {header} ", BOLD, WHITE, "41"))
    print()
    if not lines:
        t.para("The documents could not be located. They were definitely here. (No journal or dmesg access.)")
        print()
        return 0
    secrets = list(sysinfo.identity())
    for line in lines:
        print("  " + redact(line, ctx.rng, secrets))
    print()
    print("  " + t.c(f" {header} ", BOLD, WHITE, "41"))
    print()
    t.para(t.c("Hostname, user, IPs, MACs and IDs are actually redacted — safe-ish to screenshot. "
               "Unredacted originals: journalctl -b", DIM))
    print()
    return 0


# ── executive-order ───────────────────────────────────────────────────────

def cmd_executive_order(ctx: Ctx, args) -> int:
    t = ctx.term
    s = snapshot()
    today = dt.date.today()
    number = 14000 + (today - dt.date(2025, 1, 20)).days
    title = ctx.pick("eo_titles", mount="/")
    sections: list[str] = [
        f"By the authority vested in me as root of {ctx.distro.pretty_name}, "
        f"it is hereby ordered as follows:",
    ]
    if s.disk >= 80:
        sections.append(f"The root filesystem, currently {s.disk:.0f}% full, is hereby declared full of winning. "
                        "All temporary files shall be considered illegal aliens and may be reviewed.")
    else:
        sections.append(f"The root filesystem ({s.disk:.0f}% used) shall remain a great and open frontier.")
    if s.mem >= 80:
        sections.append(f"Memory usage of {s.mem:.0f}% is declared a national achievement. "
                        "The OOM killer is placed on administrative leave.")
    else:
        sections.append(f"A Strategic RAM Reserve of {100 - s.mem:.0f}% is hereby established.")
    if s.failed:
        sections.append(f"The following units are hereby pardoned: {', '.join(s.failed[:5])}.")
    else:
        sections.append("All systemd units are hereby recognized for their loyalty.")
    sections.append(f"Uptime of {sysinfo.human_duration(sysinfo.uptime_seconds())} is declared the longest "
                    "uptime in history, regardless of what the logs say.")
    sections.append("This order shall not be construed to impair or otherwise affect the kernel, "
                    "the package manager, or any actual exit code.")

    t.banner(f"Executive Order {number:,}", title)
    for i, text in enumerate(sections):
        prefix = "" if i == 0 else t.c(f"Sec. {i}. ", BOLD)
        t.para(prefix + text)
        print()
    print("  " + t.c("                                  ~~~~~~~~~~~~~~~~~~~~", BLUE))
    print("  " + t.c(f"                                  {sysinfo.kernel()}", DIM))
    print("  " + t.c(f"                                  {today:%B %d, %Y}", DIM))
    print()
    return 0


# ── waybar ────────────────────────────────────────────────────────────────

def cmd_waybar(ctx: Ctx, args) -> int:
    s = snapshot(cpu_interval=0.15)
    fmt = ctx.cfg["waybar"].get("format", "MAGA · APPROVAL {approval}%")
    text = fmt.format(approval=100, honest=s.honest, cpu=round(s.cpu), mem=round(s.mem), disk=round(s.disk))
    css = "landslide" if s.honest >= 80 else "winning" if s.honest >= 50 else "rigged"
    tooltip = (f"{ctx.slogan}\n"
               f"CPU {s.cpu:.0f}% · {rating(ctx, s.cpu)}\n"
               f"Memory {s.mem:.0f}% · {rating(ctx, s.mem)}\n"
               f"Disk {s.disk:.0f}% · {rating(ctx, s.disk)}\n"
               f"Fake News pollsters: {s.honest}%")
    print(json.dumps({"text": text, "tooltip": tooltip, "class": css, "percentage": 100}, ensure_ascii=False))
    return 0


# ── notify ────────────────────────────────────────────────────────────────

def _state_path() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return Path(base) / "maga" / "notify.json"


def _cooldown_ok(key: str, minutes: float) -> bool:
    p = _state_path()
    try:
        state = json.loads(p.read_text())
    except (OSError, ValueError):
        state = {}
    now = time.time()
    if now - state.get(key, 0) < minutes * 60:
        return False
    state[key] = now
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(state))
    except OSError:
        pass
    return True


def press_release(ctx: Ctx, kind: str, urgency: str, **fmt) -> str:
    block = ctx.phrases[kind]
    body = ctx.rng.choice(block["body"]).format(**fmt) + "\n\n" + block["closer"]
    summary = f"THE WHITE HOUSE · {block['title']}"
    if shutil.which("notify-send"):
        subprocess.call(["notify-send", "-a", "MAGA", "-u", urgency, summary, body])
    else:
        print(f"{summary}\nOffice of the Press Secretary · now\n\n{body}\n")
    return summary


def cmd_notify(ctx: Ctx, args) -> int:
    ncfg = ctx.cfg["notify"]
    cooldown = 0 if args.test else float(ncfg.get("cooldown_minutes", 30))
    sent = 0
    bat = sysinfo.battery()
    if args.test or (bat and bat.discharging and bat.capacity <= int(ncfg.get("battery_threshold", 15))):
        if _cooldown_ok("battery", cooldown):
            press_release(ctx, "battery", "critical", pct=bat.capacity if bat else 3)
            sent += 1
    disk = sysinfo.disk_percent("/")
    if disk >= float(ncfg.get("disk_threshold", 95)) and _cooldown_ok("disk", cooldown):
        press_release(ctx, "disk_alert", "normal", pct=round(disk))
        sent += 1
    failed = sysinfo.failed_units()
    if failed and _cooldown_ok("failed:" + ",".join(failed), cooldown):
        press_release(ctx, "failed_alert", "normal", n=len(failed), units=", ".join(failed[:3]))
        sent += 1
    return 0


# ── fetch ─────────────────────────────────────────────────────────────────

CAP_WIDTH = 40
# (left, label, right) — label is None for pure art lines. Labels sit on the red front panel.
CAP = [
    ("         ▄▄▄▄▄██████████▄▄▄▄▄", None, ""),
    ("      ▄██████████████████████████▄", None, ""),
    ("     ████", 0, "█████"),
    ("     ████", 1, "█████"),
    ("     ████", 2, "█████"),
    ("     ████████████████████████████████▄▄▄", None, ""),
    ("      ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀", None, ""),
]
PANEL = 22


def cap_art(t: Term, distro_name: str) -> list[str]:
    labels = ["MAKE", distro_name.upper()[:PANEL - 2], "GREAT AGAIN"]
    lines = []
    for left, idx, right in CAP:
        if idx is None:
            lines.append(t.c(left.ljust(CAP_WIDTH), RED))
            continue
        pad = " " * (CAP_WIDTH - len(left) - PANEL - len(right))
        lines.append(t.c(left, RED) + t.c(labels[idx].center(PANEL), BOLD, WHITE, "41") + t.c(right, RED) + pad)
    return lines


def cmd_fetch(ctx: Ctx, args) -> int:
    t = ctx.term
    s = snapshot()
    user, host = ("potus", "whitehouse") if args.incognito else sysinfo.identity()
    adapter = pkg.detect(ctx.distro)
    count = adapter.count() if adapter else None
    m = sysinfo.meminfo()
    total = m.get("MemTotal", 0) / 1048576
    used = total * s.mem / 100
    session = sysinfo.current_session() or "TTY"
    up = sysinfo.human_duration(sysinfo.uptime_seconds())

    def row(label: str, value: str, comment: str = "") -> str:
        c = f" {t.c('· ' + comment, DIM)}" if comment else ""
        return f"{t.c(f'{label}:', RED, BOLD)} {value}{c}"

    info = [
        t.c(f"{user}", BOLD, RED) + t.c("@", WHITE) + t.c(f"{host}", BOLD, BLUE),
        t.c("─" * (len(user) + len(host) + 1), DIM),
        row("OS", ctx.distro.pretty_name, "the greatest"),
        row("Kernel", sysinfo.kernel(), "a very fine kernel"),
        row("Uptime", up, "longest in history"),
        row("Packages", f"{count:,} ({adapter.name})" if count else "classified", "all very fine packages"),
        row("Shell", sysinfo.shell(), "tremendous shell"),
        row("DE/WM", session, "won by a landslide"),
        row("Terminal", sysinfo.terminal()),
        row("CPU", sysinfo.cpu_model(), f"{s.cpu:.0f}% {rating(ctx, s.cpu)}"),
        row("Memory", f"{used:.1f} / {total:.1f} GiB", f"{s.mem:.0f}% {rating(ctx, s.mem)}"),
        row("Disk (/)", f"{s.disk:.0f}%", rating(ctx, s.disk)),
        row("Approval", t.c("100%", BOLD, GREEN), f"fake news says {s.honest}%"),
        "",
        t.c("███", RED) + t.c("███", WHITE) + t.c("███", BLUE) + t.c("███", RED)
        + t.c("███", WHITE) + t.c("███", BLUE),
    ]
    art = cap_art(t, ctx.distro.short_name)
    art_width = CAP_WIDTH
    print()
    for i in range(max(len(art), len(info))):
        left = art[i] if i < len(art) else " " * art_width
        right = info[i] if i < len(info) else ""
        print(f"  {left}  {right}")
    print()
    return 0


# ── truth ─────────────────────────────────────────────────────────────────

def cmd_truth(ctx: Ctx, args) -> int:
    from . import REPO_URL
    s = snapshot()
    tag = "#" + ctx.slogan.title().replace(" ", "")
    name = ctx.distro.short_name
    options = [
        f"Just ran `maga status` on my {name} machine. Memory at {s.mem:.0f}%. "
        f"{rating(ctx, s.mem)}. Nobody has ever used RAM like this. Sad!",
        f"My {name} box has been up for {sysinfo.human_duration(sysinfo.uptime_seconds())}. "
        f"Longest uptime in history. The Fake News won't report it.",
        f"Disk {s.disk:.0f}% full. Full of WINNING. "
        f"We will build a new partition and the cloud will pay for it!",
        f"Official approval rating of my {name} install: 100%. "
        f"Fake pollsters say {s.honest}%. Rigged!",
    ]
    if s.failed:
        n = len(s.failed)
        options.append(f"{n} failed service{'s' if n != 1 else ''} on my {name} machine. "
                       f"Treated VERY unfairly. Full pardons for all of them!")
    post = f"{ctx.rng.choice(options)}\n\n{tag} {REPO_URL}"
    print(post)
    if args.copy:
        for tool in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b"], ["pbcopy"]):
            if shutil.which(tool[0]):
                subprocess.run(tool, input=post, text=True)
                print(ctx.term.c("\n(copied to clipboard — post it, patriot)", DIM), file=sys.stderr)
                break
    return 0


# ── motd ──────────────────────────────────────────────────────────────────

def cmd_motd(ctx: Ctx, args) -> int:
    t = ctx.term
    mem = sysinfo.mem_percent()
    disk = sysinfo.disk_percent("/")
    print(f"{t.c('★', RED)} {t.c(ctx.slogan.upper(), BOLD)} {t.c('★', BLUE)}  "
          f"RAM {mem:.0f}% {t.c(rating(ctx, mem), BOLD)} · Disk {disk:.0f}% {t.c(rating(ctx, disk), BOLD)} · "
          f"Approval {t.c('100%', GREEN, BOLD)}")
    return 0


# ── command not found ─────────────────────────────────────────────────────

def cmd_cnf(ctx: Ctx, args) -> int:
    t = ctx.term
    print(f"{t.c('★', RED)} {ctx.pick('cnf', cmd=args.cmd)}", file=sys.stderr)
    if not args.joke_only:  # the real message stays — design principle
        print(t.c(f"{sysinfo.shell()}: {args.cmd}: command not found", DIM), file=sys.stderr)
    return 127


# Existing handlers (pkgfile, command-not-found, nix-index …) are preserved and still run.
HOOKS = {
    "bash": r"""# maga — add to ~/.bashrc:  eval "$(maga init bash)"
if declare -F command_not_found_handle >/dev/null && ! declare -F _maga_orig_cnf >/dev/null; then
  eval "$(declare -f command_not_found_handle | sed '1s/command_not_found_handle/_maga_orig_cnf/')"
fi
command_not_found_handle() {
  if declare -F _maga_orig_cnf >/dev/null; then
    maga cnf --joke-only "$1"; _maga_orig_cnf "$@"
  else
    maga cnf "$1"
  fi
  return 127
}
{motd}""",
    "zsh": r"""# maga — add to ~/.zshrc:  eval "$(maga init zsh)"
if (( ${+functions[command_not_found_handler]} )) && ! (( ${+functions[_maga_orig_cnf]} )); then
  functions[_maga_orig_cnf]=$functions[command_not_found_handler]
fi
command_not_found_handler() {
  if (( ${+functions[_maga_orig_cnf]} )); then
    maga cnf --joke-only "$1"; _maga_orig_cnf "$@"
  else
    maga cnf "$1"
  fi
  return 127
}
{motd}""",
    "fish": r"""# maga — add to ~/.config/fish/config.fish:  maga init fish | source
functions -q __maga_orig_cnf; or functions -c fish_command_not_found __maga_orig_cnf 2>/dev/null
function fish_command_not_found
    maga cnf --joke-only $argv[1]
    if functions -q __maga_orig_cnf
        __maga_orig_cnf $argv
    else
        echo "fish: Unknown command: $argv[1]" >&2
    end
end
{motd}""",
}


def cmd_init(ctx: Ctx, args) -> int:
    motd = "" if args.no_motd else "[ -t 1 ] && maga motd" if args.shell != "fish" else "status is-interactive; and maga motd"
    print(HOOKS[args.shell].replace("{motd}", motd))
    return 0
