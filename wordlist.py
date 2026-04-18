"""
wordlist.py — Wordlist Loader & Mutation Engine
Member C responsibility
Loads wordlist and generates all predictable human password mutations.
"""

import os
import itertools
from typing import Generator


# Built-in top-200 most common passwords (subset of rockyou.txt)
# In production, replace with full rockyou.txt path
BUILTIN_WORDLIST = [
    "hello", "password", "123456", "password1", "12345678", "qwerty", "abc123",
    "monkey", "1234567", "letmein", "trustno1", "dragon", "baseball",
    "iloveyou", "master", "sunshine", "ashley", "bailey", "passw0rd",
    "shadow", "123123", "654321", "superman", "qazwsx", "michael",
    "football", "batman", "welcome", "login", "admin", "admin123",
    "pass", "1234", "test", "charlie", "donald", "password2",
    "qwerty123", "iloveyou1", "princess", "welcome1", "abc1234",
    "starwars", "cheese", "jennifer", "hunter", "thomas", "tigger",
    "zxcvbn", "ginger", "joshua", "jessica", "pepper", "google",
    "1q2w3e4r", "soccer", "monkey1", "maggie", "summer", "flower",
    "harley", "daniel", "robert", "access", "matrix", "austin",
    "buster", "samantha", "hockey", "killer", "andrew", "ranger",
    "purple", "orange", "hammer", "hannah", "jordan", "megan",
    "chocolate", "cookie", "mypass", "secret", "mother", "spider",
    "dallas", "qwertyuiop", "amanda", "password3", "freedom",
    "brandon", "pokemon", "696969", "shadow1", "sparky", "cowboys",
    "marina", "natasha", "mustang", "midnight", "coffee", "chicken",
    "cookie1", "victoria", "samson", "123456789", "1111", "12345",
    "111111", "000000", "999999", "888888", "777777", "1234567890",
    "india", "london", "france", "apple", "mango", "lemon",
    "music", "gaming", "movies", "winter", "autumn", "spring",
    "jessica1", "computer", "internet", "network", "cyber", "hacker",
    "cracker", "security", "encrypt", "decrypt", "firewall", "virus",
    "trojan", "rootkit", "exploit", "payload", "reverse", "shell",
]

# Leet speak substitution map
LEET_MAP = {
    'a': '@', 'e': '3', 'i': '1', 'o': '0',
    's': '$', 't': '7', 'l': '1', 'b': '8',
}

# Common suffixes humans append
COMMON_SUFFIXES = [
    '1', '2', '12', '123', '1234', '12345',
    '!', '@', '#', '!!', '!@#',
    '2020', '2021', '2022', '2023', '2024', '2025',
    '01', '99', '00', '007',
    '1!', '123!', '1234!',
]

# Common prefixes humans prepend
COMMON_PREFIXES = [
    '1', '12', '123', 'my', 'the', 'i', '!', '@', 'mr', 'ms',
]

# Keyboard walk patterns
KEYBOARD_WALKS = [
    'qwerty', 'asdfgh', 'zxcvbn', '1qaz2wsx', 'qweasd',
    '123qwe', 'qwerty1', 'asdf1234',
]


class MutationEngine:
    """
    Generates all predictable human mutations of a base password word.
    Mirrors the rule engine used by tools like Hashcat/John the Ripper.
    """

    def __init__(self, wordlist_path: str = None):
        self.wordlist_path = wordlist_path
        self._wordlist_cache = None

    def load_wordlist(self) -> list[str]:
        """Load wordlist from file or fall back to built-in list."""
        if self._wordlist_cache is not None:
            return self._wordlist_cache

        words = []
        if self.wordlist_path and os.path.exists(self.wordlist_path):
            try:
                with open(self.wordlist_path, 'r', encoding='utf-8', errors='ignore') as f:
                    words = [line.strip() for line in f if line.strip() and len(line.strip()) <= 20]
                print(f"  Loaded {len(words):,} words from {self.wordlist_path}")
            except Exception:
                words = BUILTIN_WORDLIST
        else:
            words = BUILTIN_WORDLIST

        self._wordlist_cache = words
        return words

    # ── Individual mutation rules ────────────────────────────────────────

    def rule_original(self, word: str) -> list[str]:
        return [word]

    def rule_capitalize(self, word: str) -> list[str]:
        return [word.capitalize(), word.upper(), word.lower()]

    def rule_toggle_case(self, word: str) -> list[str]:
        """Alternate case: hElLo"""
        toggled = ''.join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(word))
        return [toggled]

    def rule_leet_basic(self, word: str) -> list[str]:
        """Replace single common chars with leet equivalents."""
        result = word.lower()
        for char, replacement in LEET_MAP.items():
            result = result.replace(char, replacement)
        return [result]

    def rule_leet_partial(self, word: str) -> list[str]:
        """Replace only the most common single substitution."""
        variants = set()
        w = word.lower()
        for char, replacement in LEET_MAP.items():
            if char in w:
                variants.add(w.replace(char, replacement, 1))
        return list(variants)

    def rule_suffix(self, word: str) -> list[str]:
        return [word + s for s in COMMON_SUFFIXES]

    def rule_prefix(self, word: str) -> list[str]:
        return [p + word for p in COMMON_PREFIXES]

    def rule_reversal(self, word: str) -> list[str]:
        return [word[::-1]]

    def rule_double(self, word: str) -> list[str]:
        return [word + word]

    def rule_leet_with_suffix(self, word: str) -> list[str]:
        """Leet + suffix combo: most common real-world pattern."""
        leet = self.rule_leet_basic(word)[0]
        return [leet + s for s in ['1', '123', '!', '2024', '2023']]

    def rule_capitalize_suffix(self, word: str) -> list[str]:
        """Capitalized + suffix: Password123"""
        cap = word.capitalize()
        return [cap + s for s in ['1', '123', '!', '2024', '1!']]

    def rule_strip_trailing_digits(self, word: str) -> list[str]:
        """Strip numbers from end to find base word."""
        stripped = word.rstrip('0123456789')
        if stripped and stripped != word:
            return [stripped]
        return []

    # ── Main mutation generator ──────────────────────────────────────────

    def mutate(self, word: str) -> list[str]:
        """Apply all mutation rules to a word and return unique candidates."""
        candidates = set()

        rules = [
            self.rule_original,
            self.rule_capitalize,
            self.rule_toggle_case,
            self.rule_leet_basic,
            self.rule_leet_partial,
            self.rule_suffix,
            self.rule_prefix,
            self.rule_reversal,
            self.rule_double,
            self.rule_leet_with_suffix,
            self.rule_capitalize_suffix,
            self.rule_strip_trailing_digits,
        ]

        for rule in rules:
            try:
                results = rule(word)
                for r in results:
                    if r and 3 <= len(r) <= 24:
                        candidates.add(r)
            except Exception:
                continue

        return list(candidates)

    def generate_all(self) -> Generator[str, None, None]:
        """Yield all words from wordlist without mutation (dictionary mode)."""
        for word in self.load_wordlist():
            yield word

    def generate_mutated(self) -> Generator[str, None, None]:
        """Yield all mutations of all wordlist words (hybrid mode)."""
        for word in self.load_wordlist():
            for mutated in self.mutate(word):
                yield mutated

    def get_top_passwords_for_stuffing(self, count: int = 50) -> list[str]:
        """Return top N passwords for credential stuffing simulation."""
        base = self.load_wordlist()[:count]
        stuffing_list = []
        for w in base:
            stuffing_list.append(w)
            stuffing_list.append(w.capitalize())
            stuffing_list.append(w + '1')
            stuffing_list.append(w + '123')
        return list(dict.fromkeys(stuffing_list))[:count * 2]

    def count_mutations(self) -> int:
        """Estimate total mutation candidates across full wordlist."""
        sample = self.load_wordlist()[:10]
        avg = sum(len(self.mutate(w)) for w in sample) / max(len(sample), 1)
        return int(avg * len(self.load_wordlist()))
