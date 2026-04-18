"""
reporter.py — Post-Attack Report Generator
Member D responsibility
Generates terminal report and exports to .txt file.
"""

import os
import time
import hashlib
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

from analyzer import PasswordAnalyzer

STRENGTH_LABELS = {
    0: "VERY WEAK",
    1: "WEAK",
    2: "FAIR",
    3: "STRONG",
    4: "VERY STRONG",
}

WHY_WEAK_CHECKS = [
    ("Based on a dictionary word",      lambda p: any(w in p.lower() for w in ["pass", "love", "admin", "welcome", "sun", "monkey", "dragon"])),
    ("Length < 8 characters",           lambda p: len(p) < 8),
    ("No symbols used",                 lambda p: not any(not c.isalnum() for c in p)),
    ("No uppercase letters",            lambda p: p == p.lower()),
    ("Simple leet substitution only",   lambda p: any(c in p for c in ['@', '$', '0', '3', '1', '7']) and len(p) < 12),
    ("Sequential digits present",       lambda p: any(str(i) + str(i+1) in p for i in range(9))),
    ("All lowercase",                   lambda p: p.isalpha() and p == p.lower()),
    ("Common year appended",            lambda p: any(str(y) in p for y in range(2018, 2026))),
]

STRONGER_ALTERNATIVES = [
    "Tr0ub4dor&3!",
    "correct-horse-battery-staple",
    "G7#mK!nP@2xLq",
    "Purple$Monkey9!Dishwasher",
    "xK2!vN@8mQz#",
    "Winter2024!SecurePass",
    "Bl4ck&Wh1te#2024",
]


class Reporter:
    def __init__(self, console: Console):
        self.console = console
        self.analyzer = PasswordAnalyzer(console)

    def _why_failed(self, password: str) -> list[str]:
        reasons = []
        for desc, check in WHY_WEAK_CHECKS:
            try:
                if check(password):
                    reasons.append(desc)
            except Exception:
                continue
        return reasons if reasons else ["Password characteristics indicate low entropy"]

    def generate(self, result, pre_analysis: dict, mode: str, hash_type: str, stealth: bool):
        """Generate full post-attack report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        self.console.print(Panel(
            "[bold white]Generating security report...[/bold white]",
            border_style="dim", box=box.ROUNDED
        ))
        time.sleep(0.5)

        if result.found:
            # Full plaintext analysis now that we have the password
            post = self.analyzer.analyze_plaintext(result.password, hash_type)
            why_failed = self._why_failed(result.password)
            strength_label = STRENGTH_LABELS.get(post["strength_score"], "UNKNOWN")

            # Pick a stronger alternative
            import random
            stronger = random.choice(STRONGER_ALTERNATIVES)

            # ── Terminal report ─────────────────────────────────────────
            table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
            table.add_column("Field", style="dim", width=26)
            table.add_column("Value", style="bold white")

            table.add_row("Timestamp", timestamp)
            table.add_row("Attack Mode", mode.capitalize())
            table.add_row("Hash Algorithm", hash_type.upper())
            table.add_row("Stealth Mode", "ON 🔴" if stealth else "OFF")
            table.add_row("─" * 20, "─" * 30)
            table.add_row("Password Found", f"[bold bright_green]{result.password}[/bold bright_green]")
            table.add_row("Crack Method", result.crack_method)
            table.add_row("Time Taken", f"{result.elapsed:.3f} seconds")
            table.add_row("Total Attempts", f"{result.attempts:,}")
            table.add_row("Attempts/sec", f"{result.attempts_per_sec:,.0f}")
            if stealth:
                table.add_row("Stealth Pauses", str(result.stealth_pauses))
                table.add_row("IP Rotations", str(result.ip_rotations))
            table.add_row("─" * 20, "─" * 30)
            table.add_row("Password Length", str(post["length"]))
            table.add_row("Charset Used", post["charset_desc"])
            table.add_row("Entropy", f"{post['entropy_bits']} bits")
            table.add_row("Strength Score", f"{post['strength_score']}/4 — {strength_label}")

            self.console.print(Panel(
                table,
                title="[bold white]📋 CrackLab Security Report[/bold white]",
                border_style="bright_green", box=box.DOUBLE
            ))

            # Why it failed
            fail_text = "\n".join(f"  [red]✗[/red] {r}" for r in why_failed)
            self.console.print(Panel(
                fail_text,
                title="[bold red]WHY IT FAILED[/bold red]",
                border_style="red", box=box.ROUNDED
            ))

            # Stronger alternative
            self.console.print(Panel(
                f"  [green]✓[/green] Try: [bold bright_green]{stronger}[/bold bright_green]\n"
                f"  [dim]→ Estimated crack time with this tool: centuries[/dim]",
                title="[bold green]STRONGER ALTERNATIVE[/bold green]",
                border_style="green", box=box.ROUNDED
            ))

            # Export to file
            self._export_txt(result, post, pre_analysis, mode, hash_type,
                             stealth, why_failed, stronger, timestamp)

        else:
            self.console.print(Panel(
                f"[red]Password not found in attack space.[/red]\n\n"
                f"  Attempts made : {result.attempts:,}\n"
                f"  Time elapsed  : {result.elapsed:.2f}s\n"
                f"  Mode used     : {mode}\n\n"
                f"[dim]The password may be strong, or outside the tested search space.\n"
                f"This is the expected result for well-chosen passwords.[/dim]",
                title="[bold white]📋 CrackLab Report — Not Found[/bold white]",
                border_style="yellow", box=box.ROUNDED
            ))

    def _export_txt(self, result, post, pre_analysis, mode, hash_type,
                    stealth, why_failed, stronger, timestamp):
        """Export report to a plain text file."""
        lines = [
            "=" * 60,
            "  CRACKLAB — POST-ATTACK SECURITY REPORT",
            "=" * 60,
            f"  Timestamp       : {timestamp}",
            f"  Attack Mode     : {mode}",
            f"  Hash Algorithm  : {hash_type.upper()}",
            f"  Stealth Mode    : {'ON' if stealth else 'OFF'}",
            "",
            "  ATTACK RESULTS",
            "  " + "-" * 40,
            f"  Password Found  : {result.password}",
            f"  Crack Method    : {result.crack_method}",
            f"  Time Taken      : {result.elapsed:.3f} seconds",
            f"  Total Attempts  : {result.attempts:,}",
            f"  Attempts/sec    : {result.attempts_per_sec:,.0f}",
        ]
        if stealth:
            lines += [
                f"  Stealth Pauses  : {result.stealth_pauses}",
                f"  IP Rotations    : {result.ip_rotations}",
            ]
        lines += [
            "",
            "  PASSWORD ANALYSIS",
            "  " + "-" * 40,
            f"  Length          : {post['length']}",
            f"  Charset         : {post['charset_desc']}",
            f"  Entropy         : {post['entropy_bits']} bits",
            f"  Strength Score  : {post['strength_score']}/4 — {STRENGTH_LABELS.get(post['strength_score'], '?')}",
            "",
            "  WHY IT FAILED",
            "  " + "-" * 40,
        ]
        for r in why_failed:
            lines.append(f"  ✗ {r}")
        lines += [
            "",
            "  STRONGER ALTERNATIVE",
            "  " + "-" * 40,
            f"  ✓ {stronger}",
            "    (estimated crack time: centuries)",
            "",
            "=" * 60,
            "  CrackLab | Information Security Lab | Educational Use Only",
            "=" * 60,
        ]

        filename = f"cracklab_report_{int(time.time())}.txt"
        path = os.path.join(os.path.dirname(__file__), filename)
        with open(path, "w") as f:
            f.write("\n".join(lines))

        self.console.print(f"\n[dim]📄 Report exported → [bold]{filename}[/bold][/dim]")
        return path
