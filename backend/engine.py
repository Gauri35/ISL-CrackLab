"""engine.py — Core Attack Engine (headless, no UI dependencies)"""

import hashlib
import itertools
import string
import time
import threading
import random
from dataclasses import dataclass

SIMULATED_IPS = (
    ["192.168.1." + str(i) for i in range(10, 60)]
    + ["10.0.0." + str(i) for i in range(1, 50)]
)

DEFAULT_LOCKOUT_THRESHOLD = 5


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
    def __init__(self, target_hash: str, hash_type: str, mode: str,
                 stealth: bool, mutation_engine, max_length: int = 6):
        self.target_hash = target_hash
        self.hash_type = hash_type
        self.mode = mode
        self.stealth = stealth
        self.mutation_engine = mutation_engine
        self.max_length = max_length

        self._found = threading.Event()
        self._done = threading.Event()
        self._result = AttackResult(mode=mode)
        self._lock = threading.Lock()
        self._attempt_count = 0
        self._current_candidate = ""
        self._start_time = 0.0
        self._thread = None

        self._stealth_attempt_count = 0
        self._current_ip = random.choice(SIMULATED_IPS)
        self._ip_rotations = 0
        self._stealth_pauses = 0

    def _hash(self, candidate: str) -> str:
        h = hashlib.new(self.hash_type)
        h.update(candidate.encode("utf-8", errors="ignore"))
        return h.hexdigest()

    def _check(self, candidate: str) -> bool:
        return self._hash(candidate) == self.target_hash

    def _stealth_gate(self):
        self._stealth_attempt_count += 1
        if self._stealth_attempt_count % DEFAULT_LOCKOUT_THRESHOLD == 0:
            pause = random.uniform(2.0, 4.5)
            with self._lock:
                self._stealth_pauses += 1
            time.sleep(pause)
            with self._lock:
                self._current_ip = random.choice(SIMULATED_IPS)
                self._ip_rotations += 1
        else:
            time.sleep(random.uniform(0.05, 0.2))

    def _tick(self, candidate: str):
        with self._lock:
            self._attempt_count += 1
            self._current_candidate = candidate

    def get_stats(self) -> dict:
        elapsed = time.time() - self._start_time if self._start_time else 0
        with self._lock:
            count = self._attempt_count
            candidate = self._current_candidate
            ip = self._current_ip
            pauses = self._stealth_pauses
            rotations = self._ip_rotations
        aps = count / elapsed if elapsed > 0 else 0
        return {
            "attempts": count,
            "elapsed": round(elapsed, 2),
            "aps": round(aps),
            "candidate": candidate,
            "ip": ip,
            "pauses": pauses,
            "rotations": rotations,
        }

    # ── Attack modes ─────────────────────────────────────────────────────────

    def _brute_force(self):
        charset = string.ascii_lowercase + string.digits
        for length in range(1, self.max_length + 1):
            for combo in itertools.product(charset, repeat=length):
                if self._found.is_set():
                    return
                candidate = "".join(combo)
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
        for word in self.mutation_engine.load_wordlist():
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
        for word in self.mutation_engine.load_wordlist():
            if self._found.is_set():
                return
            self._tick(word)
            if self.stealth:
                self._stealth_gate()
            if self._check(word):
                self._found.set()
                self._result.found = True
                self._result.password = word
                self._result.crack_method = "Hybrid — exact word match"
                return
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
                    self._result.crack_method = f"Hybrid — mutation of '{word}' → '{mutated}'"
                    return

    def _credential_stuffing(self):
        accounts = [f"user{i}@example.com" for i in range(1, 21)]
        top_passwords = self.mutation_engine.get_top_passwords_for_stuffing(count=50)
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

    def _run_attack(self):
        attack_map = {
            "bruteforce": self._brute_force,
            "dictionary": self._dictionary_attack,
            "hybrid": self._hybrid_attack,
            "stuffing": self._credential_stuffing,
        }
        attack_map.get(self.mode, self._hybrid_attack)()

        elapsed = time.time() - self._start_time
        with self._lock:
            self._result.attempts = self._attempt_count
            self._result.elapsed = round(elapsed, 3)
            self._result.attempts_per_sec = round(self._attempt_count / max(elapsed, 0.001))
            self._result.stealth_pauses = self._stealth_pauses
            self._result.ip_rotations = self._ip_rotations
            self._result.current_ip = self._current_ip
        self._done.set()

    def start(self):
        """Start the attack in a background thread (non-blocking)."""
        self._start_time = time.time()
        self._thread = threading.Thread(target=self._run_attack, daemon=True)
        self._thread.start()

    def wait(self) -> AttackResult:
        """Block until attack finishes and return the result."""
        if self._thread:
            self._thread.join()
        return self._result

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()
