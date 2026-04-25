"""reporter.py — Post-Attack Report Builder (returns structured data, no UI)"""

import os
import time
from datetime import datetime

WHY_WEAK_CHECKS = [
    ("Based on a dictionary word",    lambda p: any(w in p.lower() for w in ["pass", "love", "admin", "welcome", "sun", "monkey", "dragon"])),
    ("Length < 8 characters",         lambda p: len(p) < 8),
    ("No symbols used",               lambda p: not any(not c.isalnum() for c in p)),
    ("No uppercase letters",          lambda p: p == p.lower()),
    ("Simple leet substitution only", lambda p: any(c in p for c in ["@", "$", "0", "3", "1", "7"]) and len(p) < 12),
    ("Sequential digits present",     lambda p: any(str(i) + str(i + 1) in p for i in range(9))),
    ("All lowercase",                 lambda p: p.isalpha() and p == p.lower()),
    ("Common year appended",          lambda p: any(str(y) in p for y in range(2018, 2026))),
]

STRENGTH_LABELS = ["VERY WEAK", "WEAK", "FAIR", "STRONG", "VERY STRONG"]


def strength_from_crack_time(elapsed: float) -> tuple[int, str]:
    """Derive strength score from actual observed crack time."""
    if elapsed < 2:
        return 0, "VERY WEAK"
    if elapsed < 15:
        return 1, "WEAK"
    if elapsed < 120:
        return 2, "FAIR"
    return 2, "FAIR"   # still cracked, cap at FAIR regardless of time


def build_report(result, pre_analysis: dict, post_analysis: dict | None,
                 mode: str, hash_type: str, stealth: bool) -> dict:
    """Return a structured report dict. No console output."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    why_failed = []

    if result.found and post_analysis:
        # Override strength with score derived from actual crack time
        score, label = strength_from_crack_time(result.elapsed)
        post_analysis["strength_score"] = score
        post_analysis["strength_label"] = label

        for desc, check in WHY_WEAK_CHECKS:
            try:
                if check(result.password):
                    why_failed.append(desc)
            except Exception:
                continue
        if not why_failed:
            why_failed.append("Password characteristics indicate low entropy")

    return {
        "timestamp": timestamp,
        "mode": mode,
        "hash_type": hash_type,
        "stealth": stealth,
        "found": result.found,
        "password": result.password,
        "crack_method": result.crack_method,
        "elapsed": result.elapsed,
        "attempts": result.attempts,
        "attempts_per_sec": result.attempts_per_sec,
        "stealth_pauses": result.stealth_pauses,
        "ip_rotations": result.ip_rotations,
        "pre_analysis": pre_analysis,
        "post_analysis": post_analysis,
        "why_failed": why_failed,
    }


def export_txt(report: dict, output_dir: str) -> str:
    """Write a plain-text report file and return the file path."""
    r = report
    post = r.get("post_analysis") or {}
    lines = [
        "=" * 60,
        "  CRACKLAB -- POST-ATTACK SECURITY REPORT",
        "=" * 60,
        f"  Timestamp       : {r['timestamp']}",
        f"  Attack Mode     : {r['mode']}",
        f"  Hash Algorithm  : {r['hash_type'].upper()}",
        f"  Stealth Mode    : {'ON' if r['stealth'] else 'OFF'}",
        "",
        "  ATTACK RESULTS",
        "  " + "-" * 40,
    ]

    if r["found"]:
        lines += [
            f"  Password Found  : {r['password']}",
            f"  Crack Method    : {r['crack_method']}",
            f"  Time Taken      : {r['elapsed']:.3f} seconds",
            f"  Total Attempts  : {r['attempts']:,}",
            f"  Attempts/sec    : {r['attempts_per_sec']:,.0f}",
        ]
        if r["stealth"]:
            lines += [
                f"  Stealth Pauses  : {r['stealth_pauses']}",
                f"  IP Rotations    : {r['ip_rotations']}",
            ]
        lines += [
            "",
            "  PASSWORD ANALYSIS",
            "  " + "-" * 40,
            f"  Length          : {post.get('length', '?')}",
            f"  Charset         : {post.get('charset_desc', '?')}",
            f"  Entropy         : {post.get('entropy_bits', '?')} bits",
            f"  Strength Score  : {post.get('strength_score', '?')}/4 -- {post.get('strength_label', '?')}",
            "",
            "  WHY IT FAILED",
            "  " + "-" * 40,
        ]
        for reason in r["why_failed"]:
            lines.append(f"  x {reason}")
    else:
        lines += [
            "  Password not found in attack space.",
            f"  Attempts made   : {r['attempts']:,}",
            f"  Time elapsed    : {r['elapsed']:.2f}s",
            f"  Mode used       : {r['mode']}",
            "",
            "  The password may be strong, or outside the tested search space.",
        ]

    lines += [
        "",
        "=" * 60,
        "  CrackLab | Information Security Lab | Educational Use Only",
        "=" * 60,
    ]

    filename = f"cracklab_report_{int(time.time())}.txt"
    path = os.path.join(output_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return filename
