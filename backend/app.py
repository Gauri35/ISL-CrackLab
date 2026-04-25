"""app.py — Flask web server: serves frontend and exposes attack API."""

import os
import sys
import json
import hashlib
import threading
import time

from flask import Flask, request, jsonify, Response, send_from_directory

# Make intra-backend imports work when run from any working directory
sys.path.insert(0, os.path.dirname(__file__))

from engine import AttackEngine
from analyzer import analyze_from_hash, analyze_plaintext
from reporter import build_report, export_txt
from wordlist import MutationEngine

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")

# ── Global single-session attack state ───────────────────────────────────────
_state_lock = threading.Lock()
_state = {
    "status": "idle",       # idle | running | complete | error
    "engine": None,
    "report": None,
    "error": None,
}


def _reset_state():
    with _state_lock:
        _state["status"] = "idle"
        _state["engine"] = None
        _state["report"] = None
        _state["error"] = None


# ── Static frontend ───────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


# ── Attack API ────────────────────────────────────────────────────────────────

@app.route("/api/attack/start", methods=["POST"])
def start_attack():
    data = request.get_json(force=True)
    mode = data.get("mode", "hybrid")
    hash_type = data.get("hash_type", "md5")
    stealth = bool(data.get("stealth", False))
    password = data.get("password", "").strip()

    if not password:
        return jsonify({"error": "Password is required"}), 400
    if hash_type not in ("md5", "sha1", "sha256"):
        return jsonify({"error": "Invalid hash type"}), 400
    if mode not in ("bruteforce", "dictionary", "hybrid", "stuffing"):
        return jsonify({"error": "Invalid mode"}), 400

    # Hash immediately; discard plaintext
    h = hashlib.new(hash_type)
    h.update(password.encode())
    target_hash = h.hexdigest()
    pw_length = len(password)

    pre_analysis = analyze_from_hash(target_hash, hash_type, pw_length)

    rockyou_path = os.path.join(os.path.dirname(__file__), "..", "rockyou.txt")
    mutation_engine = MutationEngine(wordlist_path=rockyou_path)
    engine = AttackEngine(
        target_hash=target_hash,
        hash_type=hash_type,
        mode=mode,
        stealth=stealth,
        mutation_engine=mutation_engine,
        max_length=min(pw_length + 1, 7),
    )

    with _state_lock:
        _state["status"] = "running"
        _state["engine"] = engine
        _state["report"] = None
        _state["error"] = None

    def _run():
        try:
            engine.start()
            result = engine.wait()
            post_analysis = (
                analyze_plaintext(result.password, hash_type) if result.found else None
            )
            report = build_report(result, pre_analysis, post_analysis, mode, hash_type, stealth)
            with _state_lock:
                _state["report"] = report
                _state["status"] = "complete"
        except Exception as exc:
            with _state_lock:
                _state["error"] = str(exc)
                _state["status"] = "error"

    threading.Thread(target=_run, daemon=True).start()

    return jsonify({"status": "started", "pre_analysis": pre_analysis})


@app.route("/api/attack/stream")
def attack_stream():
    """Server-Sent Events — streams live progress then the final report."""

    def generate():
        while True:
            with _state_lock:
                status = _state["status"]
                engine = _state["engine"]
                report = _state["report"]
                error = _state["error"]

            if status == "running" and engine:
                stats = engine.get_stats()
                yield f"data: {json.dumps({'type': 'progress', **stats})}\n\n"
                time.sleep(0.25)

            elif status == "complete":
                yield f"data: {json.dumps({'type': 'complete', 'report': report})}\n\n"
                break

            elif status == "error":
                yield f"data: {json.dumps({'type': 'error', 'message': error})}\n\n"
                break

            else:
                time.sleep(0.1)

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.route("/api/report/export", methods=["POST"])
def export_report():
    with _state_lock:
        report = _state["report"]

    if not report:
        return jsonify({"error": "No completed attack to export"}), 404

    try:
        filename = export_txt(report, REPORTS_DIR)
        return jsonify({"status": "ok", "filename": filename})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/status")
def status():
    with _state_lock:
        return jsonify({"status": _state["status"]})
