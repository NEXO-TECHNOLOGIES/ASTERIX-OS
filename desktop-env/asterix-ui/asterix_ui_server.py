#!/usr/bin/env python3
"""
ASTERIX UI — One UI 10.5 x Liquid Glass 26 Cybernetic OS & Live-Boot Shell
Zero External Dependencies (100% Python 3 Standard Library)

Design & Systems Architecture:
  - Viewing Area (Top 30%): Large One UI display header, live host clock,
    active Mission Mode, CPU / RAM / MemBox Tier / Storage / Network HUD.
  - Interaction Area (Bottom 70%): Liquid Glass 28px squircle cards,
    embedded Glassy Futuristic Terminal (GlassTerm), Low-RAM MemBox tuner,
    Fixed-Timestep 3D Game Engine runner, Idle-RAM Cluster Mesh monitor,
    Mission Context Switcher, and Ephemeral Temp-Space Sandbox.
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
        "desc": "Balanced daily developer and live-boot systems workspace.",
        "services": ["sshd"],
        "env": {"ASTERIX_MODE": "standard", "ASTERIX_LOG_LEVEL": "info"},
    },
    "recon": {
        "label": "Recon Mode",
        "accent": "#00E5FF",
        "desc": "Optimized for network mapping, DNS audits, and scan vaults.",
        "services": ["sshd", "tor"],
        "env": {"ASTERIX_MODE": "recon", "ASTERIX_VAULT_TARGET": "scans"},
    },
    "dev": {
        "label": "Dev Studio",
        "accent": "#10B981",
        "desc": "Focuses runtime on Rust/C compilation, Debian PRoot, and Git.",
        "services": ["sshd", "http"],
        "env": {"ASTERIX_MODE": "dev", "CARGO_TERM_COLOR": "always"},
    },
    "stealth": {
        "label": "Stealth / Ghost",
        "accent": "#A855F7",
        "desc": "Minimizes telemetry noise and prioritizes Temp-Space shredding.",
        "services": ["tor"],
        "env": {"ASTERIX_MODE": "stealth", "HISTFILE": "/dev/null"},
    },
    "lowram": {
        "label": "1GB Eco Box",
        "accent": "#06B6D4",
        "desc": "Engages ZRAM compression + strict MemBox runtime limits.",
        "services": [],
        "env": {"ASTERIX_MODE": "lowram", "ASTERIX_MEMBOX_MAX_MB": "256"},
    },
    "recovery": {
        "label": "Recovery & Heal",
        "accent": "#F59E0B",
        "desc": "Self-healing diagnostics for PRoot, locks, DNS, and manifests.",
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


def _find_native_bin(name: str) -> str:
    ext = ".exe" if sys.platform == "win32" else ""
    cand = REPO_ROOT / "bin" / f"{name}{ext}"
    if cand.is_file():
        return str(cand)
    rel = REPO_ROOT / "core-utils-rust" / "target" / "release" / f"{name}{ext}"
    if rel.is_file():
        return str(rel)
    found = shutil.which(name)
    return found or ""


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

    ram_tier = "STANDARD"
    if 0 < mem_total_mb <= 1536:
        ram_tier = "1GB-ECO"
    elif 0 < mem_total_mb <= 3584:
        ram_tier = "3GB-LOW"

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
        "ram_tier": ram_tier,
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
            "ram_mesh": _check_tcp_port(9450),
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


def run_glass_command(raw_cmd: str) -> str:
    """Executes safe built-in ASTERIX commands for the interactive GlassTerm."""
    parts = raw_cmd.strip().split()
    if not parts:
        return ""
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if cmd == "help":
        return (
            "ASTERIX GlassTerm Commands:\n"
            "  status          Show live CPU/RAM/ROM/Services telemetry\n"
            "  membox [tune]   Inspect or plan 1GB-3GB ZRAM + runtime isolation\n"
            "  membox bench    Benchmark live runtime memory page compression\n"
            "  game            Run 120Hz fixed-timestep 3D physics solver\n"
            "  game ray        Run multi-threaded Phong CPU raytracer\n"
            "  mode <name>     Switch Mission Mode (standard/recon/dev/stealth/lowram/recovery)\n"
            "  sandbox [shred] Create or zero-fill shred ephemeral Temp-Space\n"
            "  probe [ip]      Quick TCP port probe on target\n"
            "  doctor          Run Debian Rootless health diagnostics\n"
            "  verify          Run SHA-256 supply-chain manifest check\n"
            "  clear           Clear GlassTerm screen"
        )
    if cmd == "status":
        return json.dumps(collect_telemetry(), indent=2)
    if cmd == "membox":
        mb_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
        if not mb_script.exists():
            return "[!] scripts-hub/ax-membox.py not found."
        sub = arg if arg in ("tune", "bench", "status") else "status"
        res = subprocess.run([sys.executable, str(mb_script), sub], capture_output=True, text=True, timeout=15)
        return res.stdout.strip() or res.stderr.strip()
    if cmd == "game":
        gbin = _find_native_bin("asterix-game-engine")
        if not gbin:
            return "[!] asterix-game-engine binary not built. Run cargo build --release."
        sub_args = ["raytrace", "240", "135"] if arg == "ray" else ["physics", "300", "90"]
        res = subprocess.run([gbin] + sub_args, capture_output=True, text=True, timeout=20)
        return res.stdout.strip() or res.stderr.strip()
    if cmd == "mode":
        if not arg:
            return f"Active Mode: {get_active_mode()} | Available: {', '.join(MISSION_MODES.keys())}"
        return json.dumps(set_active_mode(arg), indent=2)
    if cmd == "sandbox":
        if arg == "shred":
            return json.dumps(shred_temp_sandboxes(), indent=2)
        return json.dumps(create_temp_sandbox(arg or "glassterm"), indent=2)
    if cmd == "probe":
        return json.dumps(run_quick_action("probe_ports", arg or "127.0.0.1"), indent=2)
    if cmd == "doctor":
        return json.dumps(run_quick_action("debian_doctor", ""), indent=2)
    if cmd == "verify":
        r = run_quick_action("release_verify", "")
        return r.get("output", json.dumps(r, indent=2))
    return f"Unknown GlassTerm command: '{cmd}'. Type 'help' to list supported commands."


def run_quick_action(action: str, arg: str = "") -> Dict[str, Any]:
    if action == "set_mode":
        return set_active_mode(arg)
    if action == "sandbox_create":
        return create_temp_sandbox(arg or "mission")
    if action == "sandbox_shred":
        return shred_temp_sandboxes()
    if action == "glass_cmd":
        return {"ok": True, "output": run_glass_command(arg)}
    if action == "membox_tune":
        mb_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
        if mb_script.exists():
            prof = arg if arg in ("auto", "1gb", "2gb", "3gb", "standard") else "auto"
            res = subprocess.run([sys.executable, str(mb_script), "tune", "--profile", prof], capture_output=True, text=True, timeout=15)
            return {"ok": True, "output": res.stdout.strip()}
        return {"ok": False, "error": "ax-membox.py not found"}
    if action == "membox_bench":
        mb_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
        if mb_script.exists():
            res = subprocess.run([sys.executable, str(mb_script), "bench", "--size-mb", "8"], capture_output=True, text=True, timeout=15)
            return {"ok": True, "output": res.stdout.strip()}
        return {"ok": False, "error": "ax-membox.py not found"}
    if action == "game_physics":
        gbin = _find_native_bin("asterix-game-engine")
        if gbin:
            res = subprocess.run([gbin, "physics", "400", "120"], capture_output=True, text=True, timeout=20)
            return {"ok": True, "output": res.stdout.strip()}
        return {"ok": False, "error": "asterix-game-engine binary not found"}
    if action == "game_raytrace":
        gbin = _find_native_bin("asterix-game-engine")
        if gbin:
            res = subprocess.run([gbin, "raytrace", "240", "135"], capture_output=True, text=True, timeout=20)
            return {"ok": True, "output": res.stdout.strip()}
        return {"ok": False, "error": "asterix-game-engine binary not found"}
    if action == "probe_ports":
        target = arg.strip() or "127.0.0.1"
        open_ports = []
        for p in [22, 80, 443, 445, 5901, 7777, 8022, 8080, 9050, 9450]:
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
<title>ASTERIX One UI 10.5 x Liquid Glass 26</title>
<style>
  :root {
    --bg: #03060d;
    --glass: rgba(18, 25, 42, 0.56);
    --glass-strong: rgba(20, 29, 49, 0.72);
    --glass-inner: rgba(255, 255, 255, 0.05);
    --specular: rgba(255, 255, 255, 0.24);
    --border: rgba(255, 255, 255, 0.12);
    --text: #f5f8ff;
    --muted: #93a3c7;
    --accent: #3b82f6;
    --cyan: #00e5ff;
    --violet: #a855f7;
    --green: #10b981;
    --radius: 28px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, Inter, sans-serif;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    overflow-x: hidden;
    position: relative;
  }
  /* Liquid Glass 26 Ambient Mesh Orbs */
  .aura {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background:
      radial-gradient(620px circle at 12% 10%, rgba(0, 229, 255, 0.18), transparent 60%),
      radial-gradient(580px circle at 88% 18%, rgba(168, 85, 247, 0.18), transparent 60%),
      radial-gradient(650px circle at 50% 92%, rgba(59, 130, 246, 0.16), transparent 65%);
  }

  /* ONE UI 10.5 VIEWING AREA (TOP ~28%) */
  .viewing-area {
    position: relative;
    z-index: 1;
    padding: 34px 24px 18px;
    max-width: 1180px;
    width: 100%;
    margin: 0 auto;
    min-height: 26vh;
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
  .glass-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 15px;
    border-radius: 999px;
    background: rgba(255,255,255,0.07);
    backdrop-filter: blur(22px) saturate(180%);
    -webkit-backdrop-filter: blur(22px) saturate(180%);
    border: 1px solid rgba(255,255,255,0.16);
    border-top-color: var(--specular);
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--cyan);
    box-shadow: 0 8px 24px rgba(0,0,0,0.3);
  }
  .hero-title {
    font-size: clamp(2.1rem, 5vw, 3.3rem);
    font-weight: 700;
    letter-spacing: -0.025em;
    line-height: 1.04;
    background: linear-gradient(120deg, #ffffff 30%, #7dd3fc 85%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .hero-sub {
    color: var(--muted);
    font-size: 0.95rem;
  }
  .kpi-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px;
    margin-top: 4px;
  }
  .kpi {
    background: var(--glass);
    backdrop-filter: blur(24px) saturate(180%);
    -webkit-backdrop-filter: blur(24px) saturate(180%);
    border: 1px solid var(--border);
    border-top-color: var(--specular);
    border-radius: 20px;
    padding: 12px 15px;
  }
  .kpi-label { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.09em; color: var(--muted); }
  .kpi-val { font-size: 1.12rem; font-weight: 700; margin-top: 4px; }

  /* ONE UI INTERACTION ZONE (BOTTOM ~72%) */
  .interaction-area {
    position: relative;
    z-index: 1;
    flex: 1;
    max-width: 1180px;
    width: 100%;
    margin: 0 auto;
    padding: 10px 20px 96px;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(330px, 1fr));
    gap: 16px;
    align-content: start;
  }
  .card {
    background: var(--glass);
    backdrop-filter: blur(28px) saturate(190%);
    -webkit-backdrop-filter: blur(28px) saturate(190%);
    border: 1px solid var(--border);
    border-top-color: var(--specular);
    border-radius: var(--radius);
    padding: 20px;
    box-shadow: 0 22px 48px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255,255,255,0.12);
  }
  .card.wide { grid-column: 1 / -1; }
  .card h2 {
    font-size: 0.84rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--muted);
    margin-bottom: 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  /* LIQUID GLASS FUTURISTIC TERMINAL */
  .glass-term {
    background: linear-gradient(160deg, rgba(8, 14, 28, 0.78), rgba(14, 22, 42, 0.66));
    backdrop-filter: blur(32px) saturate(200%);
    -webkit-backdrop-filter: blur(32px) saturate(200%);
    border: 1px solid rgba(0, 229, 255, 0.25);
    border-top-color: rgba(255, 255, 255, 0.34);
    border-radius: 24px;
    overflow: hidden;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55), 0 0 28px rgba(0, 229, 255, 0.08);
  }
  .term-chrome {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 16px;
    background: rgba(255, 255, 255, 0.04);
    border-bottom: 1px solid rgba(255, 255, 255, 0.09);
  }
  .term-dots { display: flex; gap: 7px; }
  .dot { width: 11px; height: 11px; border-radius: 50%; }
  .dot.r { background: #ff5f57; }
  .dot.y { background: #febc2e; }
  .dot.g { background: #28c840; }
  .term-title { font-size: 12px; font-weight: 600; color: var(--cyan); letter-spacing: 0.06em; }
  .term-body {
    padding: 14px 16px;
    font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
    font-size: 12.5px;
    line-height: 1.5;
    color: #d8f6ff;
    height: 220px;
    overflow-y: auto;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .term-prompt-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    background: rgba(0, 0, 0, 0.28);
    border-top: 1px solid rgba(255, 255, 255, 0.08);
  }
  .prompt-tag {
    color: var(--cyan);
    font-family: ui-monospace, Consolas, monospace;
    font-size: 12.5px;
    font-weight: 700;
  }
  .term-input {
    flex: 1;
    background: transparent;
    border: none;
    color: #ffffff;
    font-family: ui-monospace, Consolas, monospace;
    font-size: 13px;
    outline: none;
  }

  .tile-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
  }
  .tile {
    background: var(--glass-inner);
    border: 1px solid var(--border);
    border-top-color: rgba(255,255,255,0.16);
    border-radius: 20px;
    padding: 13px;
    color: var(--text);
    cursor: pointer;
    text-align: left;
    transition: transform 0.16s cubic-bezier(.2,.8,.2,1), border-color 0.16s ease, background 0.16s ease;
  }
  .tile:hover { transform: translateY(-2px); border-color: var(--cyan); background: rgba(255,255,255,0.09); }
  .tile.active {
    background: linear-gradient(135deg, rgba(59,130,246,0.34), rgba(0,229,255,0.16));
    border-color: var(--cyan);
  }
  .tile-title { font-weight: 700; font-size: 0.9rem; }
  .tile-sub { font-size: 0.74rem; color: var(--muted); margin-top: 4px; }

  .svc-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 9px 12px;
    border-radius: 16px;
    background: var(--glass-inner);
    border: 1px solid rgba(255,255,255,0.06);
    margin-bottom: 8px;
    font-size: 0.86rem;
  }
  .badge { padding: 3px 10px; border-radius: 999px; font-size: 10.5px; font-weight: 700; }
  .badge.on { background: rgba(16,185,129,0.2); color: var(--green); }
  .badge.off { background: rgba(147,163,199,0.14); color: var(--muted); }

  .btn-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
  .input-row { display: flex; gap: 8px; margin-bottom: 10px; }
  input[type=text] {
    flex: 1;
    background: rgba(255,255,255,0.06);
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 10px 14px;
    color: var(--text);
    outline: none;
  }
  button.btn {
    background: linear-gradient(135deg, rgba(59,130,246,0.9), rgba(0,180,255,0.85));
    color: white;
    border: 1px solid rgba(255,255,255,0.22);
    border-radius: 15px;
    padding: 9px 14px;
    font-weight: 600;
    font-size: 0.83rem;
    cursor: pointer;
    transition: transform 0.14s ease, filter 0.14s ease;
  }
  button.btn:hover { transform: translateY(-1px); filter: brightness(1.12); }
  button.btn.warn { background: linear-gradient(135deg, #ef4444, #b91c1c); }

  /* FLOATING LIQUID GLASS DOCK & EDGE ARSENAL HANDLE */
  .bottom-dock {
    position: fixed;
    bottom: 14px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(16, 23, 40, 0.72);
    backdrop-filter: blur(28px) saturate(200%);
    -webkit-backdrop-filter: blur(28px) saturate(200%);
    border: 1px solid rgba(255,255,255,0.18);
    border-top-color: var(--specular);
    border-radius: 999px;
    padding: 7px 12px;
    display: flex;
    gap: 6px;
    box-shadow: 0 16px 40px rgba(0,0,0,0.6);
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
    font-size: 0.82rem;
  }
  .dock-btn.active { background: rgba(59,130,246,0.92); color: #fff; }

  .edge-handle {
    position: fixed;
    right: 0;
    top: 40%;
    width: 14px;
    height: 92px;
    background: linear-gradient(180deg, var(--cyan), var(--violet));
    border-radius: 14px 0 0 14px;
    cursor: pointer;
    opacity: 0.85;
    z-index: 45;
  }
  .edge-drawer {
    position: fixed;
    right: -315px;
    top: 15%;
    width: 295px;
    background: rgba(14, 20, 36, 0.86);
    backdrop-filter: blur(30px) saturate(190%);
    -webkit-backdrop-filter: blur(30px) saturate(190%);
    border: 1px solid rgba(0,229,255,0.32);
    border-radius: 28px 0 0 28px;
    padding: 20px;
    transition: right 0.22s cubic-bezier(.2,.8,.2,1);
    z-index: 50;
  }
  .edge-drawer.open { right: 0; }
</style>
</head>
<body>
<div class="aura"></div>

<section class="viewing-area">
  <div class="top-pill-row">
    <span class="glass-pill">ASTERIX ONE UI 10.5 // LIQUID GLASS 26</span>
    <span class="glass-pill" id="modeBadge">MODE: STANDARD</span>
  </div>
  <h1 class="hero-title" id="heroClock">ASTERIX OS</h1>
  <div class="hero-sub" id="heroMeta">Initializing Live-Boot &amp; Host Telemetry...</div>
  <div class="kpi-strip">
    <div class="kpi"><div class="kpi-label">CPU / Load</div><div class="kpi-val" id="kpiCpu">--</div></div>
    <div class="kpi"><div class="kpi-label">RAM / MemBox</div><div class="kpi-val" id="kpiMem">--</div></div>
    <div class="kpi"><div class="kpi-label">Storage Free</div><div class="kpi-val" id="kpiDisk">--</div></div>
    <div class="kpi"><div class="kpi-label">Net / Power</div><div class="kpi-val" id="kpiNet">--</div></div>
  </div>
</section>

<main class="interaction-area">
  <div class="card wide" style="padding: 14px;">
    <div class="glass-term">
      <div class="term-chrome">
        <div class="term-dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></div>
        <span class="term-title">GLASS-TERM // FROSTED INTERACTIVE CONSOLE</span>
        <span style="font-size:11px;color:var(--muted);">Type 'help' or click quick tiles</span>
      </div>
      <div class="term-body" id="termBody">ASTERIX One UI 10.5 x Liquid Glass 26 Console Online.
Type 'help' for MemBox (1GB ZRAM), 3D Physics Game Engine, Probes, and Modes.</div>
      <div class="term-prompt-row">
        <span class="prompt-tag">asterix@glass:~$</span>
        <input class="term-input" id="termInput" placeholder="membox tune | game | game ray | mode lowram | status" onkeydown="if(event.key==='Enter') sendGlassCmd()" />
        <button class="btn" onclick="sendGlassCmd()">Run</button>
      </div>
    </div>
  </div>

  <div class="card">
    <h2>One UI Mission Modes (Routines)</h2>
    <div class="tile-grid" id="modeGrid"></div>
  </div>

  <div class="card">
    <h2>Low-RAM MemBox &amp; Physics Game Engine</h2>
    <div class="tile-grid">
      <button class="tile" onclick="runTermPreset('membox tune')">
        <div class="tile-title">1GB-3GB MemBox</div>
        <div class="tile-sub">ZRAM + Live-ROM tune plan</div>
      </button>
      <button class="tile" onclick="runTermPreset('membox bench')">
        <div class="tile-title">Compress Bench</div>
        <div class="tile-sub">Measure live RAM page ratio</div>
      </button>
      <button class="tile" onclick="runTermPreset('game')">
        <div class="tile-title">3D Physics Solver</div>
        <div class="tile-sub">120Hz rigid-body collision test</div>
      </button>
      <button class="tile" onclick="runTermPreset('game ray')">
        <div class="tile-title">Phong Raytracer</div>
        <div class="tile-sub">Multi-threaded CPU frame test</div>
      </button>
    </div>
  </div>

  <div class="card">
    <h2>Daemons &amp; Idle-RAM Mesh</h2>
    <div id="svcList"></div>
    <div class="btn-row">
      <button class="btn" onclick="runTermPreset('doctor')">Debian Doctor</button>
      <button class="btn" onclick="runTermPreset('verify')">Verify SHA-256</button>
    </div>
  </div>

  <div class="card">
    <h2>Ephemeral Temp-Space Sandbox</h2>
    <div class="input-row">
      <input type="text" id="sbLabel" placeholder="Sandbox label (e.g. payload-lab)" />
      <button class="btn" onclick="triggerAction('sandbox_create', document.getElementById('sbLabel').value)">Box It</button>
      <button class="btn warn" onclick="triggerAction('sandbox_shred','')">Shred All</button>
    </div>
    <div id="sbList" style="font-size:0.83rem;color:var(--muted);"></div>
  </div>
</main>

<div class="edge-handle" title="Edge Arsenal Drawer" onclick="toggleEdge()"></div>
<aside class="edge-drawer" id="edgeDrawer">
  <h3 style="margin-bottom:10px;color:var(--cyan);">Edge Arsenal</h3>
  <p style="font-size:0.8rem;color:var(--muted);margin-bottom:12px;">Live Boot, Glass Terminal &amp; CLI Shortcuts:</p>
  <div class="svc-row"><span>Apply Glass Theme</span><code>ax ui theme</code></div>
  <div class="svc-row"><span>1GB MemBox Box</span><code>ax membox tune</code></div>
  <div class="svc-row"><span>3D Game Engine</span><code>ax game bench</code></div>
  <div class="svc-row"><span>Cloud RAM Pool</span><code>ax cluster mesh-serve</code></div>
  <div class="svc-row"><span>Binary Hardening</span><code>ax inspect &lt;bin&gt;</code></div>
  <div class="svc-row"><span>Debian / KeX</span><code>nh | kex start</code></div>
  <button class="btn" style="width:100%;margin-top:8px;" onclick="toggleEdge()">Close</button>
</aside>

<nav class="bottom-dock">
  <button class="dock-btn active" onclick="refreshTelemetry()">Live HUD</button>
  <button class="dock-btn" onclick="runTermPreset('membox tune')">MemBox</button>
  <button class="dock-btn" onclick="runTermPreset('game')">Game Engine</button>
  <button class="dock-btn" onclick="toggleEdge()">Edge</button>
</nav>

<script>
function toggleEdge() {
  document.getElementById('edgeDrawer').classList.toggle('open');
}

function appendTerm(text) {
  const tb = document.getElementById('termBody');
  tb.textContent += '\n' + text;
  tb.scrollTop = tb.scrollHeight;
}

async function sendGlassCmd() {
  const inp = document.getElementById('termInput');
  const cmd = inp.value.trim();
  if (!cmd) return;
  inp.value = '';
  if (cmd.toLowerCase() === 'clear') {
    document.getElementById('termBody').textContent = 'GlassTerm cleared.';
    return;
  }
  appendTerm('asterix@glass:~$ ' + cmd);
  const res = await fetch('/api/action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'glass_cmd', arg: cmd })
  });
  const data = await res.json();
  if (data.output) appendTerm(data.output);
  await refreshTelemetry();
}

function runTermPreset(cmd) {
  document.getElementById('termInput').value = cmd;
  sendGlassCmd();
}

async function triggerAction(action, arg) {
  const res = await fetch('/api/action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, arg })
  });
  const data = await res.json();
  appendTerm(data.output || JSON.stringify(data, null, 2));
  await refreshTelemetry();
}

async function refreshTelemetry() {
  const res = await fetch('/api/telemetry');
  const d = await res.json();
  document.getElementById('heroClock').textContent = `${d.hostname} // ${d.timestamp}`;
  document.getElementById('heroMeta').textContent =
    `${d.os} (${d.arch}) | RAM Tier: ${d.ram_tier} | Termux: ${d.is_termux ? 'YES' : 'NO'} | Debian PRoot: ${d.debian_proot_ready ? 'READY' : 'HOST'}`;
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
    print(f"    Host: {c_bold}{t['hostname']}{c_reset} ({t['os']} / {t['arch']})   Tier: {t['ram_tier']}   Clock: {t['timestamp']}")
    print(f"    Mode: {c_green}{t['active_mode'].upper()}{c_reset}   CPU: {t['cpu_cores']} cores ({t['load_1m']})   IP: {t['local_ip']}")
    print(f"    RAM:  {t['mem_avail_mb']}/{t['mem_total_mb']} MB free   Disk: {t['disk_free_gb']}/{t['disk_total_gb']} GB free")
    print(f"\n{c_cyan}{c_bold}  +----------------------------------------------------------------------+")
    print(f"  |                  INTERACTION ZONE // QUICK TILES                     |")
    print(f"  +----------------------------------------------------------------------+{c_reset}")
    for key, info in t["modes"].items():
        mark = "[*]" if key == t["active_mode"] else "[ ]"
        print(f"    {mark} {key:<10} - {c_dim}{info['desc']}{c_reset}")
    print(f"\n    Services: sshd={'ON' if t['services']['sshd'] else 'OFF'} | kex={'ON' if t['services']['kex_vnc'] else 'OFF'} | tor={'ON' if t['services']['tor_socks'] else 'OFF'} | ram_mesh={'ON' if t['services']['ram_mesh'] else 'OFF'}")
    print(f"    Launch Glass Web UI: {c_yellow}ax ui start --port 7777{c_reset}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="ASTERIX One UI 10.5 x Liquid Glass 26 Shell")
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
    print(f"[OK] ASTERIX One UI 10.5 x Liquid Glass 26 active at {url} (Ctrl+C to stop)")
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
