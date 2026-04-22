"""analyzer.py — Password Analysis (headless, returns pure data dicts)"""

import math
import time
import hashlib

try:
    from zxcvbn import zxcvbn
    ZXCVBN_AVAILABLE = True
except ImportError:
    ZXCVBN_AVAILABLE = False

BENCHMARK_HASHES_PER_SEC = {
    "md5":    10_000_000,
    "sha1":    8_000_000,
    "sha256":  3_000_000,
}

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


def estimate_crack_time(entropy_bits: float, hash_type: str) -> str:
    hps = BENCHMARK_HASHES_PER_SEC.get(hash_type, 5_000_000)
    seconds = (2 ** entropy_bits) / hps
    if seconds < 1:           return "< 1 second"
    if seconds < 60:          return f"~{int(seconds)} seconds"
    if seconds < 3600:        return f"~{int(seconds/60)} minutes"
    if seconds < 86400:       return f"~{int(seconds/3600)} hours"
    if seconds < 31_536_000:  return f"~{int(seconds/86400)} days"
    if seconds < 31_536_000 * 100: return f"~{int(seconds/31_536_000)} years"
    return "centuries"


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
    crack_time = estimate_crack_time(entropy, hash_type)
    score = min(4, max(0, int(entropy / 15)))

    return {
        "hash": target_hash,
        "hash_type": hash_type,
        "length_hint": length_hint,
        "charset_desc": "mixed (estimated)",
        "charset_size": 72,
        "entropy_bits": round(entropy, 2),
        "estimated_crack_time": crack_time,
        "strength_score": score,
        "strength_label": STRENGTH_LABELS[score],
        "actual_hps": actual_hps,
        "feedback": "Analysis based on entropy estimation (hash-only mode)",
    }


def analyze_plaintext(password: str, hash_type: str) -> dict:
    """Full analysis once plaintext is available (post-crack)."""
    charset_desc, charset_size = detect_charset(password)
    length = len(password)
    entropy = calculate_entropy(length, charset_size)
    actual_hps = benchmark_speed(hash_type)
    crack_time = estimate_crack_time(entropy, hash_type)

    if ZXCVBN_AVAILABLE:
        result = zxcvbn(password)
        score = result["score"]
        suggestions = result["feedback"].get("suggestions", [])
        warning = result["feedback"].get("warning", "")
        feedback = warning or (suggestions[0] if suggestions else "No suggestions.")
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
        "strength_label": STRENGTH_LABELS[score],
        "actual_hps": actual_hps,
        "feedback": feedback,
    }
