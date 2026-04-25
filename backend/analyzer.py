"""analyzer.py — Password Analysis (headless, returns pure data dicts)"""

import math
import time
import hashlib

STRENGTH_LABELS = ["VERY WEAK", "WEAK", "FAIR", "STRONG", "VERY STRONG"]


def detect_charset(password: str) -> tuple[str, int]:
    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = any(not c.isalnum() for c in password)

    size, parts = 0, []
    if has_lower:  size += 26; parts.append("lowercase")
    if has_upper:  size += 26; parts.append("uppercase")
    if has_digit:  size += 10; parts.append("digits")
    if has_symbol: size += 32; parts.append("symbols")

    return (", ".join(parts) if parts else "unknown"), max(size, 1)


def calculate_entropy(length: int, charset_size: int) -> float:
    if charset_size <= 1 or length == 0:
        return 0.0
    return length * math.log2(charset_size)


def benchmark_speed(hash_type: str) -> int:
    test = b"benchmark_test_string"
    count, start = 0, time.time()
    while time.time() - start < 0.3:
        h = hashlib.new(hash_type)
        h.update(test)
        h.hexdigest()
        count += 1
    return int(count / (time.time() - start))


def analyze_from_hash(target_hash: str, hash_type: str, length_hint: int = 8) -> dict:
    """Pre-attack analysis — only the hash is known."""
    actual_hps = benchmark_speed(hash_type)
    entropy = calculate_entropy(length_hint, 72)
    score = min(4, max(0, int(entropy / 15)))

    return {
        "hash": target_hash,
        "hash_type": hash_type,
        "length_hint": length_hint,
        "charset_desc": "mixed (estimated)",
        "charset_size": 72,
        "entropy_bits": round(entropy, 2),
        "strength_score": score,
        "strength_label": STRENGTH_LABELS[score],
        "actual_hps": actual_hps,
    }


def analyze_plaintext(password: str, hash_type: str) -> dict:
    """Full analysis once plaintext is available (post-crack)."""
    charset_desc, charset_size = detect_charset(password)
    length = len(password)
    entropy = calculate_entropy(length, charset_size)
    actual_hps = benchmark_speed(hash_type)

    return {
        "password": password,
        "hash_type": hash_type,
        "length": length,
        "charset_desc": charset_desc,
        "charset_size": charset_size,
        "entropy_bits": round(entropy, 2),
        "strength_score": -1,   # placeholder; overridden by reporter using actual crack time
        "strength_label": "",
        "actual_hps": actual_hps,
    }
