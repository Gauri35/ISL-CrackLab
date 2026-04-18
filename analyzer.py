"""
analyzer.py — Password Pre-Attack Analysis Module
Member B responsibility
Calculates entropy, charset, strength score, estimated crack time.
"""

import math
import time
import hashlib
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

try:
    from zxcvbn import zxcvbn
    ZXCVBN_AVAILABLE = True
except ImportError:
    ZXCVBN_AVAILABLE = False


BENCHMARK_HASHES_PER_SEC = {
    "md5":    10_000_000,   # ~10M/s on CPU
    "sha1":    8_000_000,
    "sha256":  3_000_000,
}

STRENGTH_LABELS = {
    0: ("[bold red]VERY WEAK[/bold red]", "red"),
    1: ("[bold red]WEAK[/bold red]", "red"),
    2: ("[bold yellow]FAIR[/bold yellow]", "yellow"),
    3: ("[bold green]STRONG[/bold green]", "green"),
    4: ("[bold bright_green]VERY STRONG[/bold bright_green]", "bright_green"),
}


def detect_charset(password: str) -> tuple[str, int]:
    """Detect character set used and return description + size."""
    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = any(not c.isalnum() for c in password)

    size = 0
    parts = []
    if has_lower:
        size += 26
        parts.append("lowercase")
    if has_upper:
        size += 26
        parts.append("uppercase")
    if has_digit:
        size += 10
        parts.append("digits")
    if has_symbol:
        size += 32
        parts.append("symbols")

    return ", ".join(parts) if parts else "unknown", max(size, 1)


def calculate_entropy(length: int, charset_size: int) -> float:
    """Shannon entropy in bits: E = L * log2(N)"""
    if charset_size <= 1 or length == 0:
        return 0.0
    return length * math.log2(charset_size)


def estimate_crack_time(entropy_bits: float, hash_type: str) -> str:
    """Estimate time to crack based on entropy and hash speed."""
    hps = BENCHMARK_HASHES_PER_SEC.get(hash_type, 5_000_000)
    combinations = 2 ** entropy_bits
    seconds = combinations / hps

    if seconds < 1:
        return "< 1 second"
    elif seconds < 60:
        return f"~{int(seconds)} seconds"
    elif seconds < 3600:
        return f"~{int(seconds/60)} minutes"
    elif seconds < 86400:
        return f"~{int(seconds/3600)} hours"
    elif seconds < 31536000:
        return f"~{int(seconds/86400)} days"
    elif seconds < 31536000 * 100:
        return f"~{int(seconds/31536000)} years"
    else:
        return "centuries"


def benchmark_speed(hash_type: str) -> int:
    """Run a quick local benchmark and return hashes/sec."""
    h_func = hashlib.new(hash_type)
    count = 0
    start = time.time()
    test = b"benchmark_test_string"
    while time.time() - start < 0.3:
        h = hashlib.new(hash_type)
        h.update(test)
        _ = h.hexdigest()
        count += 1
    elapsed = time.time() - start
    return int(count / elapsed)


class PasswordAnalyzer:
    def __init__(self, console: Console):
        self.console = console

    def analyze_from_hash(self, target_hash: str, hash_type: str, length_hint: int = 8) -> dict:
        """
        Analyze password characteristics.
        In real mode only hash is known; length_hint simulates known-length scenario.
        """
        self.console.print("[bold cyan]\n[ANALYSIS] Running pre-attack profiling...[/bold cyan]")
        time.sleep(0.4)

        # Benchmark actual machine speed
        actual_hps = benchmark_speed(hash_type)

        # For demo: we do analysis as if we know the length (common in targeted attacks)
        # In a real scenario, attacker would try lengths 1–N
        length = length_hint
        charset_desc = "mixed (estimated)"
        charset_size = 72  # conservative estimate if unknown

        entropy = calculate_entropy(length, charset_size)
        crack_time = estimate_crack_time(entropy, hash_type)

        # zxcvbn score placeholder (needs plaintext; here we use a neutral value)
        zxcvbn_score = min(4, max(0, int(entropy / 15)))
        zxcvbn_feedback = "Analysis based on entropy estimation (hash-only mode)"

        return {
            "hash": target_hash,
            "hash_type": hash_type,
            "length_hint": length,
            "charset_desc": charset_desc,
            "charset_size": charset_size,
            "entropy_bits": round(entropy, 2),
            "estimated_crack_time": crack_time,
            "strength_score": zxcvbn_score,
            "actual_hps": actual_hps,
            "feedback": zxcvbn_feedback,
        }

    def analyze_plaintext(self, password: str, hash_type: str) -> dict:
        """Full analysis when plaintext is available (used in reporter after crack)."""
        charset_desc, charset_size = detect_charset(password)
        length = len(password)
        entropy = calculate_entropy(length, charset_size)
        actual_hps = benchmark_speed(hash_type)
        crack_time = estimate_crack_time(entropy, hash_type)

        score = 0
        feedback = ""
        if ZXCVBN_AVAILABLE:
            result = zxcvbn(password)
            score = result["score"]
            suggestions = result["feedback"].get("suggestions", [])
            warning = result["feedback"].get("warning", "")
            feedback = warning if warning else (suggestions[0] if suggestions else "No suggestions.")
        else:
            score = min(4, max(0, int(entropy / 15)))
            feedback = "zxcvbn not available — score estimated from entropy."

        return {
            "password": password,
            "hash_type": hash_type,
            "length": length,
            "charset_desc": charset_desc,
            "charset_size": charset_size,
            "entropy_bits": round(entropy, 2),
            "estimated_crack_time": crack_time,
            "strength_score": score,
            "actual_hps": actual_hps,
            "feedback": feedback,
        }

    def display_report(self, analysis: dict):
        """Render the pre-attack analysis panel."""
        score = analysis["strength_score"]
        label, color = STRENGTH_LABELS.get(score, ("UNKNOWN", "white"))

        table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        table.add_column("Field", style="dim", width=28)
        table.add_column("Value", style="bold white")

        table.add_row("Hash Algorithm", analysis["hash_type"].upper())
        table.add_row("Hash (target)", analysis["hash"][:32] + "...")
        table.add_row("Est. Password Length", str(analysis.get("length_hint", analysis.get("length", "?"))))
        table.add_row("Charset", analysis["charset_desc"])
        table.add_row("Charset Size", str(analysis["charset_size"]))
        table.add_row("Entropy", f"{analysis['entropy_bits']} bits")
        table.add_row("Est. Crack Time (worst)", analysis["estimated_crack_time"])
        table.add_row("Machine Speed", f"{analysis['actual_hps']:,} hashes/sec")
        table.add_row("Strength Score", label)
        table.add_row("Feedback", analysis.get("feedback", "—"))

        self.console.print(Panel(table, title="[bold white]📊 Pre-Attack Analysis[/bold white]",
                                  border_style=color, box=box.ROUNDED))
