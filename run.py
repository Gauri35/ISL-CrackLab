#!/usr/bin/env python3
"""run.py — Start the CrackLab web UI."""

import sys
import os
import threading
import webbrowser
import time

# Add backend to path so app.py can import its siblings
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from backend.app import app

PORT = 5000
URL = f"http://127.0.0.1:{PORT}"


def _open_browser():
    time.sleep(1.2)
    webbrowser.open(URL)


if __name__ == "__main__":
    print(f"\n  CrackLab is running at  {URL}")
    print("  Press Ctrl+C to stop.\n")
    threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True)
