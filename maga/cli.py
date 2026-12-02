"""Command-line entry point."""

from __future__ import annotations

import argparse
import os
import random
import sys

from . import __version__, commands, config, demo, distro
from .render import Term

COMMANDS = {
    "briefing": ("Full health check with fixes: updates, services, disks, firewall, ports",
                 commands.cmd_briefing),
    "doge": ("Department of Gigabyte Efficiency: find reclaimable disk space", commands.cmd_doge),
    "status": ("Political interpretation of the system state", commands.cmd_status),
    "update": ("Package update with propagandistic commentary", commands.cmd_update),
    "speech": ("Press conference on current system performance", commands.cmd_speech),
    "blame": ("Find a scapegoat for the latest system failure", commands.cmd_blame),
    "tariffs": ("Analyze the origin of your package sources", commands.cmd_tariffs),
    "drain": ("Drain the swamp: list orphaned packages (removes nothing)", commands.cmd_drain),
    "wall": ("Show firewall status", commands.cmd_wall),
    "pardon": ("List failed system services", commands.cmd_pardon),
    "approval": ("Compute a satirical approval rating", commands.cmd_approval),
    "election": ("Let installed desktop environments compete", commands.cmd_election),
    "classified": ("Show recent logs with redacted passages", commands.cmd_classified),
    "executive-order": ("Issue a decree on the current system situation", commands.cmd_executive_order),
    "rally": ("Live rally: crowd size and speakers from your process table", commands.cmd_rally),
    "debate": ("Two installed programs debate. Bigger binary wins.", commands.cmd_debate),
    "fetch": ("System info, neofetch-style, with a tremendous hat", commands.cmd_fetch),
    "truth": ("Generate a postable statement about your system", commands.cmd_truth),
    "motd": ("One-line greeting for your shell", commands.cmd_motd),
    "init": ("Print shell integration (command-not-found + greeting)", commands.cmd_init),
    "cnf": ("Command-not-found handler (used by `maga init`)", commands.cmd_cnf),
    "react": ("Comment on a finished shell command (used by `maga init`)", commands.cmd_react),
    "hook": ("Comment on a package transaction (used by pacman/apt hooks)", commands.cmd_hook),
    "waybar": ("JSON output for a Waybar custom module", commands.cmd_waybar),
    "notify": ("Send press releases for system events (battery, disk, failed units)", commands.cmd_notify),
}


PLUMBING = {"cnf", "motd", "waybar", "notify", "react", "hook"}


def positive(value: str) -> int:
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return n


def non_negative(value: str) -> int:
    n = int(value)
    if n < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return n


def global_flags(suppress: bool = True) -> argparse.ArgumentParser:
    """Flags accepted before *and* after the command (`maga --demo fetch` == `maga fetch --demo`)."""
    def d(value):
        return argparse.SUPPRESS if suppress else value
    g = argparse.ArgumentParser(add_help=False)
    g.add_argument("--color", choices=["auto", "always", "never"], default=d(None))
    g.add_argument("--no-color", dest="color", action="store_const", const="never", default=d(None))
    g.add_argument("--seed", type=int, default=d(None), help="reproducible rhetoric (for screenshots)")
    g.add_argument("--demo", action="store_true", default=d(False),
                   help="sample data from a busy Arch box: the full show on a healthy machine")
    return g


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="maga",
        description="Make Anything Great Again — a politically unstable frontend "
                    "for a perfectly stable operating system.",
        epilog="The system data is real. Its political interpretation is absurd.",
    )
    p.add_argument("--version", action="version", version=f"maga {__version__}")
    # Separate instances: the top-level copy has real defaults, the per-command copy uses
    # SUPPRESS so it never overwrites a flag given before the command.
    p._add_container_actions(global_flags(suppress=False))
    common = global_flags()
    sub = p.add_subparsers(dest="command", metavar="COMMAND")
    for name, (help_text, _) in COMMANDS.items():
        # Plumbing commands get no `help=` so argparse leaves them out of the listing.
        kwargs = {} if name in PLUMBING else {"help": help_text}
        sp = sub.add_parser(name, description=help_text, parents=[common], **kwargs)
        if name == "update":
            sp.add_argument("-n", "--dry-run", action="store_true", help="only show the commands")
        if name == "briefing":
            sp.add_argument("--json", action="store_true", help="machine-readable output")
        if name == "rally":
            sp.add_argument("-s", "--seconds", type=non_negative, default=10, help="duration of the live view")
        if name == "debate":
            sp.add_argument("a", help="first program, e.g. vim")
            sp.add_argument("b", help="second program, e.g. emacs")
        if name in ("tariffs", "drain"):
            sp.add_argument("--limit", type=positive, default=25, help="max rows to show")
        if name == "classified":
            sp.add_argument("-n", "--lines", type=positive, default=15, help="number of log lines")
        if name == "fetch":
            sp.add_argument("--incognito", action="store_true", help="hide user and hostname")
        if name == "truth":
            sp.add_argument("-c", "--copy", action="store_true", help="copy to clipboard")
        if name == "init":
            sp.add_argument("shell", choices=["bash", "zsh", "fish", "sh", "sudo", "sudo-lecture", "pacman", "apt"],
                            help="your shell (sh = POSIX, greeting only), or: sudo, sudo-lecture, pacman, apt")
            sp.add_argument("--no-react", action="store_true", help="don't comment on failed commands")
            sp.add_argument("--no-motd", action="store_true", help="no greeting on shell start")
        if name == "cnf":
            sp.add_argument("cmd")
            sp.add_argument("--joke-only", action="store_true", help="omit the real error line")
            sp.add_argument("--shell", choices=["bash", "zsh", "fish"], help="format of the real error line")
        if name == "react":
            sp.add_argument("--rc", type=int, required=True)
            sp.add_argument("--duration", type=int, default=0)
            sp.add_argument("cmdline", nargs="*")
        if name == "hook":
            sp.add_argument("event", choices=["upgrade", "install", "remove", "apt"])
        if name == "notify":
            sp.add_argument("--test", action="store_true", help="send a battery press release now")
    sl = sub.add_parser("slogan", help="Print the slogan for this distribution", parents=[common],
                        description="Print the slogan for this distribution")
    sl.add_argument("--hashtag", action="store_true", help="as a hashtag, e.g. #MakeArchGreatAgain")
    dp = sub.add_parser("deport", description="Old name of `drain`.", parents=[common])
    dp.add_argument("--limit", type=positive, default=25)
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # never crash on a non-UTF-8 locale
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    cfg = config.load()
    seed = args.seed
    if seed is None and os.environ.get("MAGA_SEED", "").lstrip("-").isdigit():
        seed = int(os.environ["MAGA_SEED"])
    ctx = commands.Ctx(
        term=Term(args.color or cfg["general"].get("color", "auto")),
        distro=demo.activate() if args.demo else distro.detect(),
        cfg=cfg,
        phrases=commands.load_phrases(),
        rng=random.Random(int(seed) if seed is not None else None),
    )
    command = {"deport": "drain"}.get(args.command, args.command) or "status"
    if command == "slogan":
        print("#" + ctx.slogan.title().replace(" ", "") if args.hashtag else ctx.slogan)
        return 0
    try:
        return COMMANDS[command][1](ctx, args)
    except KeyboardInterrupt:
        print("\nThe speech was interrupted. Very rude. Very disrespectful.", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0
