"use strict";

// ── State ─────────────────────────────────────────────────────────────────────
let selectedMode = "bruteforce";
let selectedHash = "md5";
let eventSource = null;

const MODE_HINTS = {
  bruteforce: "Exhaustive character-by-character search through all combinations.",
  dictionary: "Tests each word in a built-in wordlist directly against the hash.",
  hybrid:     "Dictionary words plus dozens of human-pattern mutations (leet, caps, suffixes).",
  stuffing:   "Sprays common passwords across simulated accounts — demonstrates IP-rotation bypass.",
};

// ── DOM refs ─────────────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);

// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  // Disclaimer buttons
  $("btn-accept").addEventListener("click", acceptDisclaimer);
  $("btn-decline").addEventListener("click", () => {
    document.body.innerHTML = `<div style="display:flex;align-items:center;justify-content:center;height:100vh;font-family:monospace;color:#ff3355;font-size:1.2rem;">Exiting — thank you for reviewing the disclaimer.</div>`;
  });

  // Mode selector
  document.querySelectorAll("#mode-group .btn-option").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#mode-group .btn-option").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      selectedMode = btn.dataset.value;
      $("mode-hint").textContent = MODE_HINTS[selectedMode];
    });
  });

  // Hash selector
  document.querySelectorAll("#hash-group .btn-option").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#hash-group .btn-option").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      selectedHash = btn.dataset.value;
    });
  });

  // Stealth toggle label
  $("stealth-toggle").addEventListener("change", e => {
    $("stealth-label").textContent = e.target.checked
      ? "ON — slow-drip with simulated IP rotation"
      : "OFF — full speed attack";
  });

  // Password input preview
  $("password-input").addEventListener("input", e => {
    const len = e.target.value.length;
    $("pw-meta").textContent = len ? `Length: ${len} chars` : "";
  });

  // Start button
  $("btn-start").addEventListener("click", startAttack);

  // Export
  $("btn-export").addEventListener("click", exportReport);

  // Restart
  $("btn-restart").addEventListener("click", () => location.reload());
});

function acceptDisclaimer() {
  $("disclaimer-overlay").classList.add("hidden");
  $("app").classList.remove("hidden");
  $("app").classList.add("fade-in");
}

// ── Format helpers ────────────────────────────────────────────────────────────
function fmtNum(n) { return Number(n).toLocaleString(); }
function fmtElapsed(sec) {
  const m = Math.floor(sec / 60), s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s.toFixed(0)).padStart(2, "0")}`;
}

// ── Analysis grid builder ─────────────────────────────────────────────────────
function renderAnalysisGrid(container, items) {
  container.innerHTML = items.map(({ label, value, cls }) => `
    <div class="analysis-item">
      <div class="ai-label">${label}</div>
      <div class="ai-value ${cls || ""}">${value}</div>
    </div>`).join("");
}

function strengthClass(score) { return `strength-${score}`; }

// ── Start attack ─────────────────────────────────────────────────────────────
async function startAttack() {
  const password = $("password-input").value.trim();
  if (!password) { alert("Please enter a target password."); return; }

  const stealth = $("stealth-toggle").checked;

  $("btn-start").disabled = true;
  $("btn-start").textContent = "Launching...";

  let preAnalysis;
  try {
    const res = await fetch("/api/attack/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: selectedMode, hash_type: selectedHash, stealth, password }),
    });
    const data = await res.json();
    if (!res.ok) { throw new Error(data.error || "Server error"); }
    preAnalysis = data.pre_analysis;
  } catch (err) {
    alert("Failed to start attack: " + err.message);
    $("btn-start").disabled = false;
    $("btn-start").innerHTML = '<span class="btn-icon">⚡</span> Launch Attack';
    return;
  }

  // Show pre-analysis
  showPreAnalysis(preAnalysis);

  // Show progress section
  show($("section-progress"));
  if (stealth) { $("stealth-row").classList.remove("hidden"); }

  // Start SSE stream
  startStream();
}

function showPreAnalysis(a) {
  const score = a.strength_score;
  renderAnalysisGrid($("preanalysis-grid"), [
    { label: "Hash Algorithm",      value: a.hash_type.toUpperCase() },
    { label: "Target Hash",         value: a.hash.slice(0, 20) + "…" },
    { label: "Est. Length",         value: a.length_hint + " chars" },
    { label: "Charset",             value: a.charset_desc },
    { label: "Entropy",             value: a.entropy_bits + " bits" },
    { label: "Est. Crack Time",     value: a.estimated_crack_time },
    { label: "Machine Speed",       value: fmtNum(a.actual_hps) + " h/s" },
    { label: "Strength (Est.)",     value: a.strength_label, cls: strengthClass(score) },
  ]);
  show($("section-preanalysis"));
}

// ── SSE stream ────────────────────────────────────────────────────────────────
function startStream() {
  if (eventSource) eventSource.close();
  eventSource = new EventSource("/api/attack/stream");

  eventSource.onmessage = e => {
    const data = JSON.parse(e.data);

    if (data.type === "progress") {
      $("stat-attempts").textContent = fmtNum(data.attempts);
      $("stat-speed").textContent    = fmtNum(data.aps);
      $("stat-elapsed").textContent  = fmtElapsed(data.elapsed);
      $("stat-candidate").textContent = data.candidate || "—";
      if ($("stealth-row").classList.contains("hidden") === false) {
        $("stat-ip").textContent        = data.ip;
        $("stat-pauses").textContent    = data.pauses;
        $("stat-rotations").textContent = data.rotations;
      }
    } else if (data.type === "complete") {
      eventSource.close();
      $("section-progress").querySelector(".pulse-dot").style.display = "none";
      showResults(data.report);
    } else if (data.type === "error") {
      eventSource.close();
      alert("Attack error: " + data.message);
    }
  };

  eventSource.onerror = () => {
    // SSE closes naturally after 'complete'; only alert if still running
    if (eventSource.readyState === EventSource.CLOSED) return;
    eventSource.close();
  };
}

// ── Results ───────────────────────────────────────────────────────────────────
function showResults(report) {
  const banner = $("result-banner");
  const meta   = $("result-meta");

  if (report.found) {
    banner.className = "result-cracked";
    banner.innerHTML = `
      <div class="result-status">🔓 CRACKED!</div>
      <div class="result-pw">${esc(report.password)}</div>
      <div style="font-size:.82rem;color:var(--muted);margin-top:.25rem">${esc(report.crack_method)}</div>`;
  } else {
    banner.className = "result-notfound";
    banner.innerHTML = `
      <div class="result-status">❌ NOT FOUND</div>
      <p style="color:var(--muted);margin-top:.5rem;font-size:.85rem">
        Password not in search space. Try a different mode or extend the wordlist.
      </p>`;
  }

  meta.innerHTML = [
    ["Mode",         report.mode],
    ["Algorithm",    report.hash_type.toUpperCase()],
    ["Stealth",      report.stealth ? "ON 🔴" : "OFF"],
    ["Time",         report.elapsed + "s"],
    ["Attempts",     fmtNum(report.attempts)],
    ["Speed",        fmtNum(report.attempts_per_sec) + " /s"],
    ...(report.stealth ? [
      ["Stealth Pauses",   report.stealth_pauses],
      ["IP Rotations",     report.ip_rotations],
    ] : []),
  ].map(([k, v]) => `<div class="result-meta-item"><strong>${k}:</strong> ${v}</div>`).join("");

  show($("section-results"));

  // Post-analysis
  if (report.found && report.post_analysis) {
    showPostAnalysis(report);
  }

  // Export section
  show($("section-export"));

  // Scroll to results
  $("section-results").scrollIntoView({ behavior: "smooth", block: "start" });
}

function showPostAnalysis(report) {
  const a = report.post_analysis;
  const score = a.strength_score;

  renderAnalysisGrid($("postanalysis-grid"), [
    { label: "Password",        value: esc(a.password) },
    { label: "Length",          value: a.length + " chars" },
    { label: "Charset",         value: a.charset_desc },
    { label: "Entropy",         value: a.entropy_bits + " bits" },
    { label: "Strength",        value: a.strength_label, cls: strengthClass(score) },
    { label: "Est. Crack Time", value: a.estimated_crack_time },
    { label: "Feedback",        value: esc(a.feedback) },
  ]);

  // Why it failed
  if (report.why_failed && report.why_failed.length) {
    const list = $("why-list");
    list.innerHTML = report.why_failed.map(r => `<li>${esc(r)}</li>`).join("");
    $("why-failed-box").classList.remove("hidden");
  }

  // Stronger alternative
  if (report.stronger_alternative) {
    $("stronger-value").textContent = report.stronger_alternative;
    $("stronger-box").classList.remove("hidden");
  }

  show($("section-postanalysis"));
}

// ── Export ────────────────────────────────────────────────────────────────────
async function exportReport() {
  $("export-msg").textContent = "Exporting…";
  try {
    const res = await fetch("/api/report/export", { method: "POST" });
    const data = await res.json();
    if (res.ok) {
      $("export-msg").textContent = `✓ Saved as ${data.filename}`;
    } else {
      $("export-msg").textContent = "Error: " + data.error;
    }
  } catch {
    $("export-msg").textContent = "Export failed.";
  }
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function show(el) {
  el.classList.remove("hidden");
  el.classList.add("fade-in");
}

function esc(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
