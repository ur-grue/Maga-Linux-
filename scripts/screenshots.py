#!/usr/bin/env python3
"""Render README screenshots: runs maga in --demo mode, converts ANSI to HTML,
then screenshots with Playwright (node). Usage: python3 scripts/screenshots.py"""

import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "img"
BUILD = ROOT / "build" / "shots"

FG = {"31": "#ff5f5f", "34": "#6ea8ff", "97": "#ffffff", "33": "#f0c674", "32": "#8ae234"}
BG = {"41": "#c4161c", "44": "#1c3f94", "47": "#e8e8e8"}

SHOTS = {
    "briefing": [["briefing"]],
    "doge": [["doge"]],
    "fetch": [["fetch"]],
    "status": [["status"]],
    "speech": [["speech"]],
    "classified": [["classified", "-n", "7"]],
    "shell": [["motd"], ["!gti"],
              ["?git push", "1", "0", " ! [rejected]        main -> main (fetch first)\n"
                                     "error: failed to push some refs to 'github.com:you/dotfiles.git'"],
              ["!apt"],
              ["?cargo build --release", "0", "95",
               "   Compiling hyprland-rs v0.4.0\n    Finished `release` profile [optimized] target(s) in 1m 35s"],
              ["?make", "130", "2", "make: *** [Makefile:12: all] Interrupt"]],
    "blame": [["blame"], ["pardon"]],
}


def xterm256(n: int) -> str:
    base = ["#000000", "#cd3131", "#0dbc79", "#e5e510", "#2472c8", "#bc3fbc", "#11a8cd", "#e5e5e5",
            "#666666", "#f14c4c", "#23d18b", "#f5f543", "#3b8eea", "#d670d6", "#29b8db", "#ffffff"]
    if n < 16:
        return base[n]
    if n < 232:
        n -= 16
        steps = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (steps[n // 36], steps[n // 6 % 6], steps[n % 6])
    v = 8 + (n - 232) * 10
    return "#%02x%02x%02x" % (v, v, v)


def style_for(codes: list[str]) -> str:
    style, i = [], 0
    while i < len(codes):
        c = codes[i]
        if c in ("38", "48") and i + 2 < len(codes) and codes[i + 1] == "5":
            prop = "color" if c == "38" else "background"
            style.append(f"{prop}:{xterm256(int(codes[i + 2]))}")
            i += 3
            continue
        if c in FG: style.append(f"color:{FG[c]}")
        if c in BG: style.append(f"background:{BG[c]}")
        if c == "1": style.append("font-weight:700")
        if c == "2": style.append("opacity:.55")
        if c == "3": style.append("font-style:italic")
        i += 1
    return ";".join(style)


def ansi_to_html(text: str) -> str:
    out, open_span = [], False
    for part in re.split(r"(\x1b\[[0-9;]*m)", text):
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if m:
            if open_span:
                out.append("</span>")
                open_span = False
            codes = m.group(1).split(";")
            if codes not in (["0"], [""]):
                out.append(f'<span style="{style_for(codes)}">')
                open_span = True
        else:
            out.append(html.escape(part))
    if open_span:
        out.append("</span>")
    return "".join(out)


def run(args: list[str], seed: int) -> str:
    if args[0].startswith("?"):  # simulated command: its real output, then the reaction
        cmd, rc, dur, output = args[0][1:], args[1], args[2], args[3]
        p = subprocess.run([sys.executable, "-m", "maga", "--color", "always", "--seed", str(seed),
                            "react", "--rc", rc, "--duration", dur, "--", *cmd.split()],
                           cwd=ROOT, capture_output=True, text=True)
        return output + "\n" + p.stderr
    if args[0].startswith("!"):  # simulated command-not-found
        args = ["cnf", "--", args[0][1:]]
        p = subprocess.run([sys.executable, "-m", "maga", "--demo", "--color", "always", "--seed", str(seed), *args],
                           cwd=ROOT, capture_output=True, text=True)
        return p.stderr
    p = subprocess.run([sys.executable, "-m", "maga", "--demo", "--color", "always", "--seed", str(seed), *args],
                       cwd=ROOT, capture_output=True, text=True)
    return p.stdout


PAGE = """<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#11131a;padding:28px;display:inline-block}}
.win{{background:#1a1d27;border-radius:12px;box-shadow:0 18px 50px rgba(0,0,0,.55);overflow:hidden;
     border:1px solid #2b3040;min-width:760px}}
.bar{{height:34px;background:#232736;display:flex;align-items:center;padding:0 14px;gap:8px}}
.dot{{width:12px;height:12px;border-radius:50%}} .title{{color:#8a90a6;font:13px sans-serif;margin-left:12px}}
pre{{margin:0;padding:18px 22px 22px;color:#d8dbe5;font:15px/1.17 'DejaVu Sans Mono',monospace}}
.p{{color:#8ae234;font-weight:700}} .c{{color:#fff}}
</style><div class="win"><div class="bar"><span class="dot" style="background:#ff5f57"></span>
<span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span>
<span class="title">patriot@archbox: ~</span></div><pre>{body}</pre></div>"""


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, steps) in enumerate(SHOTS.items()):
        body = []
        for j, args in enumerate(steps):
            shown = args[0][1:] if args[0][0] in "!?" else "maga " + " ".join(args)
            body.append(f'<span class="p">❯</span> <span class="c">{html.escape(shown)}</span>')
            text = run(args, seed=7 + i * 10 + j).rstrip("\n")
            body.append(ansi_to_html(text.lstrip("\n")))
        (BUILD / f"{name}.html").write_text(PAGE.format(body="\n".join(body)))
    subprocess.run(["node", str(ROOT / "scripts" / "shoot.js"), str(BUILD), str(OUT)], check=True)


if __name__ == "__main__":
    main()
