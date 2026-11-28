#!/usr/bin/env python3
"""
ASTERIX UI — One UI-Inspired Cybernetic Desktop & Mobile Shell
Zero External Dependencies (100% Python 3 Standard Library)

Architecture:
  - Viewing Area (Top 30%): Large title telemetry, clock, active Mission Mode,
    CPU / RAM / Storage / Network HUD.
  - Interaction Area (Bottom 70%): Thumb-reachable 24px squircle Quick Tiles,
    Edge Panel arsenal drawer, Mission Context Switcher, Vault explorer,
    and Ephemeral Scratch Sandbox (Temp-Space) with instant shred.
  - Supports Web UI (http://127.0.0.1:7777) and pure ANSI Terminal HUD (--tui).
"""

import argparse
import hashlib
import http.server
import json
import os
import platform
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any, Dict, List

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MODE_STATE_FILE = Path.home() / ".asterix_oneui_mode.json"
SANDBOX_BASE = Path(tempfile.gettempdir()) / "asterix_tempspace"

MISSION_MODES: Dict[str, Dict[str, Any]] = {
    "standard": {
        "label": "Standard OS",
        "accent": "#3B82F6",
        "desc": "Balanced daily developer and systems telemetry workspace.",
        "services": ["sshd"],
        "env": {"ASTERIX_MODE": "standard", "ASTERIX_LOG_LEVEL": "info"},
    },
    "recon": {
        "label": "Recon Mode",
        "accent": "#00E5FF",
        "desc": "Optimized for network mapping, DNS audits, and persistent scan logging.",
        "services": ["sshd", "tor"],
        "env": {"ASTERIX_MODE": "recon", "ASTERIX_VAULT_TARGET": "scans"},
    },
    "dev": {
        "label": "Dev Studio",
        "accent": "#10B981",
        "desc": "Focuses workspace on Rust/C compilation, Debian PRoot, and Git trees.",
        "services": ["sshd", "http"],
        "env": {"ASTERIX_MODE": "dev", "CARGO_TERM_COLOR": "always"},
    },
    "stealth": {
        "label": "Stealth / Ghost",
        "accent": "#A855F7",
        "desc": "Reduces telemetry noise, prioritizes Tor routing and encrypted scratch space.",
        "services": ["tor"],
        "env": {"ASTERIX_MODE": "stealth", "HISTFILE": "/dev/null"},
    },
    "recovery": {
        "label": "Recovery & Heal",
        "accent": "#F59E0B",
        "desc": "Self-healing diagnostics for PRoot, locks, DNS resolvers, and manifests.",
        "services": [],
        "env": {"ASTERIX_MODE": "recovery"},
    },
}


def get_persistent_dir() -> Path:
    for cand in [Path("/asterix_persistent"), Path.home() / "asterix_persistent", Path.home() / ".asterix_storage"]:
        if cand.exists():
            return cand
    return Path.home() / "asterix_persistent"


def get_active_mode() -> str:
    if MODE_STATE_FILE.exists():
        try:
            data = json.loads(MODE_STATE_FILE.read_text(encoding="utf-8"))
            mode = data.get("mode", "standard")
            if mode in MISSION_MODES:
                return mode
        except Exception:
            pass
    return "standard"


def set_active_mode(mode: str) -> Dict[str, Any]:
    if mode not in MISSION_MODES:
        return {"ok": False, "error": f"Unknown mode: {mode}"}
    payload = {"mode": mode, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"), **MISSION_MODES[mode]}
    try:
        MODE_STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        env_exports = "\n".join(f'export {k}="{v}"' for k, v in MISSION_MODES[mode]["env"].items())
        (Path.home() / ".asterix_env_mode").write_text(env_exports + "\n", encoding="utf-8")
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "mode": mode, "details": MISSION_MODES[mode]}


def _check_tcp_port(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.15)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except Exception:
        return False


def collect_telemetry() -> Dict[str, Any]:
    """Collect real, zero-dependency host telemetry across Windows, Linux, and Termux."""
    mem_total_mb = 0
    mem_avail_mb = 0
    load_1m = "0.00"
    battery_pct = None

    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        try:
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("MemTotal:"):
                    mem_total_mb = int(line.split()[1]) // 1024
                elif line.startswith("MemAvailable:"):
                    mem_avail_mb = int(line.split()[1]) // 1024
        except Exception:
            pass
    elif sys.platform == "win32":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                mem_total_mb = int(stat.ullTotalPhys // (1024 * 1024))
                mem_avail_mb = int(stat.ullAvailPhys // (1024 * 1024))
        except Exception:
            pass

    loadavg = Path("/proc/loadavg")
    if loadavg.exists():
        try:
            load_1m = loadavg.read_text(encoding="utf-8", errors="ignore").strip().split()[0]
        except Exception:
            pass

    ps_dir = Path("/sys/class/power_supply")
    if ps_dir.exists():
        for dev in sorted(ps_dir.iterdir()):
            cap = dev / "capacity"
            if cap.exists():
                try:
                    battery_pct = int(cap.read_text(encoding="utf-8", errors="ignore").strip())
                    break
                except Exception:
                    pass

    pdir = get_persistent_dir()
    try:
        du = shutil.disk_usage(str(pdir if pdir.exists() else Path.home()))
        disk_free_gb = round(du.free / (1024 ** 3), 1)
        disk_total_gb = round(du.total / (1024 ** 3), 1)
    except Exception:
        disk_free_gb, disk_total_gb = 0.0, 0.0

    local_ip = "127.0.0.1"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.2)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
    except Exception:
        pass

    is_termux = "com.termux" in os.environ.get("PREFIX", "") or Path("/data/data/com.termux/files/usr").exists()
    deb_rootfs = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "var/lib/proot-distro/installed-rootfs/debian"

    sandboxes = []
    if SANDBOX_BASE.exists():
        for entry in sorted(SANDBOX_BASE.iterdir()):
            if entry.is_dir():
                files = sum(1 for _ in entry.rglob("*") if _.is_file())
                sandboxes.append({"name": entry.name, "path": str(entry), "files": files})

    return {
        "hostname": socket.gethostname(),
        "os": platform.system(),
        "arch": platform.machine(),
        "is_termux": is_termux,
        "debian_proot_ready": deb_rootfs.exists(),
        "cpu_cores": os.cpu_count() or 1,
        "load_1m": load_1m,
        "mem_total_mb": mem_total_mb,
        "mem_avail_mb": mem_avail_mb,
        "mem_used_pct": round(((mem_total_mb - mem_avail_mb) / mem_total_mb) * 100, 1) if mem_total_mb else 0.0,
        "disk_free_gb": disk_free_gb,
        "disk_total_gb": disk_total_gb,
        "battery_pct": battery_pct,
        "local_ip": local_ip,
        "active_mode": get_active_mode(),
        "modes": MISSION_MODES,
        "services": {
            "sshd": _check_tcp_port(8022) or _check_tcp_port(22),
            "http_drop": _check_tcp_port(8080),
            "kex_vnc": _check_tcp_port(5901),
            "tor_socks": _check_tcp_port(9050),
        },
        "vault_root": str(pdir),
        "sandboxes": sandboxes,
        "timestamp": time.strftime("%H:%M:%S"),
    }


def list_vault_folders() -> List[Dict[str, Any]]:
    pdir = get_persistent_dir()
    out: List[Dict[str, Any]] = []
    if not pdir.exists():
        return out
    for item in sorted(pdir.iterdir()):
        if item.is_dir():
            count = sum(1 for _ in item.iterdir())
            out.append({"name": item.name, "path": str(item), "items": count})
    return out


def create_temp_sandbox(label: str = "scratch") -> Dict[str, Any]:
    safe_label = "".join(c for c in label if c.isalnum() or c in ("-", "_"))[:24] or "scratch"
    SANDBOX_BASE.mkdir(parents=True, exist_ok=True)
    sb_dir = SANDBOX_BASE / f"{safe_label}_{int(time.time())}"
    sb_dir.mkdir(parents=True, exist_ok=True)
    readme = sb_dir / "SANDBOX_INFO.txt"
    readme.write_text(
        f"ASTERIX Ephemeral Temp-Space\nCreated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Purpose: Isolated scratch directory for untrusted artifacts. Shred when done.\n",
        encoding="utf-8",
    )
    return {"ok": True, "name": sb_dir.name, "path": str(sb_dir)}


def shred_temp_sandboxes() -> Dict[str, Any]:
    removed = 0
    if SANDBOX_BASE.exists():
        for f in SANDBOX_BASE.rglob("*"):
            if f.is_file():
                try:
                    size = f.stat().st_size
                    if size > 0:
                        f.write_bytes(b"\x00" * min(size, 65536))
                except Exception:
                    pass
        for d in sorted(SANDBOX_BASE.iterdir()):
            if d.is_dir():
                removed += 1
        shutil.rmtree(SANDBOX_BASE, ignore_errors=True)
    return {"ok": True, "shredded_sandboxes": removed}


def run_quick_action(action: str, arg: str = "") -> Dict[str, Any]:
    if action == "set_mode":
        return set_active_mode(arg)
    if action == "sandbox_create":
        return create_temp_sandbox(arg or "mission")
    if action == "sandbox_shred":
        return shred_temp_sandboxes()
    if action == "probe_ports":
        target = arg.strip() or "127.0.0.1"
        open_ports = []
        for p in [22, 80, 443, 445, 5901, 7777, 8022, 8080, 9050]:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.25)
                    if s.connect_ex((target, p)) == 0:
                        open_ports.append(p)
            except Exception:
                pass
        return {"ok": True, "target": target, "open_ports": open_ports}
    if action == "debian_doctor":
        mgr = REPO_ROOT / "scripts-hub" / "ax-debian-manager.py"
        if mgr.exists():
            res = subprocess.run([sys.executable, str(mgr), "doctor", "--json"], capture_output=True, text=True, timeout=15)
            try:
                return {"ok": True, "doctor": json.loads(res.stdout)}
            except Exception:
                return {"ok": True, "output": res.stdout.strip()}
        return {"ok": False, "error": "ax-debian-manager.py not found"}
    if action == "release_verify":
        verifier = REPO_ROOT / "scripts-hub" / "ax-release-verify.py"
        if verifier.exists():
            res = subprocess.run([sys.executable, str(verifier)], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": res.stdout.strip()[-1200:]}
        return {"ok": False, "error": "ax-release-verify.py not found"}
    if action == "hash_text":
        digest = hashlib.sha256(arg.encode("utf-8")).hexdigest()
        return {"ok": True, "sha256": digest}
    return {"ok": False, "error": f"Unsupported action: {action}"}


ONE_UI_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" />
<title>ASTERIX One UI — Cybernetic Command Shell</title>
<style>
  :root {
    --bg: #05070c;
    --surface: #111622;
    --surface-2: #182032;
    --border: rgba(255,255,255,0.08);
    --text: #f3f6fc;
    --muted: #8b98b8;
    --accent: #3b82f6;
    --cyan: #00e5ff;
    --green: #10b981;
    --amber: #f59e0b;
    --radius: 26px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at top right, #0d1b33 0%, var(--bg) 55%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    overflow-x: hidden;
  }
  /* ONE UI VIEWING AREA (TOP ~30%) */
  .viewing-area {
    padding: 36px 24px 20px;
    max-width: 1120px;
    width: 100%;
    margin: 0 auto;
    min-height: 27vh;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    gap: 14px;
  }
  .top-pill-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }
  .brand-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    border-radius: 999px;
    background: rgba(59,130,246,0.14);
    border: 1px solid rgba(59,130,246,0.35);
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--cyan);
  }
  .hero-title {
    font-size: clamp(2rem, 5vw, 3.2rem);
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.05;
  }
  .hero-sub {
    color: var(--muted);
    font-size: 0.96rem;
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
  }
  .kpi-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 10px;
    margin-top: 6px;
  }
  .kpi {
    background: rgba(17,22,34,0.85);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 12px 14px;
  }
  .kpi-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .kpi-val { font-size: 1.15rem; font-weight: 700; margin-top: 4px; color: var(--text); }

  /* ONE UI INTERACTION AREA (BOTTOM ~70%) */
  .interaction-area {
    flex: 1;
    max-width: 1120px;
    width: 100%;
    margin: 0 auto;
    padding: 10px 20px 92px;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
    gap: 16px;
    align-content: start;
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    box-shadow: 0 18px 40px rgba(0,0,0,0.35);
  }
  .card h2 {
    font-size: 0.95rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted);
    margin-bottom: 14px;
  }
  .tile-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
  }
  .tile {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 14px;
    color: var(--text);
    cursor: pointer;
    text-align: left;
    transition: transform 0.14s ease, border-color 0.14s ease, background 0.14s ease;
  }
  .tile:hover { transform: translateY(-2px); border-color: var(--accent); }
  .tile.active {
    background: linear-gradient(135deg, rgba(59,130,246,0.28), rgba(0,229,255,0.12));
    border-color: var(--cyan);
  }
  .tile-title { font-weight: 700; font-size: 0.92rem; }
  .tile-sub { font-size: 0.76rem; color: var(--muted); margin-top: 4px; }

  .svc-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 12px;
    border-radius: 16px;
    background: var(--surface-2);
    margin-bottom: 8px;
    font-size: 0.88rem;
  }
  .badge {
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
  }
  .badge.on { background: rgba(16,185,129,0.18); color: var(--green); }
  .badge.off { background: rgba(139,152,184,0.15); color: var(--muted); }

  .console-out {
    background: #060911;
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 12px;
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
    font-size: 12px;
    color: #b8f3ff;
    min-height: 120px;
    max-height: 210px;
    overflow-y: auto;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .input-row { display: flex; gap: 8px; margin-bottom: 10px; }
  input[type=text] {
    flex: 1;
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 10px 14px;
    color: var(--text);
    outline: none;
  }
  button.btn {
    background: var(--accent);
    color: white;
    border: none;
    border-radius: 14px;
    padding: 10px 14px;
    font-weight: 600;
    cursor: pointer;
  }
  button.btn.warn { background: #dc2626; }

  /* ONE UI FLOATING BOTTOM DOCK + EDGE PANEL HANDLE */
  .bottom-dock {
    position: fixed;
    bottom: 14px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(17,22,34,0.92);
    backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 999px;
    padding: 8px 14px;
    display: flex;
    gap: 8px;
    box-shadow: 0 12px 32px rgba(0,0,0,0.55);
    z-index: 40;
  }
  .dock-btn {
    background: transparent;
    color: var(--muted);
    border: none;
    padding: 8px 14px;
    border-radius: 999px;
    font-weight: 600;
    cursor: pointer;
    font-size: 0.84rem;
  }
  .dock-btn.active { background: var(--accent); color: #fff; }

  .edge-handle {
    position: fixed;
    right: 0;
    top: 42%;
    width: 14px;
    height: 88px;
    background: linear-gradient(180deg, var(--cyan), var(--accent));
    border-radius: 12px 0 0 12px;
    cursor: pointer;
    opacity: 0.82;
    z-index: 45;
  }
  .edge-drawer {
    position: fixed;
    right: -310px;
    top: 18%;
    width: 290px;
    background: rgba(17,22,34,0.97);
    border: 1px solid rgba(0,229,255,0.3);
    border-radius: 26px 0 0 26px;
    padding: 20px;
    transition: right 0.2s ease;
    z-index: 50;
  }
  .edge-drawer.open { right: 0; }
</style>
</head>
<body>

<section class="viewing-area">
  <div class="top-pill-row">
    <span class="brand-chip">ASTERIX ONE UI // LINUX &amp; MOBILE SHELL</span>
    <span class="brand-chip" id="modeBadge">MODE: STANDARD</span>
  </div>
  <h1 class="hero-title" id="heroClock">ASTERIX OS</h1>
  <div class="hero-sub" id="heroMeta">Loading live system telemetry...</div>
  <div class="kpi-strip">
    <div class="kpi"><div class="kpi-label">CPU / Load</div><div class="kpi-val" id="kpiCpu">--</div></div>
    <div class="kpi"><div class="kpi-label">Memory</div><div class="kpi-val" id="kpiMem">--</div></div>
    <div class="kpi"><div class="kpi-label">Storage Free</div><div class="kpi-val" id="kpiDisk">--</div></div>
    <div class="kpi"><div class="kpi-label">Host IP / Power</div><div class="kpi-val" id="kpiNet">--</div></div>
  </div>
</section>

<main class="interaction-area">
  <div class="card">
    <h2>Mission Context Modes (Routines)</h2>
    <div class="tile-grid" id="modeGrid"></div>
  </div>

  <div class="card">
    <h2>Active Subsystems &amp; Daemons</h2>
    <div id="svcList"></div>
    <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;">
      <button class="btn" onclick="triggerAction('debian_doctor','')">Run Debian Doctor</button>
      <button class="btn" onclick="triggerAction('release_verify','')">Verify SHA-256</button>
    </div>
  </div>

  <div class="card">
    <h2>Ephemeral Temp-Space Sandbox</h2>
    <div class="input-row">
      <input type="text" id="sbLabel" placeholder="Sandbox label (e.g. payload-test)" />
      <button class="btn" onclick="triggerAction('sandbox_create', document.getElementById('sbLabel').value)">Create</button>
      <button class="btn warn" onclick="triggerAction('sandbox_shred','')">Shred All</button>
    </div>
    <div id="sbList" style="font-size:0.84rem;color:var(--muted);"></div>
  </div>

  <div class="card">
    <h2>Quick Network Probe &amp; Telemetry Log</h2>
    <div class="input-row">
      <input type="text" id="probeHost" value="127.0.0.1" placeholder="Target IP or hostname" />
      <button class="btn" onclick="triggerAction('probe_ports', document.getElementById('probeHost').value)">Probe Ports</button>
    </div>
    <div class="console-out" id="consoleOut">[OK] ASTERIX One UI ready. Select a Mission Mode or run diagnostics.</div>
  </div>
</main>

<div class="edge-handle" title="Toggle Edge Arsenal Panel" onclick="toggleEdge()"></div>
<aside class="edge-drawer" id="edgeDrawer">
  <h3 style="margin-bottom:10px;color:var(--cyan);">Edge Arsenal</h3>
  <p style="font-size:0.8rem;color:var(--muted);margin-bottom:12px;">Quick Linux &amp; NetHunter CLI shortcuts:</p>
  <div class="svc-row"><span>Enter Debian</span><code>nh</code></div>
  <div class="svc-row"><span>Root Shell</span><code>nh -r</code></div>
  <div class="svc-row"><span>KeX Desktop</span><code>kex start</code></div>
  <div class="svc-row"><span>Services</span><code>ax service status</code></div>
  <div class="svc-row"><span>Tool Suites</span><code>ax debian profile</code></div>
  <button class="btn" style="width:100%;margin-top:8px;" onclick="toggleEdge()">Close Drawer</button>
</aside>

<nav class="bottom-dock">
  <button class="dock-btn active" onclick="refreshTelemetry()">Telemetry</button>
  <button class="dock-btn" onclick="triggerAction('debian_doctor','')">Debian PRoot</button>
  <button class="dock-btn" onclick="triggerAction('release_verify','')">Integrity</button>
  <button class="dock-btn" onclick="toggleEdge()">Edge Panel</button>
</nav>

<script>
function toggleEdge() {
  document.getElementById('edgeDrawer').classList.toggle('open');
}

function logOut(obj) {
  const el = document.getElementById('consoleOut');
  el.textContent = typeof obj === 'string' ? obj : JSON.stringify(obj, null, 2);
}

async function triggerAction(action, arg) {
  const res = await fetch('/api/action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, arg })
  });
  const data = await res.json();
  logOut(data);
  await refreshTelemetry();
}

async function refreshTelemetry() {
  const res = await fetch('/api/telemetry');
  const d = await res.json();
  document.getElementById('heroClock').textContent = `${d.hostname} // ${d.timestamp}`;
  document.getElementById('heroMeta').textContent =
    `${d.os} (${d.arch}) | Termux: ${d.is_termux ? 'YES' : 'NO'} | Debian PRoot: ${d.debian_proot_ready ? 'READY' : 'HOST'}`;
  document.getElementById('modeBadge').textContent = `MODE: ${d.active_mode.toUpperCase()}`;
  document.getElementById('kpiCpu').textContent = `${d.cpu_cores} cores (${d.load_1m})`;
  document.getElementById('kpiMem').textContent = d.mem_total_mb ? `${d.mem_avail_mb}/${d.mem_total_mb} MB` : 'N/A';
  document.getElementById('kpiDisk').textContent = `${d.disk_free_gb}/${d.disk_total_gb} GB`;
  document.getElementById('kpiNet').textContent = d.battery_pct !== null ? `${d.local_ip} (${d.battery_pct}%)` : d.local_ip;

  const modeGrid = document.getElementById('modeGrid');
  modeGrid.innerHTML = '';
  for (const [key, info] of Object.entries(d.modes)) {
    const btn = document.createElement('button');
    btn.className = 'tile' + (key === d.active_mode ? ' active' : '');
    btn.innerHTML = `<div class="tile-title">${info.label}</div><div class="tile-sub">${info.desc}</div>`;
    btn.onclick = () => triggerAction('set_mode', key);
    modeGrid.appendChild(btn);
  }

  const svcList = document.getElementById('svcList');
  svcList.innerHTML = Object.entries(d.services).map(([name, up]) =>
    `<div class="svc-row"><span>${name}</span><span class="badge ${up ? 'on' : 'off'}">${up ? 'ACTIVE' : 'STOPPED'}</span></div>`
  ).join('');

  const sbList = document.getElementById('sbList');
  sbList.innerHTML = d.sandboxes.length
    ? d.sandboxes.map(s => `<div>* ${s.name} (${s.files} files) -> <code>${s.path}</code></div>`).join('')
    : 'No active temporary sandboxes.';
}

refreshTelemetry();
setInterval(refreshTelemetry, 5000);
</script>
</body>
</html>
"""


class AsterixUIHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            raw = ONE_UI_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/api/telemetry":
            self._send_json(200, collect_telemetry())
        elif parsed.path == "/api/vault":
            self._send_json(200, {"vault_root": str(get_persistent_dir()), "folders": list_vault_folders()})
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/action":
            self._send_json(404, {"error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": "Invalid JSON"})
            return
        action = str(data.get("action", ""))
        arg = str(data.get("arg", ""))
        self._send_json(200, run_quick_action(action, arg))


def render_tui_snapshot() -> None:
    """Renders the Samsung One UI Viewing/Interaction split inside any ASCII terminal."""
    t = collect_telemetry()
    c_cyan = "\033[38;5;51m"
    c_green = "\033[38;5;46m"
    c_yellow = "\033[38;5;220m"
    c_bold = "\033[1m"
    c_dim = "\033[2m"
    c_reset = "\033[0m"

    print(f"\n{c_cyan}{c_bold}  +----------------------------------------------------------------------+")
    print(f"  |                    ASTERIX ONE UI // VIEWING HUD                     |")
    print(f"  +----------------------------------------------------------------------+{c_reset}")
    print(f"    Host: {c_bold}{t['hostname']}{c_reset} ({t['os']} / {t['arch']})   Clock: {t['timestamp']}")
    print(f"    Mode: {c_green}{t['active_mode'].upper()}{c_reset}   CPU: {t['cpu_cores']} cores ({t['load_1m']})   IP: {t['local_ip']}")
    print(f"    RAM:  {t['mem_avail_mb']}/{t['mem_total_mb']} MB free   Disk: {t['disk_free_gb']}/{t['disk_total_gb']} GB free")
    print(f"\n{c_cyan}{c_bold}  +----------------------------------------------------------------------+")
    print(f"  |                  INTERACTION ZONE // QUICK TILES                     |")
    print(f"  +----------------------------------------------------------------------+{c_reset}")
    for key, info in t["modes"].items():
        mark = "[*]" if key == t["active_mode"] else "[ ]"
        print(f"    {mark} {key:<10} - {c_dim}{info['desc']}{c_reset}")
    print(f"\n    Services: sshd={'ON' if t['services']['sshd'] else 'OFF'} | kex={'ON' if t['services']['kex_vnc'] else 'OFF'} | tor={'ON' if t['services']['tor_socks'] else 'OFF'} | http={'ON' if t['services']['http_drop'] else 'OFF'}")
    print(f"    Launch Web UI: {c_yellow}ax ui start --port 7777{c_reset}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="ASTERIX One UI Desktop & Mobile Shell")
    parser.add_argument("command", nargs="?", default="start", choices=["start", "tui", "status", "mode", "sandbox"], help="Action to perform")
    parser.add_argument("value", nargs="?", default="", help="Optional argument (mode name or sandbox subcommand)")
    parser.add_argument("--port", type=int, default=7777, help="HTTP bind port (default: 7777)")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind host (default: 127.0.0.1)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open browser")
    args = parser.parse_args()

    if args.command in ("tui", "status"):
        render_tui_snapshot()
        return

    if args.command == "mode":
        if not args.value:
            print(f"Current Mission Mode: {get_active_mode()}")
            print(f"Available: {', '.join(MISSION_MODES.keys())}")
            return
        print(json.dumps(set_active_mode(args.value), indent=2))
        return

    if args.command == "sandbox":
        if args.value == "shred":
            print(json.dumps(shred_temp_sandboxes(), indent=2))
        else:
            print(json.dumps(create_temp_sandbox(args.value or "scratch"), indent=2))
        return

    socketserver.TCPServer.allow_reuse_address = True
    url = f"http://{args.host}:{args.port}"
    print(f"[OK] ASTERIX One UI active at {url} (Ctrl+C to stop)")
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    with socketserver.ThreadingTCPServer((args.host, args.port), AsterixUIHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[OK] ASTERIX One UI stopped.")


if __name__ == "__main__":
    main()
