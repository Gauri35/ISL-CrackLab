#!/usr/bin/env python3
"""
CrackLab — Brute Force Attack Simulator
Information Security Lab Mini Project
Educational use only.
"""

import sys
import time
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box

from analyzer import PasswordAnalyzer
from engine import AttackEngine
from wordlist import MutationEngine
from reporter import Reporter
from ui import CracklabUI

console = Console()

DISCLAIMER = """
[bold red]⚠  ETHICAL USE DISCLAIMER[/bold red]

This tool is built strictly for [bold]educational purposes[/bold] as part of an
Information Security laboratory exercise.

  • Only use against passwords/hashes you own or have explicit permission to test.
  • Do NOT use against real systems, accounts, or networks.
  • Simulated IP rotation and rate-limit bypass are [bold]demonstrations only[/bold].

By continuing you confirm you understand and accept these terms.
"""

def show_disclaimer():
    console.print(Panel(DISCLAIMER, title="[bold white]CrackLab v1.0[/bold white]",
                        border_style="red", box=box.DOUBLE))
    answer = console.input("\n[bold yellow]Do you accept? (yes/no): [/bold yellow]").strip().lower()
    if answer not in ("yes", "y"):
        console.print("[red]Exiting.[/red]")
        sys.exit(0)
    console.clear()

def select_mode():
    console.print(Panel(
        "[bold cyan]Select Attack Mode[/bold cyan]\n\n"
        "  [bold white]1.[/bold white] Brute Force       — exhaustive charset search\n"
        "  [bold white]2.[/bold white] Dictionary        — wordlist-based attack\n"
        "  [bold white]3.[/bold white] Hybrid            — dictionary + mutations\n"
        "  [bold white]4.[/bold white] Credential Stuffing — spray common passwords\n",
        border_style="cyan", box=box.ROUNDED
    ))
    choice = console.input("[bold yellow]Enter choice (1-4): [/bold yellow]").strip()
    modes = {"1": "bruteforce", "2": "dictionary", "3": "hybrid", "4": "stuffing"}
    return modes.get(choice, "hybrid")

def select_hash_type():
    console.print("\n[bold cyan]Select Hash Algorithm:[/bold cyan]")
    console.print("  [white]1.[/white] MD5\n  [white]2.[/white] SHA1\n  [white]3.[/white] SHA256")
    choice = console.input("[bold yellow]Enter choice (1-3): [/bold yellow]").strip()
    return {"1": "md5", "2": "sha1", "3": "sha256"}.get(choice, "md5")

def select_stealth():
    ans = console.input("\n[bold yellow]Enable Stealth Mode (rate-limit bypass simulation)? (y/n): [/bold yellow]").strip().lower()
    return ans in ("y", "yes")

def get_target(hash_type):
    console.print(f"\n[dim]Hash type selected: [bold]{hash_type.upper()}[/bold][/dim]")
    plaintext = console.input("[bold yellow]Enter target password (will be hashed immediately): [/bold yellow]").strip()
    return plaintext

def main():
    console.clear()
    show_disclaimer()

    ui = CracklabUI(console)
    ui.print_banner()

    mode = select_mode()
    hash_type = select_hash_type()
    stealth = select_stealth()
    plaintext = get_target(hash_type)

    # Hash the target immediately and discard plaintext from memory
    import hashlib
    h = hashlib.new(hash_type)
    h.update(plaintext.encode())
    target_hash = h.hexdigest()
    password_length = len(plaintext)  # kept only for brute force bound
    del plaintext  # discard

    console.print(f"\n[dim]Target hash ([bold]{hash_type.upper()}[/bold]): {target_hash}[/dim]")
    time.sleep(0.8)

    # Pre-attack analysis
    console.print("\n")
    analyzer = PasswordAnalyzer(console)

    # We run analysis on the hash — for demo we pass length hint
    analysis = analyzer.analyze_from_hash(target_hash, hash_type, length_hint=password_length)
    analyzer.display_report(analysis)
    time.sleep(1)

    # Set up components
    mutation_engine = MutationEngine()
    reporter = Reporter(console)

    engine = AttackEngine(
        target_hash=target_hash,
        hash_type=hash_type,
        mode=mode,
        stealth=stealth,
        mutation_engine=mutation_engine,
        ui=ui,
        console=console,
        max_length=min(password_length + 1, 7)  # cap BF for demo speed
    )

    # Run attack
    console.print("\n")
    result = engine.run()

    # Report
    console.print("\n")
    reporter.generate(result, analysis, mode, hash_type, stealth)

if __name__ == "__main__":
    main()
