"""Red, white and blue terminal output."""

from __future__ import annotations

import os
import shutil
import sys
import textwrap

RED, BLUE, WHITE, YELLOW, GREEN = "31", "34", "97", "33", "32"
BOLD, DIM, ITALIC = "1", "2", "3"


class Term:
    def __init__(self, color: str = "auto"):
        if color == "always":
            self.color = True
        elif color == "never" or os.environ.get("NO_COLOR"):
            self.color = False
        else:
            self.color = sys.stdout.isatty()
        self.width = max(30, min(shutil.get_terminal_size((80, 24)).columns, 78))

    def c(self, text: str, *codes: str) -> str:
        if not self.color or not codes:
            return text
        return f"\033[{';'.join(codes)}m{text}\033[0m"

    def banner(self, title: str, subtitle: str = "") -> None:
        title = title.upper()
        stars = self.c("★ ★ ★", RED)
        print()
        print(f"  {stars}  {self.c(title, BOLD, WHITE)}  {self.c('★ ★ ★', BLUE)}")
        if subtitle:
            print(f"  {' ' * 7}{self.c(subtitle.upper(), DIM)}")
        print()

    def bar(self, pct: float, width: int = 12) -> str:
        filled = int(round(max(0, min(100, pct)) / 100 * width))
        return self.c("█" * filled, RED) + self.c("░" * (width - filled), BLUE)

    def quote(self, text: str, attribution: str) -> None:
        for line in textwrap.wrap(f"“{text}”", self.width - 6):
            print("  " + self.c(line, ITALIC))
        print("      " + self.c(f"— {attribution}", DIM))
        print()

    def para(self, text: str, indent: int = 2) -> None:
        for line in textwrap.wrap(text, self.width - indent):
            print(" " * indent + line)

    def rule(self) -> None:
        print("  " + self.c("─" * (self.width - 4), DIM))
