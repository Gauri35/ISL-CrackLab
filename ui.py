"""
ui.py — Rich Terminal UI Components
Member D responsibility
Banner, progress display, status panels.
"""

import time
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box

BANNER = r"""
   ██████ ██████   █████   ██████ ██   ██ ██       █████  ██████
  ██      ██   ██ ██   ██ ██      ██  ██  ██      ██   ██ ██   ██
  ██      ██████  ███████ ██      █████   ██      ███████ ██████
  ██      ██   ██ ██   ██ ██      ██  ██  ██      ██   ██ ██   ██
   ██████ ██   ██ ██   ██  ██████ ██   ██ ███████ ██   ██ ██████
"""

TAGLINE = "Brute Force Attack Simulator  |  InfoSec Lab Mini Project"
VERSION = "v1.0  |  Educational Use Only"


class CracklabUI:
    def __init__(self, console: Console):
        self.console = console

    def print_banner(self):
        self.console.print()
        self.console.print(
            Align.center(Text(BANNER, style="bold red"))
        )
        self.console.print(
            Align.center(Text(TAGLINE, style="bold white"))
        )
        self.console.print(
            Align.center(Text(VERSION, style="dim"))
        )
        self.console.print()

    def print_section(self, title: str):
        self.console.print(f"\n[bold cyan]{'─' * 50}[/bold cyan]")
        self.console.print(f"[bold white]  {title}[/bold white]")
        self.console.print(f"[bold cyan]{'─' * 50}[/bold cyan]\n")
