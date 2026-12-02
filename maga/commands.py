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
from .render import BLUE, BOLD, DIM, GREEN, ITALIC, RED, WHITE, YELLOW, Term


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
    print("  " + t.c("Next: maga briefing · maga doge · maga fetch · maga speech · maga --help", DIM))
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
    if args.dry_run or args.demo:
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
    cores = sysinfo.cores()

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
        n = len(s.failed)
        t.para(f"There {'is' if n == 1 else 'are'} {n} failed service{'' if n == 1 else 's'}. "
               f"{'It is' if n == 1 else 'They are'} not failed. Resting. Very hard workers, they needed a rest.")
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
        t.para(t.c("Your system is too healthy to be funny. See the full show: maga --demo blame", DIM))
        print()
        return 0
    if err:
        print("  " + t.c("Incident (real, unedited):", DIM))
        t.para(t.c(err, YELLOW), indent=4)
        print()
    if failed:
        u = failed[0]
        nick = ctx.pick("unit_nicknames", u=u.rsplit(".", 1)[0])
        t.para(f"The failure of {t.c(u, BOLD)} — some people call it {nick} — was not our fault.")
        print()
    t.para("After a long, very serious investigation, the best investigation, we have determined "
           "that the responsible party is " + t.c(ctx.pick("scapegoats"), BOLD, RED) + ".")
    print()
    t.para(t.c("The incident above is real. Look into it:", DIM))
    unit = failed[0] if failed else None
    print("  " + t.c("$ " + (f"journalctl -b -u {unit} -n 50" if unit else "journalctl -b -p err -n 30"), GREEN))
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
            tariff = t.c("0% (friend)", YELLOW)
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
    imported = adapter.foreign() if adapter else None
    if imported:
        t.para(f"{t.c(str(len(imported)), BOLD)} packages were imported from outside the repositories "
               f"(the AUR, mostly). No mirror. No paperwork. {t.c('145% tariff.', RED, BOLD)} "
               f"They get no official updates — your AUR helper is responsible for them:")
        print("  " + t.c(", ".join(imported[:8]) + (" ..." if len(imported) > 8 else ""), DIM))
        print("  " + t.c("$ pacman -Qm   # the full list, with versions", GREEN))
        print()
    from . import health
    age = health.mirror_age(adapter)
    if age is not None and age > 90:
        t.para(f"Your mirrorlist is {age:.0f} days old. Very old. Low-energy mirrors. Get new ones:")
        print("  " + t.c("$ sudo reflector --latest 20 --sort rate --save /etc/pacman.d/mirrorlist", GREEN))
        print()
    t.para(t.c("Your mirrors were not modified. Packages are still free. That's open source.", DIM))
    print()
    return 0


# ── drain ─────────────────────────────────────────────────────────────────

def cmd_drain(ctx: Ctx, args) -> int:
    t = ctx.term
    adapter = pkg.detect(ctx.distro)
    t.banner("Drain the Swamp", "Orphaned package report")
    if not adapter:
        t.para("No package manager. No swamp. No problem.")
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
        print("  " + t.c("~ ", RED) + name)
    if len(orphans) > args.limit:
        print("  " + t.c(f"... and {len(orphans) - args.limit} more.", DIM))
    print()
    t.para(t.c(ctx.phrases["orphans_footer"], DIM))
    if adapter.remove_orphans_cmd():
        print("  " + t.c("To drain for real: ", GREEN, BOLD) + t.c(adapter.remove_orphans_cmd(), GREEN))
        print()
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
    from . import health
    exposed = [l for l in health.listeners() if l.exposed]
    if exposed:
        print("  " + t.c(f"Open to the network ({len(exposed)}):", BOLD))
        for l in exposed[:12]:
            print(f"    {t.c(f'{l.proto}/{l.port}', BOLD):<22} {l.addr:<16} {t.c(l.process, DIM)}")
        print()
    else:
        print("  " + t.c("Nothing listens on the network. Only localhost. Very secure.", DIM))
        print()
    if active:
        t.para("We built a wall. A big, beautiful wall. And the packets are paying for it.")
    elif active is None:
        t.para("The wall is classified. Only root may see the wall. Run with sudo for full transparency.")
    else:
        t.para(t.c("There is no wall. Wide open." + (" And the ports above are reachable." if exposed else ""), BOLD)
               + " We will build the wall. Next week. Two weeks, maybe.")
        print("  " + t.c("Fix: ", GREEN, BOLD) + t.c("sudo ufw enable   # or: firewalld, nftables", GREEN))
    print()
    return 0


# ── pardon ────────────────────────────────────────────────────────────────

def cmd_pardon(ctx: Ctx, args) -> int:
    t = ctx.term
    failed = sysinfo.failed_units(strict=True)
    t.banner("Presidential Pardons", "Failed systemd units")
    if failed is None:
        t.para("No running systemd to ask. A very independent system. We respect that. "
               "(Failed units could not be determined.)")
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
        reason = sysinfo.unit_result(u)
        if reason:
            print("      " + t.c(f"Charge: {reason}", DIM))
        print("      " + t.c(f"$ journalctl -b -u {u} -n 30", GREEN))
    print()
    t.para(t.c("Pardons are symbolic. The unit is still failed. After fixing it: "
               "sudo systemctl restart <unit>  ·  or forget it: sudo systemctl reset-failed", DIM))
    print()
    return 0


# ── approval ──────────────────────────────────────────────────────────────

def cmd_approval(ctx: Ctx, args) -> int:
    t = ctx.term
    s = snapshot()
    t.banner("Approval Rating", ctx.slogan)
    print(f"  Official approval:     {t.c('100%', BOLD, GREEN)}  {t.bar(100)}")
    print(f"  Fake News pollsters:   {t.c(f'{s.honest:>3}%', DIM)}  {t.bar(s.honest)}")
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
    rows = [(winner, 100 - sum(shares))] + sorted(zip(others, shares), key=lambda r: -r[1])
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

    m = TIMESTAMP.match(line)  # keep the timestamp readable (and out of the IPv6 regex)
    head, body = (line[: m.end()], line[m.end():]) if m else ("", line)
    body = re.sub(r"\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b", bar, body, flags=re.I)              # MAC
    body = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", bar, body)                                   # IPv4
    body = re.sub(r"(?<![\w:])(?:[0-9a-f]{1,4}:){7}[0-9a-f]{1,4}(?![\w:])", bar, body, flags=re.I)  # IPv6
    body = re.sub(r"(?<![\w:])(?:[0-9a-f]{1,4}:)*[0-9a-f]{0,4}::(?:[0-9a-f]{1,4}:?)*", bar, body, flags=re.I)
    body = re.sub(r"\b[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}\b", bar, body, flags=re.I)
    body = re.sub(r"\b[0-9a-f]{16,}\b", bar, body, flags=re.I)                                 # long hex
    for secret in sorted({x for x in secrets if x and len(x) >= 2}, key=len, reverse=True):
        body = re.sub(rf"(?<![\w-]){re.escape(secret)}(?![\w-])", BLOCK * len(secret), body, flags=re.I)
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
    secrets = sysinfo.secrets()
    for line in lines:
        print("  " + redact(line, ctx.rng, secrets))
    print()
    print("  " + t.c(f" {header} ", BOLD, WHITE, "41"))
    print()
    source = "dmesg" if sysinfo.LOG_SOURCE == "dmesg" else "journalctl -b"
    t.para(t.c("Hostname, user, IPs, MACs and IDs are actually redacted — safe-ish to screenshot. "
               f"Unredacted originals: {source}", DIM))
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

# The cap is classic dense ASCII art. The shape is geometry (a structured crown in
# three-quarter view, a brim pointing at you); each character cell is supersampled and the
# character is picked by coverage (where the shape sits in the cell) and by lighting.
CAP_WIDTH = 50
CAP_ROWS = 13
CAP_COLORS = {"R": 160, "D": 124, "S": 88, "N": 88, "B": 160, "E": 196, "U": 88, "K": 88}  # xterm-256
CAP_LIGHT = {"R": 0.95, "D": 0.6, "S": 0.4, "N": 0.2, "B": 0.8, "E": 1.0, "U": 0.4, "K": 0.25}
CAP_TEXT_ROWS = {5: 0, 6: 1}  # cell row -> text line
CAP_TEXT_CENTER = 25


def cap_region(px: float, py: float) -> str | None:
    """Which part of the cap is at this point (y grows downwards, 2 units per text row)."""
    cx, cy, rx, ry, power = 21.0, 20.5, 18.5, 18.0, 2.5   # crown: upper half of a superellipse
    bx, by, brx, bry = 33.0, 20.6, 16.5, 4.6               # brim: flat ellipse, pushed forward
    nx, ny = (px - cx) / rx, (py - cy) / ry
    if ((px - bx) / brx) ** 2 + ((py - by) / bry) ** 2 <= 1 and (py >= by - 1.6 or py > cy):
        return ("E" if py >= by - 1.0 else "B") if py < by else "U"
    if py <= cy and abs(nx) ** power + abs(ny) ** power <= 1:
        if abs(px - cx - 1) < 1.2 and ny < -0.93:
            return "K"                                          # button
        if -0.50 <= nx < -0.45 and ny > -0.93:
            return "N"                                          # seam
        return "S" if nx < -0.80 else "D" if nx < -0.50 else "R"
    return None


def _cap_cells() -> list[list[tuple[str, str]]]:
    """(char, region) per cell. Computed once."""
    grid = []
    sx, sy = 4, 8  # samples per cell
    for row in range(CAP_ROWS):
        line = []
        for col in range(CAP_WIDTH):
            hits, top, bottom, light, regions = 0, 0, 0, 0.0, {}
            for j in range(sy):
                for i in range(sx):
                    r = cap_region(col + (i + 0.5) / sx, 2 * row + 2 * (j + 0.5) / sy)
                    if r:
                        hits += 1
                        light += CAP_LIGHT[r]
                        regions[r] = regions.get(r, 0) + 1
                        if j < sy // 2:
                            top += 1
                        else:
                            bottom += 1
            cov = hits / (sx * sy)
            if cov < 0.08:
                line.append((" ", ""))
                continue
            region = max(regions, key=regions.get)
            lum = light / hits
            if cov < 0.45:  # edges: where in the cell is the shape?
                ch = "." if bottom > 2 * top else "`" if top > 2 * bottom else ":"
                if cov > 0.28:
                    ch = {".": ",", "`": "'", ":": ";"}[ch]
            elif cov < 0.85:
                ch = ("y" if lum > 0.6 else "j") if bottom > 1.6 * top else \
                     ("7" if lum > 0.6 else "?") if top > 1.6 * bottom else "I"
            else:
                ch = "$" if lum > 0.85 else "S" if lum > 0.55 else "I" if lum > 0.32 else "i"
            line.append((ch, region))
        grid.append(line)
    return grid


CAP_CELLS = _cap_cells()


def cap_art(t: Term, distro_name: str) -> list[str]:
    name = distro_name.upper()
    texts = [f"MAKE {name}" if len(name) <= 14 else name[:19], "GREAT AGAIN"]
    lines = []
    for row, cells in enumerate(CAP_CELLS):
        text = f" {texts[CAP_TEXT_ROWS[row]]} " if row in CAP_TEXT_ROWS else ""
        start = CAP_TEXT_CENTER - len(text) // 2
        out = []
        for col, (ch, region) in enumerate(cells):
            if text and start <= col < start + len(text):
                out.append(t.c(text[col - start], BOLD, "97"))
            elif region:
                out.append(t.c(ch, f"38;5;{CAP_COLORS[region]}"))
            else:
                out.append(ch)
        lines.append("".join(out))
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
        row("Approval", t.c("100%", BOLD, GREEN),
            "even the fake news admits it" if s.honest >= 95 else f"fake news says {s.honest}%"),
        "" if t.color else None,
        t.c("███", RED) + t.c("███", WHITE) + t.c("███", BLUE) + t.c("███", RED)
        + t.c("███", WHITE) + t.c("███", BLUE),
    ]
    if not t.color:
        info = info[:-2]
    info = [line for line in info if line is not None]
    art = cap_art(t, ctx.distro.short_name)
    art_width = CAP_WIDTH
    if sys.stdout.isatty() and shutil.get_terminal_size((120, 24)).columns < 100:  # too narrow for hat + info side by side
        art, art_width = [], 0
    print()
    for i in range(max(len(art), len(info))):
        left = art[i] if i < len(art) else " " * art_width
        right = info[i] if i < len(info) else ""
        print(f"  {left}  {right}" if art_width else f"  {right}")
    print()
    return 0


# ── truth ─────────────────────────────────────────────────────────────────

def cmd_truth(ctx: Ctx, args) -> int:
    from . import REPO_URL
    s = snapshot()
    adapter = pkg.detect(ctx.distro)
    count = adapter.count() if adapter else None
    fields = dict(
        name=ctx.distro.short_name, mem=round(s.mem), disk=round(s.disk), cpu=round(s.cpu),
        mem_rating=rating(ctx, s.mem), cpu_rating=rating(ctx, s.cpu), honest=s.honest,
        uptime=sysinfo.human_duration(sysinfo.uptime_seconds()), kernel=sysinfo.kernel(),
        procs=sysinfo.process_count(), load=f"{sysinfo.loadavg()[0]:.2f}", cores=sysinfo.cores(),
        packages=f"{count:,}" if count else "",
    )
    options = [tpl for tpl in ctx.phrases["truth_templates"] if count or "{packages}" not in tpl]
    if s.failed:
        n = len(s.failed)
        options.append(f"{n} failed service{'s' if n != 1 else ''} on my {{name}} machine "
                       f"({s.failed[0]}). Treated VERY unfairly. Full pardons for all!")
    tag = "#" + ctx.slogan.title().replace(" ", "")
    post = f"{ctx.rng.choice(options).format(**fields)}\n\n{tag} {REPO_URL}"
    print(post)
    if args.copy:
        for tool in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b"], ["pbcopy"]):
            if shutil.which(tool[0]):
                subprocess.run(tool, input=post, text=True)
                print(ctx.term.c("\n(copied to clipboard — post it, patriot)", DIM), file=sys.stderr)
                break
        else:
            print(ctx.term.c("\n(no clipboard tool found: install wl-clipboard or xclip)", DIM), file=sys.stderr)
    return 0


# ── rally ─────────────────────────────────────────────────────────────────

def _proc_cpu_ticks() -> dict[int, tuple[str, int]]:
    out = {}
    try:
        pids = os.listdir("/proc")
    except OSError:
        return out
    for pid in pids:
        if not pid.isdigit():
            continue
        try:
            raw = Path(f"/proc/{pid}/stat").read_text()
            name = raw[raw.index("(") + 1: raw.rindex(")")]
            fields = raw[raw.rindex(")") + 2:].split()
            out[int(pid)] = (name, int(fields[11]) + int(fields[12]))
        except (OSError, ValueError, IndexError):
            continue
    return out


def top_speakers(interval: float, n: int = 5) -> list[tuple[str, float]]:
    a = _proc_cpu_ticks()
    time.sleep(interval)
    b = _proc_cpu_ticks()
    hz = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
    usage = [(name, 100.0 * (ticks - a[pid][1]) / hz / interval)
             for pid, (name, ticks) in b.items() if pid in a and ticks > a[pid][1]]
    return sorted(usage, key=lambda x: -x[1])[:n]


def cmd_rally(ctx: Ctx, args) -> int:
    t = ctx.term
    live = sys.stdout.isatty() and args.seconds > 0
    frames = max(1, args.seconds) if live else 1
    chants = ctx.phrases["rally_chants"]
    peak = 0
    for i in range(frames):
        speakers = top_speakers(1.0 if live else 0.5)
        crowd = sysinfo.process_count()
        peak = max(peak, crowd)
        if live and i:
            print("\033[H\033[J", end="")
        t.banner(f"{ctx.distro.short_name} Rally · LIVE", "Crowd size measured in PIDs")
        print(f"  Crowd:  {t.c(f'{crowd:,}', BOLD)} processes   {t.bar(min(100, crowd / 6))}")
        print()
        print("  " + t.c("On stage right now:", DIM))
        for name, pct in speakers or [("nobody — very peaceful", 0.0)]:
            print(f"    {t.c('★', RED)} {name:<20}{pct:5.1f}% CPU  {t.c(rating(ctx, min(pct, 100)), BOLD)}")
        print()
        print("  " + t.c(chants[i % len(chants)].upper(), BOLD, RED))
        print()
    t.para(f"Biggest crowd ever: {peak:,} PIDs. The media will say {max(1, peak // 3):,}. Look at the pictures.")
    print()
    return 0


# ── debate ────────────────────────────────────────────────────────────────

def candidate_stats(name: str) -> tuple[str | None, int, str]:
    path = shutil.which(name)
    if not path:
        return None, 0, ""
    size = os.path.getsize(os.path.realpath(path))
    rc, out = sysinfo.run([path, "--version"], timeout=3, merge=True)
    version = out.strip().splitlines()[0][:60] if rc == 0 and out.strip() else ""
    return path, size, version


def cmd_debate(ctx: Ctx, args) -> int:
    t = ctx.term
    a, b = args.a, args.b
    t.banner(f"{a} vs. {b}", "The great debate · judged by binary size")
    stats = {name: candidate_stats(name) for name in (a, b)}
    for name, (path, size, version) in stats.items():
        if path:
            print(f"  {t.c(name, BOLD):<20} {size / 1024:>9,.0f} KiB  {t.c(version or path, DIM)}")
        else:
            print(f"  {t.c(name, BOLD):<20} {t.c('did not show up', RED)}")
    print()
    present = [n for n in (a, b) if stats[n][0]]
    if not present:
        t.para("Neither candidate showed up. Low energy. Debate cancelled. Ratings would have been huge.")
        print()
        return 0
    if len(present) == 1:
        winner, loser = present[0], (b if present[0] == a else a)
        t.para(f"{t.c(winner, BOLD)} wins by forfeit. {loser} is not even installed. Didn't have the stamina.")
        print()
        return 0
    winner, loser = sorted((a, b), key=lambda n: -stats[n][1])
    ratio = stats[winner][1] / max(1, stats[loser][1])
    nick = ctx.pick("unit_nicknames", u=loser)
    t.para(f"{t.c(winner, BOLD, GREEN)} wins. A tremendous binary, {ratio:.1f}x bigger. "
           f"Bigger binary, bigger ideas. {nick} should concede. It won't.")
    print()
    t.para(t.c("Judging criterion: file size on disk. As scientific as any debate.", DIM))
    print()
    return 0


# ── motd ──────────────────────────────────────────────────────────────────

def cmd_motd(ctx: Ctx, args) -> int:
    t = ctx.term
    mem = sysinfo.mem_percent()
    disk = sysinfo.disk_percent("/")
    print(f"{t.c('★', RED)} {t.c(ctx.slogan.upper(), BOLD)} {t.c('★', BLUE)}  "
          f"RAM {mem:.0f}% {t.c(rating(ctx, mem), BOLD)} · Disk {disk:.0f}% · "
          f"Approval {t.c('100%', GREEN, BOLD)}")
    return 0


# ── command not found ─────────────────────────────────────────────────────

def path_executables() -> list[str]:
    names: set[str] = set()
    for d in os.environ.get("PATH", "").split(os.pathsep):
        try:
            names.update(e.name for e in os.scandir(d) if e.is_file() and os.access(e.path, os.X_OK))
        except OSError:
            continue
    return sorted(names)


def cnf_line(ctx: Ctx, cmd: str) -> str:
    special = ctx.phrases.get("cnf_special", {})
    if cmd in special:
        return special[cmd]
    import difflib
    if 2 <= len(cmd) <= 30:
        matches = difflib.get_close_matches(cmd, path_executables(), n=8, cutoff=0.65)
        if matches:  # real data: an actual executable on this system
            # Swapped letters (gti -> git) are the most common typo: prefer anagrams.
            best = next((m for m in matches if sorted(m) == sorted(cmd)), matches[0])
            return ctx.pick("cnf_suggest", cmd=cmd, match=best)
    return ctx.pick("cnf", cmd=cmd)


REAL_CNF = {
    "bash": "bash: {cmd}: command not found",
    "zsh": "zsh: command not found: {cmd}",
    "fish": "fish: Unknown command: {cmd}",
}


def cmd_cnf(ctx: Ctx, args) -> int:
    t = ctx.term
    print(f"{t.c('★', RED)} {cnf_line(ctx, args.cmd)}", file=sys.stderr)
    if not args.joke_only:  # the real message stays — design principle
        shell = args.shell or sysinfo.shell()
        real = REAL_CNF.get(shell, shell + ": {cmd}: command not found").format(cmd=args.cmd)
        print(t.c(real, DIM), file=sys.stderr)
    return 127


# Guards: the hook does nothing funny if `maga` is gone (no recursion), and never recurses
# into itself. Existing handlers (pkgfile, command-not-found, nix-index …) keep running.
HOOKS = {
    "bash": r"""# maga — add to ~/.bashrc:  eval "$(maga init bash)"
if declare -F command_not_found_handle >/dev/null && ! declare -F _maga_orig_cnf >/dev/null \
   && ! declare -f command_not_found_handle | grep -q 'maga cnf'; then
  eval "$(declare -f command_not_found_handle | sed '1s/command_not_found_handle/_maga_orig_cnf/')"
fi
command_not_found_handle() {
  local joke=""
  if [ -z "${_MAGA_CNF:-}" ] && command -v maga >/dev/null 2>&1; then joke=1; fi
  if declare -F _maga_orig_cnf >/dev/null; then
    [ -n "$joke" ] && _MAGA_CNF=1 maga cnf --shell bash --joke-only -- "$1"
    _maga_orig_cnf "$@"
  elif [ -n "$joke" ]; then
    _MAGA_CNF=1 maga cnf --shell bash -- "$1"
  else
    printf 'bash: %s: command not found\n' "$1" >&2
  fi
  return 127
}
{react}{motd}""",
    "zsh": r"""# maga — add to ~/.zshrc:  eval "$(maga init zsh)"
if (( ${+functions[command_not_found_handler]} )) && ! (( ${+functions[_maga_orig_cnf]} )) \
   && [[ $functions[command_not_found_handler] != *"maga cnf"* ]]; then
  functions[_maga_orig_cnf]=$functions[command_not_found_handler]
fi
command_not_found_handler() {
  local joke=""
  if [[ -z "${_MAGA_CNF:-}" ]] && (( ${+commands[maga]} || ${+functions[maga]} )); then joke=1; fi
  if (( ${+functions[_maga_orig_cnf]} )); then
    [[ -n "$joke" ]] && _MAGA_CNF=1 maga cnf --shell zsh --joke-only -- "$1"
    _maga_orig_cnf "$@"
  elif [[ -n "$joke" ]]; then
    _MAGA_CNF=1 maga cnf --shell zsh -- "$1"
  else
    print -u2 "zsh: command not found: $1"
  fi
  return 127
}
{react}{motd}""",
    "sh": r"""# maga — POSIX sh (dash, busybox, ksh): add to ~/.profile:  eval "$(maga init sh)"
# POSIX sh has no command-not-found hook, so this is the greeting only.
{motd}""",
    "fish": r"""# maga — add to ~/.config/fish/config.fish:  maga init fish | source
# fish defines its own handler at the first prompt, so we hook in there and wrap whatever it set up.
function __maga_cnf_setup --on-event fish_prompt
    functions -e __maga_cnf_setup
    if functions -q fish_command_not_found; and not functions -q __maga_orig_cnf
        if not functions fish_command_not_found | string match -q '*maga cnf*'
            functions -c fish_command_not_found __maga_orig_cnf
        end
    end
    function fish_command_not_found
        if not set -q _MAGA_CNF; and command -q maga
            _MAGA_CNF=1 maga cnf --shell fish --joke-only -- $argv[1]
        end
        if functions -q __maga_orig_cnf
            __maga_orig_cnf $argv
        else
            echo "fish: Unknown command: $argv[1]" >&2
        end
    end
end
{react}{motd}""",
}

# Reactions: after every command, comment on failures (and on very long successes).
# The real output and $? are untouched; the comment comes after, on stderr.
REACT = {
    "bash": r"""_maga_react() {
  local rc=$? line num ts cmd now
  line=$(HISTTIMEFORMAT='%s ' builtin history 1 2>/dev/null) || return $rc
  read -r num ts cmd <<<"$line"
  if [ -n "$num" ] && [ "$num" != "${_maga_hist:-}" ]; then
    _maga_hist=$num
    now=${EPOCHSECONDS:-$(date +%s)}
    case $ts in ''|*[!0-9]*) ts=$now ;; esac
    if { [ "$rc" -ne 0 ] && [ "$rc" -ne 127 ]; } || [ $((now - ts)) -ge 10 ]; then
      command -v maga >/dev/null 2>&1 && maga react --rc "$rc" --duration "$((now - ts))" -- "$cmd"
    fi
  fi
  return $rc
}
_maga_hist=$(builtin history 1 2>/dev/null | awk '{print $1}')
if [[ "$(declare -p PROMPT_COMMAND 2>/dev/null)" == "declare -a"* ]]; then
  [[ " ${PROMPT_COMMAND[*]} " == *" _maga_react "* ]] || PROMPT_COMMAND=(_maga_react "${PROMPT_COMMAND[@]}")
else
  [[ "${PROMPT_COMMAND:-}" == *_maga_react* ]] || PROMPT_COMMAND="_maga_react${PROMPT_COMMAND:+;$PROMPT_COMMAND}"
fi
""",
    "zsh": r"""zmodload zsh/datetime 2>/dev/null
_maga_preexec() { _maga_cmd=$1; _maga_t0=$EPOCHSECONDS; }
_maga_precmd() {
  local rc=$?
  [[ -z "${_maga_cmd:-}" ]] && return $rc
  local d=$(( EPOCHSECONDS - _maga_t0 ))
  if (( (rc != 0 && rc != 127) || d >= 10 )) && (( ${+commands[maga]} || ${+functions[maga]} )); then
    maga react --rc $rc --duration $d -- "$_maga_cmd"
  fi
  _maga_cmd=
  return $rc
}
preexec_functions=(${preexec_functions:#_maga_preexec} _maga_preexec)
precmd_functions=(_maga_precmd ${precmd_functions:#_maga_precmd})
""",
    "fish": r"""function __maga_react --on-event fish_postexec
    set -l rc $status
    set -l d (math --scale=0 "$CMD_DURATION / 1000")
    if begin; test $rc -ne 0; and test $rc -ne 127; end; or test $d -ge 10
        command -q maga; and maga react --rc $rc --duration $d -- $argv[1]
    end
end
""",
}



def cmd_init_extra(ctx: Ctx, args) -> int | None:
    """Non-shell integrations: sudo, pacman, apt."""
    import shutil as _sh
    exe = _sh.which("maga") or "/usr/bin/maga"
    if args.shell == "sudo":
        print(sudo_snippet(ctx), end="")
    elif args.shell == "sudo-lecture":
        print(ctx.phrases["sudo"]["lecture"], end="")
    elif args.shell == "pacman":
        print("# Save each block as its own file in /etc/pacman.d/hooks/ (AUR package: already installed).\n")
        for event, op in (("upgrade", "Upgrade"), ("install", "Install"), ("remove", "Remove")):
            print(PACMAN_HOOK.format(event=event, operation=op, exe=exe))
    elif args.shell == "apt":
        print("# maga for apt. Install: maga init apt | sudo tee /etc/apt/apt.conf.d/99maga")
        print(f'DPkg::Post-Invoke {{ "if [ -x {exe} ]; then {exe} hook apt </dev/null || true; fi"; }};')
    else:
        return None
    return 0


def cmd_init(ctx: Ctx, args) -> int:
    extra = cmd_init_extra(ctx, args)
    if extra is not None:
        return extra
    if args.no_motd:
        motd = "" if args.shell != "sh" else ": # nothing to do without the greeting"
    elif args.shell == "fish":
        motd = "if status is-interactive; and command -q maga; maga motd; end"
    else:  # `if` (not `&&`) so a non-TTY shell with `set -e` doesn't die on rc 1
        motd = "if [ -t 1 ] && command -v maga >/dev/null 2>&1; then maga motd; fi"
    react = "" if args.no_react or args.shell == "sh" else REACT[args.shell]
    print(HOOKS[args.shell].replace("{react}", react).replace("{motd}", motd))
    return 0


# ── briefing (the actually useful part) ───────────────────────────────────

ICONS = {"ok": ("✔", GREEN), "info": ("•", BLUE), "warn": ("!", YELLOW), "crit": ("✖", RED)}


def spin(ctx: Ctx, key: str, level: str) -> str:
    options = ctx.phrases.get("spin", {}).get(key, {})
    choices = options.get(level) or options.get("warn") or options.get("ok") or [""]
    return ctx.rng.choice(choices)


def render_finding(ctx: Ctx, f, verbose: bool = True) -> None:
    t = ctx.term
    icon, color = ICONS[f.level]
    if not verbose:
        print(f"  {t.c(icon, color)} {t.c(f.fact, DIM)}")
        return
    print(f"  {t.c(icon, color, BOLD)} {t.c(spin(ctx, f.key, f.level), BOLD)}")
    t.para(f.fact, indent=4)
    for line in f.details:
        print("      " + t.c(line, DIM))
    if f.fix:
        print("    " + t.c("Fix: ", GREEN, BOLD) + t.c(f.fix, GREEN))
    print()


def cmd_briefing(ctx: Ctx, args) -> int:
    from . import health
    findings = health.briefing(ctx.distro, firewall_status())
    worst = max((health.LEVELS.index(f.level) for f in findings), default=0)
    rc = 1 if worst == 3 else 0
    if args.json:
        print(json.dumps({"slogan": ctx.slogan, "worst": health.LEVELS[worst],
                          "findings": [f.as_dict() for f in findings]}, indent=2, ensure_ascii=False))
        return rc
    t = ctx.term
    t.banner("Presidential Daily Briefing", f"{ctx.distro.pretty_name} · top secret · for your eyes only")
    problems = [f for f in findings if f.level != "ok"]
    for f in problems:
        render_finding(ctx, f)
    oks = [f for f in findings if f.level == "ok"]
    if oks:
        print("  " + t.c("Also great, believe me:", DIM))
        for f in oks:
            render_finding(ctx, f, verbose=False)
        print()
    verdict = "crit" if worst == 3 else "warn" if worst == 2 else "ok"
    t.para(t.c(ctx.phrases["briefing_verdict"][verdict], BOLD))
    print()
    return rc


# ── doge: Department of Gigabyte Efficiency ───────────────────────────────

def cmd_doge(ctx: Ctx, args) -> int:
    from . import health
    t = ctx.term
    adapter = pkg.detect(ctx.distro)
    t.banner("DOGE", "Department of Gigabyte Efficiency · audit report")
    t.para(ctx.pick("doge_intro"))
    print()
    items = [w for w in health.waste(adapter) if w.size is None or w.size > 0]
    if not items:
        t.para("No waste found. Zero. The most efficient system in history.")
        print()
        return 0
    total = sum(w.size or 0 for w in items)
    for w in items:
        size = health.human_bytes(w.size) if w.size is not None else "?"
        bar = t.bar(100 * (w.size or 0) / total if total else 0, 10)
        note = t.c(f"  ({w.note})", DIM) if w.note else ""
        print(f"  {size:>10}  {bar}  {t.c(w.name, BOLD)}{note}")
        print(f"  {'':>10}              {t.c('$ ' + w.fix, GREEN)}")
    print()
    print(f"  {t.c('Total waste found:', BOLD)} {t.c(health.human_bytes(total), BOLD, RED)}"
          + t.c(f"  — that's {total / 2 ** 30 * 0.25:,.2f} dollars of SSD. Huge savings.", DIM))
    print()
    t.para(t.c(ctx.pick("doge_outro"), DIM))
    print()
    return 0


# ── react: your shell's failures, commented ───────────────────────────────

PREFIXES = {"sudo", "doas", "run0", "env", "time", "nice", "nohup", "command", "exec", "builtin", "noglob"}


def real_command(cmdline: str) -> str:
    """First word of the command that actually ran: `sudo env X=1 pacman -Syu` -> `pacman`."""
    for word in cmdline.split():
        if "=" in word and not word.startswith("-") or word in PREFIXES or word.startswith("-"):
            continue
        return os.path.basename(word)
    return ""


def human_duration_short(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} seconds"
    m, s = divmod(seconds, 60)
    if m < 60:
        return f"{m} minute{'s' if m != 1 else ''}" + (f" {s} seconds" if s and m < 5 else "")
    h, m = divmod(m, 60)
    return f"{h} hour{'s' if h != 1 else ''} {m} minutes"


def react_line(ctx: Ctx, rc: int, duration: int, cmdline: str, slow: int = 10) -> str | None:
    """The one-liner for a finished command, or None if it deserves no comment."""
    r = ctx.phrases["react"]
    cmd = real_command(cmdline)
    dur = human_duration_short(duration)
    if rc == 0:
        if duration >= slow and cmd not in r["ignore_slow"]:
            return ctx.rng.choice(r["slow_ok"]).format(dur=dur)
        return None
    if rc == 127:                       # handled by the command-not-found hook
        return None
    if rc == 1 and cmd in r["ignore_fail"]:
        return None                     # "no match" is not a failure
    if rc in (130, 131):
        return ctx.rng.choice(r["interrupted"])
    if rc == 126:
        return ctx.rng.choice(r["denied"])
    if rc in (137, 143):
        return ctx.rng.choice(r["killed"]).format(rc=rc)
    if rc in (134, 136, 139):
        return ctx.rng.choice(r["segfault"])
    if rc == 148:                       # Ctrl-Z
        return None
    if duration >= slow and cmd not in r["ignore_slow"]:
        return ctx.rng.choice(r["slow_fail"]).format(dur=dur)
    if cmd in r["commands"] and ctx.rng.random() < 0.7:
        return ctx.rng.choice(r["commands"][cmd]).format(rc=rc)
    return ctx.rng.choice(r["fail"]).format(rc=rc)


def cmd_react(ctx: Ctx, args) -> int:
    rc = args.rc
    line = react_line(ctx, args.rc, args.duration, " ".join(args.cmdline),
                      slow=int(ctx.cfg.get("react", {}).get("slow_seconds", 10)))
    if line:
        t = ctx.term
        print(t.c("★ ", RED) + t.c(line, ITALIC, DIM), file=sys.stderr)
    return 0


# ── hook: package manager transactions, commented ─────────────────────────

def cmd_hook(ctx: Ctx, args) -> int:
    h = ctx.phrases["hooks"]
    names = [l.strip() for l in sys.stdin.read().split()] if not sys.stdin.isatty() else []
    n = len(names)
    shown = ", ".join(names[:3]) + (f" and {n - 3} more" if n > 3 else "")
    lines = []
    if args.event in ("upgrade", "install", "remove"):
        key = f"pacman_{args.event}"
        if n:
            lines.append(ctx.rng.choice(h[key]).format(n=n, names=shown))
        if args.event != "remove":
            if any(re.fullmatch(r"linux(-lts|-zen|-hardened|-rt)?", x) for x in names):
                lines.append(h["kernel"])
            if any(x.startswith("nvidia") for x in names):
                lines.append(h["nvidia"])
    elif args.event == "apt":
        lines.append(ctx.rng.choice(h["apt"]))
    for line in lines:
        print(f"★ {line}")
    return 0  # a comment must never fail a transaction


PACMAN_HOOK = """# maga: {event} commentary. Install to /etc/pacman.d/hooks/maga-{event}.hook
[Trigger]
Operation = {operation}
Type = Package
Target = *

[Action]
Description = The President comments on this {event}...
When = PostTransaction
Exec = {exe} hook {event}
NeedsTargets
"""


def sudo_snippet(ctx: Ctx) -> str:
    s = ctx.phrases["sudo"]
    q = lambda v: v.replace("\\\\", "\\\\\\\\").replace('"', '\\\\"')  # noqa: E731
    return (
        "# maga for sudo. Install SAFELY (a broken sudoers file locks you out of sudo):\n"
        "#   maga init sudo > /tmp/maga.sudoers && sudo visudo -cf /tmp/maga.sudoers \\\\\n"
        "#     && sudo install -m 440 /tmp/maga.sudoers /etc/sudoers.d/maga\n"
        "#   maga init sudo-lecture | sudo install -Dm644 /dev/stdin /etc/maga/sudo-lecture.txt\n"
        "# Remove: sudo rm /etc/sudoers.d/maga\n"
        f'Defaults passprompt="{q(s["passprompt"])}"\n'
        "Defaults passprompt_override\n"
        f'Defaults badpass_message="{q(s["badpass"])}"\n'
        "Defaults lecture=always\n"
        "Defaults lecture_file=/etc/maga/sudo-lecture.txt\n"
    )
