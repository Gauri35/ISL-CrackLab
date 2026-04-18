"""
engine.py — Core Attack Engine
Member A responsibility
Implements brute force, dictionary, hybrid, and credential stuffing.
Includes threading and rate-limit bypass (stealth mode).
"""

import hashlib
import itertools
import string
import time
import threading
import random
from dataclasses import dataclass, field
from typing import Optional
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text
from rich.panel import Panel
from rich import box


# ── Simulated IP pool for stealth rotation ───────────────────────────────────
SIMULATED_IPS = [
    "192.168.1." + str(i) for i in range(10, 60)
] + [
    "10.0.0." + str(i) for i in range(1, 50)
]

# Lockout threshold simulation
DEFAULT_LOCKOUT_THRESHOLD = 5    # attempts before simulated lockout
DEFAULT_LOCKOUT_WINDOW = 3.0     # seconds


@dataclass
class AttackResult:
    found: bool = False
    password: str = ""
    attempts: int = 0
    elapsed: float = 0.0
    mode: str = ""
    crack_method: str = ""
    attempts_per_sec: float = 0.0
    stealth_pauses: int = 0
    ip_rotations: int = 0
    current_ip: str = ""


class AttackEngine:
    """
    Core cracking engine. Supports 4 attack modes with optional stealth layer.
    """

    def __init__(self, target_hash: str, hash_type: str, mode: str,
                 stealth: bool, mutation_engine, ui, console: Console,
                 max_length: int = 6):
        self.target_hash = target_hash
        self.hash_type = hash_type
        self.mode = mode
        self.stealth = stealth
        self.mutation_engine = mutation_engine
        self.ui = ui
        self.console = console
        self.max_length = max_length

        # State shared across threads
        self._found = threading.Event()
        self._result = AttackResult(mode=mode)
        self._lock = threading.Lock()
        self._attempt_count = 0
        self._current_candidate = ""
        self._start_time = 0.0

        # Stealth state
        self._stealth_attempt_count = 0
        self._current_ip = random.choice(SIMULATED_IPS)
        self._ip_rotations = 0
        self._stealth_pauses = 0

    # ── Hashing ──────────────────────────────────────────────────────────────

    def _hash(self, candidate: str) -> str:
        h = hashlib.new(self.hash_type)
        h.update(candidate.encode('utf-8', errors='ignore'))
        return h.hexdigest()

    def _check(self, candidate: str) -> bool:
        return self._hash(candidate) == self.target_hash

    # ── Stealth layer ────────────────────────────────────────────────────────

    def _stealth_gate(self):
        """
        Simulate rate-limit evasion strategies:
        - Slow-drip: random sleep between attempts
        - IP rotation: change simulated source IP every N attempts
        - Threshold awareness: pause before lockout threshold
        """
        self._stealth_attempt_count += 1

        # Threshold awareness — pause before lockout fires
        if self._stealth_attempt_count % DEFAULT_LOCKOUT_THRESHOLD == 0:
            pause = random.uniform(2.0, 4.5)
            with self._lock:
                self._stealth_pauses += 1
            time.sleep(pause)
            # Rotate IP after pause (simulate new session)
            with self._lock:
                self._current_ip = random.choice(SIMULATED_IPS)
                self._ip_rotations += 1
        else:
            # Slow-drip — small random delay
            time.sleep(random.uniform(0.05, 0.2))

    # ── Progress tracking ────────────────────────────────────────────────────

    def _tick(self, candidate: str):
        with self._lock:
            self._attempt_count += 1
            self._current_candidate = candidate

    def _get_live_stats(self) -> dict:
        elapsed = time.time() - self._start_time
        with self._lock:
            count = self._attempt_count
            candidate = self._current_candidate
            ip = self._current_ip
            pauses = self._stealth_pauses
            rotations = self._ip_rotations
        aps = count / elapsed if elapsed > 0 else 0
        return {
            "attempts": count,
            "elapsed": elapsed,
            "aps": aps,
            "candidate": candidate,
            "ip": ip,
            "pauses": pauses,
            "rotations": rotations,
        }

    # ── Attack modes ─────────────────────────────────────────────────────────

    def _brute_force(self):
        """Exhaustive character combination search."""
        charset = string.ascii_lowercase + string.digits
        self.console.print(f"[dim]  Charset: {charset}\n  Max length: {self.max_length}[/dim]")
        self.console.print(f"[dim]  Total combinations: "
                           f"{sum(len(charset)**l for l in range(1, self.max_length+1)):,}[/dim]\n")

        for length in range(1, self.max_length + 1):
            for combo in itertools.product(charset, repeat=length):
                if self._found.is_set():
                    return
                candidate = ''.join(combo)
                self._tick(candidate)
                if self.stealth:
                    self._stealth_gate()
                if self._check(candidate):
                    self._found.set()
                    self._result.found = True
                    self._result.password = candidate
                    self._result.crack_method = f"Brute Force (length {length})"
                    return

    def _dictionary_attack(self):
        """Hash each word in the wordlist directly."""
        wordlist = self.mutation_engine.load_wordlist()
        self.console.print(f"[dim]  Wordlist: {len(wordlist):,} entries loaded[/dim]\n")

        for word in wordlist:
            if self._found.is_set():
                return
            self._tick(word)
            if self.stealth:
                self._stealth_gate()
            if self._check(word):
                self._found.set()
                self._result.found = True
                self._result.password = word
                self._result.crack_method = "Dictionary — exact match"
                return

    def _hybrid_attack(self):
        """Dictionary words + all mutations."""
        wordlist = self.mutation_engine.load_wordlist()
        total_est = self.mutation_engine.count_mutations()
        self.console.print(f"[dim]  Base words: {len(wordlist):,} | "
                           f"Estimated mutations: ~{total_est:,}[/dim]\n")

        for word in wordlist:
            if self._found.is_set():
                return

            # Try original first
            self._tick(word)
            if self.stealth:
                self._stealth_gate()
            if self._check(word):
                self._found.set()
                self._result.found = True
                self._result.password = word
                self._result.crack_method = "Hybrid — exact word match"
                return

            # Try all mutations
            for mutated in self.mutation_engine.mutate(word):
                if self._found.is_set():
                    return
                self._tick(mutated)
                if self.stealth:
                    self._stealth_gate()
                if self._check(mutated):
                    self._found.set()
                    self._result.found = True
                    self._result.password = mutated
                    self._result.crack_method = (
                        f"Hybrid — mutation of '{word}' → '{mutated}'"
                    )
                    return

    def _credential_stuffing(self):
        """
        Simulate spraying top passwords across multiple mock accounts.
        Demonstrates how rate-limit bypass is used in real stuffing attacks.
        """
        accounts = [f"user{i}@example.com" for i in range(1, 21)]
        top_passwords = self.mutation_engine.get_top_passwords_for_stuffing(count=50)

        self.console.print(f"[dim]  Mock accounts: {len(accounts)} | "
                           f"Password list: {len(top_passwords)} entries[/dim]")
        self.console.print("[yellow]  Simulating per-account spray (rate-limit bypass active)...[/yellow]\n")

        for password in top_passwords:
            if self._found.is_set():
                return
            for account in accounts:
                if self._found.is_set():
                    return

                self._tick(f"{account}:{password}")
                if self.stealth:
                    self._stealth_gate()
                if self._check(password):
                    self._found.set()
                    self._result.found = True
                    self._result.password = password
                    self._result.crack_method = (
                        f"Credential Stuffing — matched on account '{account}'"
                    )
                    return

    # ── Runner ───────────────────────────────────────────────────────────────

    def run(self) -> AttackResult:
        """Launch attack with live progress display."""
        mode_labels = {
            "bruteforce": "Brute Force",
            "dictionary": "Dictionary",
            "hybrid":     "Hybrid",
            "stuffing":   "Credential Stuffing",
        }
        label = mode_labels.get(self.mode, self.mode)

        self.console.print(Panel(
            f"[bold green]Starting Attack[/bold green]\n"
            f"  Mode    : [bold white]{label}[/bold white]\n"
            f"  Hash    : [bold white]{self.hash_type.upper()}[/bold white]\n"
            f"  Stealth : [bold {'red' if self.stealth else 'dim'}]"
            f"{'ON 🔴' if self.stealth else 'OFF'}[/bold {'red' if self.stealth else 'dim'}]",
            border_style="green", box=box.ROUNDED
        ))

        self._start_time = time.time()

        # Run attack in background thread so we can update live display
        attack_map = {
            "bruteforce": self._brute_force,
            "dictionary": self._dictionary_attack,
            "hybrid":     self._hybrid_attack,
            "stuffing":   self._credential_stuffing,
        }
        attack_fn = attack_map.get(self.mode, self._hybrid_attack)

        t = threading.Thread(target=attack_fn, daemon=True)
        t.start()

        # Live progress display
        with Live(console=self.console, refresh_per_second=4) as live:
            while t.is_alive() and not self._found.is_set():
                stats = self._get_live_stats()
                live.update(self._render_progress(stats, label))
                time.sleep(0.25)
            # Final update
            stats = self._get_live_stats()
            live.update(self._render_progress(stats, label))

        t.join(timeout=2)

        elapsed = time.time() - self._start_time
        with self._lock:
            self._result.attempts = self._attempt_count
            self._result.elapsed = elapsed
            self._result.attempts_per_sec = self._attempt_count / max(elapsed, 0.001)
            self._result.stealth_pauses = self._stealth_pauses
            self._result.ip_rotations = self._ip_rotations
            self._result.current_ip = self._current_ip

        if self._result.found:
            self.console.print(Panel(
                f"[bold bright_green]🔓 CRACKED![/bold bright_green]\n\n"
                f"  Password : [bold white]{self._result.password}[/bold white]\n"
                f"  Method   : {self._result.crack_method}\n"
                f"  Time     : {elapsed:.2f}s\n"
                f"  Attempts : {self._result.attempts:,}",
                border_style="bright_green", box=box.DOUBLE
            ))
        else:
            self.console.print(Panel(
                "[bold red]❌ NOT FOUND[/bold red]\n\n"
                "Password not in search space. Try a different mode or extend the wordlist.",
                border_style="red", box=box.ROUNDED
            ))

        return self._result

    def _render_progress(self, stats: dict, mode_label: str) -> Panel:
        """Render the live progress panel."""
        elapsed = stats["elapsed"]
        minutes = int(elapsed // 60)
        seconds = elapsed % 60

        stealth_line = ""
        if self.stealth:
            stealth_line = (
                f"\n  [red]STEALTH ON 🔴[/red]  "
                f"IP: [yellow]{stats['ip']}[/yellow]  "
                f"Pauses: {stats['pauses']}  "
                f"Rotations: {stats['rotations']}"
            )

        candidate = stats["candidate"]
        if len(candidate) > 30:
            candidate = candidate[:30] + "…"

        content = (
            f"  Mode       : [bold white]{mode_label}[/bold white]{stealth_line}\n"
            f"  Attempts   : [bold cyan]{stats['attempts']:,}[/bold cyan]\n"
            f"  Speed      : [bold cyan]{stats['aps']:,.0f}[/bold cyan] attempts/sec\n"
            f"  Elapsed    : {minutes:02d}m {seconds:05.2f}s\n"
            f"  Current    : [dim]{candidate}[/dim]"
        )

        return Panel(content, title="[bold white]⚡ Attack Progress[/bold white]",
                     border_style="cyan", box=box.ROUNDED)
