#!/usr/bin/env python3
"""Render docs/img/social-preview.png (1280x640, for GitHub's social preview setting)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from maga.commands import cap_art  # noqa: E402
from maga.render import Term  # noqa: E402
from screenshots import ansi_to_html  # noqa: E402

PAGE = """<!doctype html><meta charset=utf-8><style>
body{{margin:0;width:1280px;height:640px;background:radial-gradient(circle at 28% 45%,#26202a,#0d0f15 70%);
display:flex;align-items:center;justify-content:center;gap:40px;font-family:'DejaVu Sans',sans-serif;color:#e8eaf0}}
pre{{font:19px/1.17 'DejaVu Sans Mono',monospace;margin:0}}
h1{{font-size:62px;margin:0 0 14px;line-height:1.02;letter-spacing:-1px}} h1 span{{color:#ff3b3b}}
p{{font-size:24px;margin:0 0 24px;color:#aab0c2;max-width:520px;line-height:1.35}}
code{{font:24px 'DejaVu Sans Mono',monospace;background:#232736;padding:10px 16px;border-radius:8px;color:#8ae234}}
.stars{{color:#ff3b3b;letter-spacing:6px;font-size:24px;margin-bottom:14px}} .stars b{{color:#6ea8ff}}
</style><pre>{hat}</pre><div><div class=stars>★ ★ ★ <b>★ ★ ★</b></div>
<h1>Make <span>Arch</span><br>Great Again</h1>
<p>The greatest Linux health check in history. Problems found. Fixes delivered. Promises kept.</p>
<code>$ maga briefing</code></div>"""

JS = """const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage({{viewport:{{width:1280,height:640}}}});
await p.goto('file://{html}'); await p.screenshot({{path:'{png}'}}); await b.close(); }})();"""


def main() -> None:
    build = ROOT / "build" / "social"
    build.mkdir(parents=True, exist_ok=True)
    hat = "\n".join(cap_art(Term("always"), "Arch"))
    (build / "social.html").write_text(PAGE.format(hat=ansi_to_html(hat)))
    (build / "shoot.js").write_text(JS.format(html=build / "social.html", png=ROOT / "docs/img/social-preview.png"))
    subprocess.run(["node", str(build / "shoot.js")], check=True)


if __name__ == "__main__":
    main()
