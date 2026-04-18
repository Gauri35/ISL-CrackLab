# CrackLab — Brute Force Attack Simulator
### Information Security Lab Mini Project

> **Educational use only.** Demonstrates how weak passwords are cracked using
> brute force, dictionary, hybrid, and credential stuffing attacks.

---

## Team & Module Ownership

| Member | Module | File |
|--------|--------|------|
| Member A | Core Attack Engine + Rate-Limit Bypass | `engine.py` |
| Member B | Password Analyzer (entropy, strength) | `analyzer.py` |
| Member C | Wordlist Loader + Mutation Engine | `wordlist.py` |
| Member D | Rich Terminal UI + Report Generator | `ui.py`, `reporter.py` |

---

## Features

- **4 Attack Modes**: Brute Force, Dictionary, Hybrid, Credential Stuffing
- **3 Hash Algorithms**: MD5, SHA-1, SHA-256
- **Mutation Engine**: 12 rule types — leet speak, case variants, suffixes, prefixes, reversal, doubling
- **Stealth Mode**: Rate-limit bypass simulation — slow-drip delays, IP rotation, threshold awareness
- **Pre-Attack Analysis**: Entropy calculation, charset detection, estimated crack time, zxcvbn scoring
- **Post-Attack Report**: Why it failed, stronger alternative, exportable .txt report
- **Live Progress Display**: Real-time attempts/sec, current candidate, stealth indicators

---

## Setup

```bash
pip install -r requirements.txt
python cracklab.py
```

---

## Optional: Use rockyou.txt

Download rockyou.txt and set the path in `wordlist.py`:

```python
# In wordlist.py, line 1 of MutationEngine.__init__:
self.wordlist_path = "/path/to/rockyou.txt"
```

Or pass it at runtime by modifying `cracklab.py` to accept `--wordlist` argument.

---

## Project Structure

```
cracklab/
├── cracklab.py        # Entry point
├── engine.py          # Attack engine (Member A)
├── analyzer.py        # Password analyzer (Member B)
├── wordlist.py        # Mutation engine (Member C)
├── ui.py              # Terminal UI (Member D)
├── reporter.py        # Report generator (Member D)
├── requirements.txt
└── README.md
```

---

## Ethical Use

This tool operates entirely locally on hashes you generate yourself.
No network connections. No real accounts targeted.
Stealth mode bypass is a simulation for educational demonstration only.
