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
    "fetch": [["fetch"]],
    "status": [["status"]],
    "speech": [["speech"]],
    "classified": [["classified", "-n", "7"]],
    "shell": [["motd"], ["!sl"], ["!kubectl"], ["truth"]],
    "blame": [["blame"], ["pardon"]],
}


def ansi_to_html(text: str) -> str:
    out, state = [], set()
    for part in re.split(r"(\x1b\[[0-9;]*m)", text):
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if m:
            codes = m.group(1).split(";")
            if codes == ["0"] or codes == [""]:
                if state:
                    out.append("</span>")
                state = set()
                continue
            if state:
                out.append("</span>")
            state = set(codes)
            style = []
            for c in codes:
                if c in FG: style.append(f"color:{FG[c]}")
                if c in BG: style.append(f"background:{BG[c]}")
                if c == "1": style.append("font-weight:700")
                if c == "2": style.append("opacity:.55")
                if c == "3": style.append("font-style:italic")
            out.append(f'<span style="{";".join(style)}">')
        else:
            out.append(html.escape(part))
    if state:
        out.append("</span>")
    return "".join(out)


def run(args: list[str], seed: int) -> str:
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
pre{{margin:0;padding:18px 22px 22px;color:#d8dbe5;font:15px/1.38 'DejaVu Sans Mono',monospace}}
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
            shown = args[0][1:] if args[0].startswith("!") else "maga " + " ".join(args)
            body.append(f'<span class="p">❯</span> <span class="c">{html.escape(shown)}</span>')
            text = run(args, seed=7 + i * 10 + j).rstrip("\n")
            body.append(ansi_to_html(text.lstrip("\n")))
        (BUILD / f"{name}.html").write_text(PAGE.format(body="\n".join(body)))
    subprocess.run(["node", str(ROOT / "scripts" / "shoot.js"), str(BUILD), str(OUT)], check=True)


if __name__ == "__main__":
    main()
