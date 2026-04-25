"""wordlist.py — Wordlist Loader & Mutation Engine"""

import os
import itertools
from typing import Generator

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

LEET_MAP = {"a": "@", "e": "3", "i": "1", "o": "0", "s": "$", "t": "7", "l": "1", "b": "8"}

COMMON_SUFFIXES = [
    "1", "2", "12", "123", "1234", "12345",
    "!", "@", "#", "!!", "!@#",
    "2020", "2021", "2022", "2023", "2024", "2025",
    "01", "99", "00", "007",
    "1!", "123!", "1234!",
]

COMMON_PREFIXES = ["1", "12", "123", "my", "the", "i", "!", "@", "mr", "ms"]


class MutationEngine:
    def __init__(self, wordlist_path: str = None):
        self.wordlist_path = wordlist_path

    def load_wordlist(self) -> Generator[str, None, None]:
        """Stream words from rockyou.txt (or fall back to built-in list).
        Returns a generator so large files are never fully loaded into memory."""
        if self.wordlist_path and os.path.exists(self.wordlist_path):
            try:
                with open(self.wordlist_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        word = line.strip()
                        if word and len(word) <= 20:
                            yield word
                return
            except Exception:
                pass
        yield from BUILTIN_WORDLIST

    def rule_original(self, word):        return [word]
    def rule_capitalize(self, word):      return [word.capitalize(), word.upper(), word.lower()]
    def rule_toggle_case(self, word):     return ["".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(word))]
    def rule_reversal(self, word):        return [word[::-1]]
    def rule_double(self, word):          return [word + word]
    def rule_suffix(self, word):          return [word + s for s in COMMON_SUFFIXES]
    def rule_prefix(self, word):          return [p + word for p in COMMON_PREFIXES]

    def rule_leet_basic(self, word):
        result = word.lower()
        for char, rep in LEET_MAP.items():
            result = result.replace(char, rep)
        return [result]

    def rule_leet_partial(self, word):
        variants = set()
        w = word.lower()
        for char, rep in LEET_MAP.items():
            if char in w:
                variants.add(w.replace(char, rep, 1))
        return list(variants)

    def rule_leet_with_suffix(self, word):
        leet = self.rule_leet_basic(word)[0]
        return [leet + s for s in ["1", "123", "!", "2024", "2023"]]

    def rule_capitalize_suffix(self, word):
        cap = word.capitalize()
        return [cap + s for s in ["1", "123", "!", "2024", "1!"]]

    def rule_strip_trailing_digits(self, word):
        stripped = word.rstrip("0123456789")
        return [stripped] if stripped and stripped != word else []

    def mutate(self, word: str) -> list[str]:
        candidates = set()
        rules = [
            self.rule_original, self.rule_capitalize, self.rule_toggle_case,
            self.rule_leet_basic, self.rule_leet_partial, self.rule_suffix,
            self.rule_prefix, self.rule_reversal, self.rule_double,
            self.rule_leet_with_suffix, self.rule_capitalize_suffix,
            self.rule_strip_trailing_digits,
        ]
        for rule in rules:
            try:
                for r in rule(word):
                    if r and 3 <= len(r) <= 24:
                        candidates.add(r)
            except Exception:
                continue
        return list(candidates)

    def generate_all(self) -> Generator[str, None, None]:
        yield from self.load_wordlist()

    def get_top_passwords_for_stuffing(self, count: int = 50) -> list[str]:
        base = list(itertools.islice(self.load_wordlist(), count))
        result = []
        for w in base:
            result += [w, w.capitalize(), w + "1", w + "123"]
        return list(dict.fromkeys(result))[:count * 2]

    def count_mutations(self) -> int:
        sample = list(itertools.islice(self.load_wordlist(), 10))
        avg = sum(len(self.mutate(w)) for w in sample) / max(len(sample), 1)
        return int(avg * 14_000_000)  # approximate rockyou.txt size
