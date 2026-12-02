"""Command-line entry point."""

from __future__ import annotations

import argparse
import os
import random
import sys

from . import __version__, commands, config, demo, distro
from .render import Term

COMMANDS = {
    "status": ("Political interpretation of the system state", commands.cmd_status),
    "update": ("Package update with propagandistic commentary", commands.cmd_update),
    "speech": ("Press conference on current system performance", commands.cmd_speech),
    "blame": ("Find a scapegoat for the latest system failure", commands.cmd_blame),
    "tariffs": ("Analyze the origin of your package sources", commands.cmd_tariffs),
    "deport": ("List orphaned packages (removes nothing)", commands.cmd_deport),
    "wall": ("Show firewall status", commands.cmd_wall),
    "pardon": ("List failed system services", commands.cmd_pardon),
    "approval": ("Compute a satirical approval rating", commands.cmd_approval),
    "election": ("Let installed desktop environments compete", commands.cmd_election),
    "classified": ("Show recent logs with redacted passages", commands.cmd_classified),
    "executive-order": ("Issue a decree on the current system situation", commands.cmd_executive_order),
    "fetch": ("System info, neofetch-style, with a tremendous hat", commands.cmd_fetch),
    "truth": ("Generate a postable statement about your system", commands.cmd_truth),
    "motd": ("One-line greeting for your shell", commands.cmd_motd),
    "init": ("Print shell integration (command-not-found + greeting)", commands.cmd_init),
    "cnf": ("Command-not-found handler (used by `maga init`)", commands.cmd_cnf),
    "waybar": ("JSON output for a Waybar custom module", commands.cmd_waybar),
    "notify": ("Send press releases for system events (battery, disk, failed units)", commands.cmd_notify),
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="maga",
        description="Make Anything Great Again — a politically unstable frontend "
                    "for a perfectly stable operating system.",
        epilog="The system data is real. Its political interpretation is absurd.",
    )
    p.add_argument("--version", action="version", version=f"maga {__version__}")
    p.add_argument("--color", choices=["auto", "always", "never"], default=None)
    p.add_argument("--no-color", dest="color", action="store_const", const="never")
    p.add_argument("--seed", type=int, default=None, help="deterministic rhetoric (for tests and screenshots)")
    p.add_argument("--demo", action="store_true", help="sample data from a busy Arch box (for screenshots)")
    sub = p.add_subparsers(dest="command", metavar="COMMAND")
    for name, (help_text, _) in COMMANDS.items():
        sp = sub.add_parser(name, help=help_text, description=help_text)
        if name == "update":
            sp.add_argument("-n", "--dry-run", action="store_true", help="only show the commands")
        if name in ("tariffs", "deport"):
            sp.add_argument("--limit", type=int, default=25)
        if name == "classified":
            sp.add_argument("-n", "--lines", type=int, default=15)
        if name == "fetch":
            sp.add_argument("--incognito", action="store_true", help="hide user and hostname")
        if name == "truth":
            sp.add_argument("-c", "--copy", action="store_true", help="copy to clipboard")
        if name == "init":
            sp.add_argument("shell", choices=["bash", "zsh", "fish"])
            sp.add_argument("--no-motd", action="store_true", help="no greeting on shell start")
        if name == "cnf":
            sp.add_argument("cmd")
            sp.add_argument("--joke-only", action="store_true")
        if name == "notify":
            sp.add_argument("--test", action="store_true", help="send a battery press release now")
    sub.add_parser("slogan", help="Print the slogan for this distribution")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = config.load()
    seed = args.seed if args.seed is not None else os.environ.get("MAGA_SEED")
    ctx = commands.Ctx(
        term=Term(args.color or cfg["general"].get("color", "auto")),
        distro=demo.activate() if args.demo else distro.detect(),
        cfg=cfg,
        phrases=commands.load_phrases(),
        rng=random.Random(int(seed) if seed is not None else None),
    )
    command = args.command or "status"
    if command == "slogan":
        print(ctx.slogan)
        return 0
    try:
        return COMMANDS[command][1](ctx, args)
    except KeyboardInterrupt:
        print("\nThe speech was interrupted. Very rude. Very disrespectful.", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0
