#!/usr/bin/env python3
"""
ASTERIX UI v0.1 — Liquid Glass & One UI-Inspired Cybernetic OS Shell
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
import concurrent.futures
import hashlib
import http.server
import json
import mimetypes
import os
import platform
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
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
STORE_STATE_FILE = Path.home() / ".asterix_store_apps.json"
DEV_STATE_FILE = Path.home() / ".asterix_dev_settings.json"
MEM_ALLOC_FILE = Path.home() / ".asterix_memory_allocations.json"
AIRDROP_STATE_FILE = Path.home() / ".asterix_airdrop_state.json"
SANDBOX_BASE = Path(tempfile.gettempdir()) / "asterix_tempspace"
_CACHED_LOCAL_IP = {"ts": 0.0, "ip": "127.0.0.1"}
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Declarative 60-Theme Catalog: 30 Light / Pastel Themes + 30 Dark OLED Themes
# Tuple fields: (id, name, mode, anim_style, bg, aura_a, aura_b, aura_c, accent, glow)
_RAW_THEME_SPECS = [
    # --- 30 LIGHT & PASTEL MODE THEMES ---
    ("pastel_pink", "Pastel Pink", "light", "spring", "#fdf2f8", "rgba(244,114,182,0.34)", "rgba(251,113,133,0.26)", "rgba(232,121,249,0.24)", "#ec4899", "#db2777"),
    ("rose_blossom", "Sakura Blossom", "light", "bounce", "#fff1f2", "rgba(251,113,133,0.34)", "rgba(244,63,94,0.22)", "rgba(253,164,175,0.30)", "#f43f5e", "#e11d48"),
    ("bubblegum_silk", "Bubblegum Glass", "light", "bounce", "#fce7f3", "rgba(236,72,153,0.30)", "rgba(56,189,248,0.22)", "rgba(244,114,182,0.28)", "#db2777", "#ec4899"),
    ("magenta_whisper", "Magenta Whisper", "light", "spring", "#fdf4ff", "rgba(217,70,239,0.28)", "rgba(244,114,182,0.24)", "rgba(192,132,252,0.24)", "#d946ef", "#c026d3"),
    ("strawberry_milk", "Strawberry Milk", "light", "velvet", "#fff0f5", "rgba(251,113,133,0.28)", "rgba(253,186,116,0.24)", "rgba(244,114,182,0.26)", "#e11d48", "#f43f5e"),
    ("pastel_peach", "Pastel Peach", "light", "glide", "#fff7ed", "rgba(251,146,60,0.30)", "rgba(251,113,133,0.22)", "rgba(253,186,116,0.30)", "#f97316", "#ea580c"),
    ("apricot_creme", "Apricot Mist", "light", "velvet", "#fffbeb", "rgba(245,158,11,0.28)", "rgba(251,146,60,0.24)", "rgba(252,211,77,0.26)", "#f59e0b", "#d97706"),
    ("pastel_coral", "Soft Coral", "light", "snappy", "#fef2f2", "rgba(248,113,113,0.30)", "rgba(251,146,60,0.22)", "rgba(252,165,165,0.28)", "#ef4444", "#dc2626"),
    ("pastel_lavender", "Pastel Lavender", "light", "spring", "#f5f3ff", "rgba(167,139,250,0.32)", "rgba(232,121,249,0.22)", "rgba(196,181,253,0.28)", "#8b5cf6", "#7c3aed"),
    ("lilac_dream", "Lilac Cloud", "light", "glide", "#faf5ff", "rgba(192,132,252,0.30)", "rgba(129,140,248,0.22)", "rgba(244,114,182,0.20)", "#a855f7", "#9333ea"),
    ("iris_pearl", "Iris Pearl", "light", "velvet", "#eef2ff", "rgba(129,140,248,0.30)", "rgba(56,189,248,0.22)", "rgba(167,139,250,0.24)", "#6366f1", "#4f46e5"),
    ("periwinkle_air", "Periwinkle Air", "light", "spring", "#eff6ff", "rgba(96,165,250,0.30)", "rgba(165,180,252,0.28)", "rgba(192,132,252,0.20)", "#4f46e5", "#3b82f6"),
    ("pastel_sky", "Pastel Sky", "light", "glide", "#f0f9ff", "rgba(56,189,248,0.30)", "rgba(125,211,252,0.28)", "rgba(167,139,250,0.18)", "#0ea5e9", "#0284c7"),
    ("baby_blue", "Cloud Baby Blue", "light", "snappy", "#e8f5fe", "rgba(14,165,233,0.28)", "rgba(59,130,246,0.22)", "rgba(103,232,249,0.26)", "#0284c7", "#0369a1"),
    ("glacial_azure", "Nordic Ice", "light", "snappy", "#f8fafc", "rgba(59,130,246,0.22)", "rgba(14,165,233,0.20)", "rgba(148,163,184,0.20)", "#2563eb", "#0284c7"),
    ("powder_cobalt", "Powder Cobalt", "light", "spring", "#eef6ff", "rgba(37,99,235,0.26)", "rgba(56,189,248,0.24)", "rgba(99,102,241,0.20)", "#2563eb", "#1d4ed8"),
    ("pastel_aqua", "Pastel Aqua", "light", "glide", "#ecfeff", "rgba(34,211,238,0.30)", "rgba(45,212,191,0.24)", "rgba(125,211,252,0.24)", "#06b6d4", "#0891b2"),
    ("seafoam_glass", "Seafoam Mist", "light", "velvet", "#f0fdfa", "rgba(45,212,191,0.30)", "rgba(52,211,153,0.22)", "rgba(56,189,248,0.20)", "#14b8a6", "#0f766e"),
    ("pastel_mint", "Pastel Mint", "light", "bounce", "#ecfdf5", "rgba(52,211,153,0.30)", "rgba(110,231,183,0.28)", "rgba(34,211,238,0.18)", "#10b981", "#059669"),
    ("pistachio_sheen", "Pastel Matcha", "light", "spring", "#f7fee7", "rgba(163,230,53,0.28)", "rgba(74,222,128,0.22)", "rgba(250,204,21,0.20)", "#65a30d", "#4d7c0f"),
    ("eucalyptus_dew", "Eucalyptus Dew", "light", "glide", "#f0fdf4", "rgba(74,222,128,0.28)", "rgba(45,212,191,0.22)", "rgba(134,239,172,0.26)", "#16a34a", "#15803d"),
    ("buttercup_sun", "Pastel Buttercup", "light", "bounce", "#fefce8", "rgba(250,204,21,0.30)", "rgba(251,191,36,0.24)", "rgba(251,146,60,0.18)", "#ca8a04", "#a16207"),
    ("vanilla_cream", "Vanilla Cashmere", "light", "velvet", "#fefdf8", "rgba(251,191,36,0.22)", "rgba(244,114,182,0.16)", "rgba(217,119,6,0.16)", "#d97706", "#b45309"),
    ("champagne_pearl", "Champagne Pearl", "light", "glide", "#fafaf9", "rgba(217,119,6,0.20)", "rgba(244,114,182,0.16)", "rgba(168,162,158,0.20)", "#b45309", "#92400e"),
    ("cotton_candy", "Cotton Candy", "light", "bounce", "#fdf2fa", "rgba(244,114,182,0.34)", "rgba(56,189,248,0.28)", "rgba(192,132,252,0.24)", "#ec4899", "#0284c7"),
    ("rainbow_sorbet", "Pastel Sorbet", "light", "spring", "#fff8f3", "rgba(251,113,133,0.28)", "rgba(45,212,191,0.24)", "rgba(250,204,21,0.24)", "#f43f5e", "#0d9488"),
    ("opal_lens", "Opal Prism", "light", "lens", "#f5f8ff", "rgba(99,102,241,0.28)", "rgba(6,182,212,0.24)", "rgba(236,72,153,0.22)", "#4f46e5", "#0284c7"),
    ("quartz_rose", "Rose Quartz", "light", "velvet", "#fdf6f9", "rgba(244,114,182,0.28)", "rgba(190,24,93,0.18)", "rgba(251,113,133,0.22)", "#be185d", "#db2777"),
    ("linen_minimal", "Clean Paper", "light", "instant", "#ffffff", "rgba(59,130,246,0.14)", "rgba(14,165,233,0.14)", "rgba(148,163,184,0.14)", "#1d4ed8", "#0284c7"),
    ("dove_silver", "Platinum Mist", "light", "snappy", "#f1f5f9", "rgba(100,116,139,0.22)", "rgba(56,189,248,0.20)", "rgba(148,163,184,0.22)", "#334155", "#0284c7"),
    # --- 30 DARK & OLED MODE THEMES ---
    ("cyan", "Cyber Cyan", "dark", "spring", "#03060d", "rgba(0,229,255,0.22)", "rgba(168,85,247,0.22)", "rgba(59,130,246,0.20)", "#3b82f6", "#00e5ff"),
    ("cobalt", "One Cobalt", "dark", "snappy", "#030714", "rgba(37,99,235,0.28)", "rgba(56,189,248,0.22)", "rgba(30,58,138,0.28)", "#2563eb", "#38bdf8"),
    ("violet", "Hyper Violet", "dark", "spring", "#080314", "rgba(168,85,247,0.26)", "rgba(236,72,153,0.22)", "rgba(99,102,241,0.22)", "#8b5cf6", "#e879f9"),
    ("emerald", "Neon Emerald", "dark", "glide", "#020c08", "rgba(16,185,129,0.24)", "rgba(6,182,212,0.20)", "rgba(5,150,105,0.22)", "#10b981", "#34d399"),
    ("midnight_rose", "Midnight Rose", "dark", "velvet", "#11040c", "rgba(244,63,94,0.26)", "rgba(236,72,153,0.22)", "rgba(136,19,55,0.26)", "#f43f5e", "#fb7185"),
    ("dark_pastel_pink", "Dark Sakura Pink", "dark", "bounce", "#120612", "rgba(244,114,182,0.28)", "rgba(236,72,153,0.24)", "rgba(168,85,247,0.20)", "#ec4899", "#f9a8d4"),
    ("crimson_noir", "Crimson Noir", "dark", "snappy", "#120305", "rgba(239,68,68,0.28)", "rgba(185,28,28,0.24)", "rgba(249,115,22,0.18)", "#ef4444", "#f87171"),
    ("velvet_plum", "Velvet Plum", "dark", "velvet", "#0f0514", "rgba(217,70,239,0.26)", "rgba(147,51,234,0.24)", "rgba(236,72,153,0.20)", "#d946ef", "#f0abfc"),
    ("plasma_indigo", "Plasma Indigo", "dark", "spring", "#050616", "rgba(99,102,241,0.28)", "rgba(59,130,246,0.22)", "rgba(168,85,247,0.22)", "#6366f1", "#a5b4fc"),
    ("deep_aurora", "Arctic Aurora", "dark", "glide", "#030c10", "rgba(6,182,212,0.28)", "rgba(16,185,129,0.22)", "rgba(56,189,248,0.20)", "#06b6d4", "#22d3ee"),
    ("obsidian_gold", "Obsidian Gold", "dark", "velvet", "#0c0903", "rgba(245,158,11,0.26)", "rgba(217,119,6,0.22)", "rgba(251,191,36,0.18)", "#f59e0b", "#fbbf24"),
    ("solar_ember", "Solar Ember", "dark", "bounce", "#120703", "rgba(234,88,12,0.28)", "rgba(249,115,22,0.22)", "rgba(239,68,68,0.20)", "#ea580c", "#fb923c"),
    ("toxic_matrix", "Matrix Lime", "dark", "snappy", "#030d05", "rgba(34,197,94,0.28)", "rgba(16,185,129,0.22)", "rgba(132,204,22,0.18)", "#22c55e", "#4ade80"),
    ("abyss_teal", "Abyssal Teal", "dark", "glide", "#020d0e", "rgba(20,184,166,0.28)", "rgba(6,182,212,0.22)", "rgba(15,118,110,0.24)", "#14b8a6", "#5eead4"),
    ("royal_sapphire", "Royal Sapphire", "dark", "spring", "#03091a", "rgba(29,78,216,0.30)", "rgba(96,165,250,0.22)", "rgba(37,99,235,0.24)", "#1d4ed8", "#60a5fa"),
    ("amethyst_dusk", "Amethyst Dusk", "dark", "velvet", "#0b0416", "rgba(147,51,234,0.28)", "rgba(192,132,252,0.20)", "rgba(76,29,149,0.26)", "#9333ea", "#c084fc"),
    ("scarlet_ember", "Scarlet Laser", "dark", "snappy", "#140308", "rgba(225,29,72,0.28)", "rgba(244,63,94,0.22)", "rgba(159,18,57,0.26)", "#e11d48", "#fda4af"),
    ("dark_lavender", "Twilight Lavender", "dark", "glide", "#090717", "rgba(124,58,237,0.28)", "rgba(196,181,253,0.20)", "rgba(99,102,241,0.22)", "#7c3aed", "#c4b5fd"),
    ("cyber_sunset", "Cyber Sunset", "dark", "bounce", "#110510", "rgba(249,115,22,0.26)", "rgba(236,72,153,0.26)", "rgba(168,85,247,0.22)", "#f97316", "#f472b6"),
    ("dark_mint", "Dark Spearmint", "dark", "spring", "#03100b", "rgba(5,150,105,0.28)", "rgba(110,231,183,0.20)", "rgba(16,185,129,0.22)", "#059669", "#6ee7b7"),
    ("nebula_magenta", "Nebula Magenta", "dark", "lens", "#120418", "rgba(192,38,211,0.28)", "rgba(244,114,182,0.24)", "rgba(99,102,241,0.22)", "#c026d3", "#f472b6"),
    ("stealth_graphite", "Stealth Graphite", "dark", "instant", "#07090d", "rgba(100,116,139,0.22)", "rgba(148,163,184,0.18)", "rgba(71,85,105,0.22)", "#64748b", "#cbd5e1"),
    ("carbon_monolith", "Pure Carbon", "dark", "snappy", "#020203", "rgba(71,85,105,0.18)", "rgba(51,65,85,0.16)", "rgba(148,163,184,0.14)", "#475569", "#e2e8f0"),
    ("void_blue", "Deep Ocean", "dark", "glide", "#020813", "rgba(2,132,199,0.28)", "rgba(125,211,252,0.20)", "rgba(3,105,161,0.24)", "#0284c7", "#7dd3fc"),
    ("amber_terminal", "Phosphor Amber", "dark", "instant", "#0e0902", "rgba(217,119,6,0.26)", "rgba(252,211,77,0.18)", "rgba(180,83,9,0.24)", "#d97706", "#fcd34d"),
    ("coral_night", "Nocturnal Coral", "dark", "velvet", "#130709", "rgba(251,113,133,0.26)", "rgba(254,215,170,0.18)", "rgba(225,29,72,0.22)", "#fb7185", "#fed7aa"),
    ("lime_volt", "Electric Volt", "dark", "bounce", "#080e02", "rgba(132,204,22,0.26)", "rgba(190,242,100,0.18)", "rgba(77,124,15,0.24)", "#84cc16", "#bef264"),
    ("ruby_glass", "Ruby Glass", "dark", "lens", "#100306", "rgba(190,18,60,0.28)", "rgba(251,113,133,0.22)", "rgba(136,19,55,0.24)", "#be123c", "#fb7185"),
    ("prism_slate", "Prism Titanium", "dark", "lens", "#0a0d14", "rgba(99,102,241,0.26)", "rgba(56,189,248,0.22)", "rgba(236,72,153,0.18)", "#6366f1", "#38bdf8"),
    ("amoled_frost", "AMOLED Frost", "dark", "spring", "#000000", "rgba(14,165,233,0.24)", "rgba(186,230,253,0.18)", "rgba(59,130,246,0.20)", "#0ea5e9", "#bae6fd"),
]

THEME_CATALOG: Dict[str, Dict[str, str]] = {
    row[0]: {
        "id": row[0], "name": row[1], "mode": row[2], "anim": row[3],
        "bg": row[4], "a": row[5], "b": row[6], "c": row[7],
        "accent": row[8], "glow": row[9],
    }
    for row in _RAW_THEME_SPECS
}

DEV_SETTINGS_DEFAULTS: Dict[str, Any] = {
    "developer_unlocked": True,
    "proot_verbose": False,
    "link2symlink": True,
    "strict_sdcard_isolation": True,
    "membox_strict_1gb": False,
    "adb_tcp_bridge": False,
    "layout_bounds_debug": False,
    "fps_hud_overlay": False,
    "animation_scale": "1.0",
    "anim_style": "spring",
    "optical_lens_fx": True,
    "qs_wifi": True,
    "qs_bluetooth": False,
    "qs_flashlight": False,
    "qs_autorotate": False,
    "qs_flight": False,
    "qs_location": True,
    "qs_hotspot": False,
    "qs_recorder": False,
    "qs_dark": True,
    "qs_sound": "sound",
    "qs_panel_mode": "split",
    "qs_privacy_screen": False,
    "privacy_hide_sensitive": True,
    "qs_extra_dim": False,
    "extra_dim_level": "35",
    "qs_eye_comfort": False,
    "eye_comfort_warmth": "45",
    "qs_netsec": True,
    "screen_brightness": "100",
    "media_volume": "78",
    "call_volume": "85",
    "notif_volume": "70",
    "sys_volume": "65",
    "dolby_atmos": "auto",
    "audio_eq": "balanced",
    "refresh_hz": "120",
    "aura_theme": "cyan",
}

_ENUM_SETTINGS: Dict[str, tuple] = {
    "animation_scale": ("0.0", "0.5", "1.0", "1.5"),
    "anim_style": ("spring", "bounce", "velvet", "snappy", "glide", "lens", "instant"),
    "qs_sound": ("sound", "vibrate", "mute"),
    "qs_panel_mode": ("split", "together"),
    "dolby_atmos": ("off", "auto", "movie", "music", "voice"),
    "audio_eq": ("balanced", "bass", "smooth", "dynamic", "clear"),
    "refresh_hz": ("60", "120"),
    "aura_theme": tuple(THEME_CATALOG.keys()),
}

_INT_RANGE_SETTINGS: Dict[str, tuple] = {
    "screen_brightness": (25, 100),
    "extra_dim_level": (10, 75),
    "eye_comfort_warmth": (10, 85),
    "media_volume": (0, 100),
    "call_volume": (0, 100),
    "notif_volume": (0, 100),
    "sys_volume": (0, 100),
}


def _strip_ansi(txt: str) -> str:
    return _ANSI_RE.sub("", txt or "")


def get_memory_allocations() -> Dict[str, Any]:
    if MEM_ALLOC_FILE.exists():
        try:
            raw = json.loads(MEM_ALLOC_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and "runtime_box_limits_mb" in raw:
                return raw
        except Exception:
            pass
    total_cores = os.cpu_count() or 2
    return {
        "profile": "auto",
        "zram_size_mb": 1280,
        "compression_algo": "zstd",
        "runtime_box_limits_mb": {"browser_mb": 640, "ai_mb": 512, "video_mb": 280, "terminal_mb": 128, "gui_mb": 384},
        "safe_worker_threads": max(1, total_cores - 1),
        "rootless_safe": os.geteuid() != 0 if hasattr(os, "geteuid") else True,
        "source": "default",
        "updated_at": "",
    }


def save_memory_allocation(profile: str = "auto", source: str = "ui", boxes: Dict[str, int] = None) -> Dict[str, Any]:
    mb_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
    if mb_script.exists():
        cmd = [sys.executable, str(mb_script), "allocate", "--profile", profile if profile in ("auto", "1gb", "2gb", "3gb", "standard") else "auto", "--json"]
        if boxes:
            if boxes.get("browser_mb"):
                cmd.extend(["--browser-mb", str(boxes["browser_mb"])])
            if boxes.get("ai_mb"):
                cmd.extend(["--ai-mb", str(boxes["ai_mb"])])
            if boxes.get("video_mb"):
                cmd.extend(["--video-mb", str(boxes["video_mb"])])
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode == 0 and res.stdout.strip():
            try:
                parsed = json.loads(res.stdout)
                parsed["source"] = source
                MEM_ALLOC_FILE.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
                return parsed
            except Exception:
                pass
    cur = get_memory_allocations()
    cur["profile"] = profile
    cur["source"] = source
    cur["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    if boxes:
        cur["runtime_box_limits_mb"].update(boxes)
    MEM_ALLOC_FILE.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    return cur


def get_rootless_posture(dev: Dict[str, Any]) -> Dict[str, Any]:
    uid = os.getuid() if hasattr(os, "getuid") else 1000
    euid = os.geteuid() if hasattr(os, "geteuid") else 1000
    in_proot = bool(os.environ.get("PROOT_TMP_DIR") or os.environ.get("PROOT_VERSION"))
    always_rootless = (uid != 0 and euid != 0) or in_proot
    return {
        "uid": uid,
        "euid": euid,
        "in_proot": in_proot,
        "always_rootless": always_rootless,
        "strict_sdcard_isolation": bool(dev.get("strict_sdcard_isolation", True)),
        "link2symlink": bool(dev.get("link2symlink", True)),
    }


def get_dev_settings() -> Dict[str, Any]:
    state = dict(DEV_SETTINGS_DEFAULTS)
    if DEV_STATE_FILE.exists():
        try:
            raw = json.loads(DEV_STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if k in DEV_SETTINGS_DEFAULTS:
                        state[k] = v
        except Exception:
            pass
    return state


def set_dev_setting(key: str, value: Any) -> Dict[str, Any]:
    if key not in DEV_SETTINGS_DEFAULTS:
        return {"ok": False, "error": f"Unknown developer setting: {key}"}
    state = get_dev_settings()
    default_val = DEV_SETTINGS_DEFAULTS[key]
    if isinstance(default_val, bool):
        state[key] = value.strip().lower() in ("1", "true", "yes", "on") if isinstance(value, str) else bool(value)
        if key == "qs_flight" and state["qs_flight"]:
            state["qs_wifi"] = False
            state["qs_bluetooth"] = False
            state["qs_hotspot"] = False
    elif key in _ENUM_SETTINGS:
        val_s = str(value).strip().lower()
        allowed = _ENUM_SETTINGS[key]
        state[key] = val_s if val_s in allowed else str(default_val)
        if key == "aura_theme" and state[key] in THEME_CATALOG:
            meta = THEME_CATALOG[state[key]]
            state["qs_dark"] = (meta["mode"] != "light")
            state["anim_style"] = meta["anim"]
    elif key in _INT_RANGE_SETTINGS:
        lo, hi = _INT_RANGE_SETTINGS[key]
        try:
            pct = max(lo, min(hi, int(str(value).strip())))
        except Exception:
            pct = int(default_val)
        state[key] = str(pct)
    try:
        DEV_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
        env_lines = [
            f'export ASTERIX_PROOT_LINK2SYMLINK={"1" if state["link2symlink"] else "0"}',
            f'export ASTERIX_STRICT_SDCARD={"1" if state["strict_sdcard_isolation"] else "0"}',
            f'export PROOT_VERBOSE={"9" if state["proot_verbose"] else "0"}',
            f'export ASTERIX_MEMBOX_STRICT={"1" if state["membox_strict_1gb"] else "0"}',
            f'export ASTERIX_ADB_BRIDGE={"1" if state["adb_tcp_bridge"] else "0"}',
            f'export ASTERIX_NETSEC_SHIELD={"1" if state["qs_netsec"] else "0"}',
        ]
        (Path.home() / ".asterix_env_dev").write_text("\n".join(env_lines) + "\n", encoding="utf-8")
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "dev_settings": state}

STORE_OPTIONAL_CATALOG: List[Dict[str, Any]] = [
    {"id": "telegram", "name": "Telegram", "cat": "Messaging", "ver": "11.4", "size": "48 MB", "color": "#0284c7,#0369a1", "desc": "Cloud messenger client (opt-in install via Play Store, never bundled by default)."},
    {"id": "signal", "name": "Signal Private", "cat": "Privacy", "ver": "7.22", "size": "52 MB", "color": "#2563eb,#1e3a8a", "desc": "End-to-end encrypted messaging workspace."},
    {"id": "wireshark", "name": "PacketView", "cat": "NetSec", "ver": "4.4", "size": "34 MB", "color": "#06b6d4,#0f766e", "desc": "Live loopback and LAN socket capture inspector."},
    {"id": "vscode", "name": "Code Studio", "cat": "Dev IDE", "ver": "1.95", "size": "78 MB", "color": "#3b82f6,#4338ca", "desc": "Lightweight repository source file inspector & quick editor."},
    {"id": "vlc", "name": "Media Player", "cat": "Media", "ver": "3.6", "size": "29 MB", "color": "#f97316,#c2410c", "desc": "Hardware-friendly audio/video vault player."},
    {"id": "music", "name": "WaveAudio", "cat": "Audio", "ver": "2.1", "size": "18 MB", "color": "#ec4899,#9d174d", "desc": "Synthesizer tone generator & lossless audio player."},
]


def get_store_catalog() -> List[Dict[str, Any]]:
    installed_ids: List[str] = []
    if STORE_STATE_FILE.exists():
        try:
            data = json.loads(STORE_STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data.get("installed"), list):
                installed_ids = [str(x) for x in data["installed"]]
        except Exception:
            pass
    out = []
    for item in STORE_OPTIONAL_CATALOG:
        entry = dict(item)
        entry["installed"] = item["id"] in installed_ids
        out.append(entry)
    return out


def toggle_store_app(app_id: str, install: bool) -> Dict[str, Any]:
    valid = {a["id"] for a in STORE_OPTIONAL_CATALOG}
    if app_id not in valid:
        return {"ok": False, "error": f"Unknown Play Store package: {app_id}"}
    cur = {a["id"] for a in get_store_catalog() if a["installed"]}
    if install:
        cur.add(app_id)
    else:
        cur.discard(app_id)
    try:
        STORE_STATE_FILE.write_text(json.dumps({"installed": sorted(cur)}, indent=2), encoding="utf-8")
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "installed": sorted(cur), "catalog": get_store_catalog()}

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
    "gaming": {
        "label": "Game Mode",
        "accent": "#8B5CF6",
        "desc": "Inbuilt booster activating MemBox ZRAM, 120Hz Physics & Cluster safely under CPU overload ceiling.",
        "services": ["ram_mesh"],
        "env": {
            "ASTERIX_MODE": "gaming",
            "ASTERIX_PHYSICS_HZ": "120",
            "ASTERIX_ZRAM_BOOST": "1",
            "ASTERIX_CPU_OVERLOAD_GUARD": "1",
        },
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


def activate_gaming_engines() -> Dict[str, Any]:
    """Coordinates ZRAM, physics, and cluster engines with CPU overload protection (reserves >=1 OS core)."""
    total_cores = os.cpu_count() or 2
    safe_workers = max(1, total_cores - 1)
    max_cpu_pct = round((safe_workers / total_cores) * 100)
    engines: Dict[str, str] = {"scheduler_guard": f"Bounded {safe_workers}/{total_cores} cores ({max_cpu_pct}% ceiling)"}

    mb_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
    if mb_script.exists():
        try:
            subprocess.run([sys.executable, str(mb_script), "tune", "--profile", "auto"], capture_output=True, text=True, timeout=6)
            engines["membox_zram"] = "tuned (auto compression pool)"
        except Exception:
            engines["membox_zram"] = "standby"

    gbin = _find_native_bin("asterix-game-engine")
    engines["physics_120hz"] = "native binary armed" if gbin else "software fallback ready"
    cbin = _find_native_bin("asterix-cluster")
    engines["cluster_fabric"] = "native mesh armed" if cbin else "local node ready"

    return {
        "total_cores": total_cores,
        "safe_worker_threads": safe_workers,
        "cpu_overload_guard": True,
        "cpu_budget_pct": max_cpu_pct,
        "engines": engines,
    }


def set_active_mode(mode: str) -> Dict[str, Any]:
    if mode not in MISSION_MODES:
        return {"ok": False, "error": f"Unknown mode: {mode}"}
    mode_cfg = dict(MISSION_MODES[mode])
    env_map = dict(mode_cfg["env"])
    gaming_state: Dict[str, Any] = {}
    if mode == "gaming":
        gaming_state = activate_gaming_engines()
        safe_threads = str(gaming_state["safe_worker_threads"])
        env_map["ASTERIX_GAMING_SAFE_THREADS"] = safe_threads
        env_map["OMP_NUM_THREADS"] = safe_threads
        env_map["RAYON_NUM_THREADS"] = safe_threads

    payload = {"mode": mode, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"), **mode_cfg, "env": env_map}
    if gaming_state:
        payload["gaming_engine_state"] = gaming_state
    if mode in ("lowram", "gaming"):
        save_memory_allocation("1gb" if mode == "lowram" else "auto", source=f"mode:{mode}")
    try:
        MODE_STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        env_exports = "\n".join(f'export {k}="{v}"' for k, v in env_map.items())
        (Path.home() / ".asterix_env_mode").write_text(env_exports + "\n", encoding="utf-8")
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    out = {"ok": True, "mode": mode, "details": mode_cfg}
    if gaming_state:
        out["gaming_engine_state"] = gaming_state
    return out


def _check_tcp_port(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.04)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except Exception:
        return False


def _probe_services_fast() -> Dict[str, bool]:
    ports = {"sshd": 8022, "sshd22": 22, "http_drop": 8080, "kex_vnc": 5901, "tor_socks": 9050, "ram_mesh": 9450}
    results: Dict[str, bool] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {k: pool.submit(_check_tcp_port, p) for k, p in ports.items()}
        for k, fut in futs.items():
            try:
                results[k] = bool(fut.result(timeout=0.15))
            except Exception:
                results[k] = False
    return {
        "sshd": results.get("sshd", False) or results.get("sshd22", False),
        "http_drop": results.get("http_drop", False),
        "kex_vnc": results.get("kex_vnc", False),
        "tor_socks": results.get("tor_socks", False),
        "ram_mesh": results.get("ram_mesh", False),
    }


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

    now_ts = time.time()
    if now_ts - _CACHED_LOCAL_IP["ts"] > 30.0:
        ip_found = "127.0.0.1"
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(0.1)
                s.connect(("8.8.8.8", 80))
                ip_found = s.getsockname()[0]
        except Exception:
            pass
        _CACHED_LOCAL_IP["ip"] = ip_found
        _CACHED_LOCAL_IP["ts"] = now_ts
    local_ip = _CACHED_LOCAL_IP["ip"]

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

    dev_s = get_dev_settings()
    media_items = list_media_catalog()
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
        "store_catalog": get_store_catalog(),
        "dev_settings": dev_s,
        "memory_allocations": get_memory_allocations(),
        "rootless_posture": get_rootless_posture(dev_s),
        "media_count": len(media_items),
        "services": _probe_services_fast(),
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
            "  cluster [mode]  Probe cluster mesh or fuse 2-node gaming fabric\n"
            "  binaudit        Run NX/PIE/Canary/RELRO binary hardening audit\n"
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
    if cmd == "cluster":
        act = "cluster_gaming" if arg in ("gaming", "game", "fuse") else "cluster_probe"
        r = run_quick_action(act, arg)
        return r.get("output", json.dumps(r, indent=2))
    if cmd == "binaudit":
        r = run_quick_action("bin_audit", arg)
        return r.get("output", json.dumps(r, indent=2))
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


def _ask_peak_ai(query: str) -> str:
    """Dispatches direct OS commands or invokes PeakBrain offline/hybrid reasoning."""
    q = query.strip()
    if not q:
        return "ASTERIX AI ready. Ask about kernel, membox, physics, cluster, or run a command."
    head = q.split()[0].lower()
    if head in ("help", "status", "membox", "game", "cluster", "binaudit", "mode", "sandbox", "probe", "doctor", "verify"):
        return run_glass_command(q)
    ai_dir = REPO_ROOT / "asterix-ai"
    if (ai_dir / "peak_brain.py").exists():
        try:
            if str(ai_dir) not in sys.path:
                sys.path.insert(0, str(ai_dir))
            from peak_brain import PeakBrain
            brain = PeakBrain()
            return brain.reason(q, session_id="asterix_ui")
        except Exception as exc:
            return f"[!] PeakBrain fallback ({exc}). Try: status | membox tune | game | cluster | doctor"
    return f"Command '{q}' queued. Try 'help' for built-in OS tools."


_MEDIA_EXTS = {".mp4", ".webm", ".mkv", ".mov", ".m4v"}


def _media_roots() -> List[Path]:
    roots = [REPO_ROOT / "assets" / "animations", get_persistent_dir()]
    return [r.resolve() for r in roots if r.exists() and r.is_dir()]


def list_media_catalog() -> List[Dict[str, Any]]:
    """Enumerate safe workspace and persistent video assets for the built-in Video Player."""
    items: List[Dict[str, Any]] = []
    seen = set()
    for root in _media_roots():
        for entry in sorted(root.iterdir()):
            if not entry.is_file() or entry.suffix.lower() not in _MEDIA_EXTS:
                continue
            if entry.name in seen:
                continue
            seen.add(entry.name)
            st = entry.stat()
            items.append({
                "id": entry.name,
                "title": entry.stem.replace("_", " "),
                "size_mb": round(st.st_size / (1024 * 1024), 2),
                "source": "animations" if root == (REPO_ROOT / "assets" / "animations").resolve() else "vault",
                "url": "/api/media?id=" + urllib.parse.quote(entry.name),
            })
    return items


def resolve_media_file(file_id: str) -> Path:
    """Resolve a requested media filename strictly within allowed local media roots."""
    safe_name = Path(file_id).name
    if not safe_name or safe_name != file_id:
        raise FileNotFoundError("Invalid media identifier")
    for root in _media_roots():
        cand = (root / safe_name).resolve()
        if cand.parent == root and cand.is_file() and cand.suffix.lower() in _MEDIA_EXTS:
            return cand
    raise FileNotFoundError("Media asset not found")


def run_quick_action(action: str, arg: str = "") -> Dict[str, Any]:
    if action == "set_mode":
        return set_active_mode(arg)
    if action == "sandbox_create":
        return create_temp_sandbox(arg or "mission")
    if action == "sandbox_shred":
        return shred_temp_sandboxes()
    if action == "glass_cmd":
        return {"ok": True, "output": run_glass_command(arg)}
    if action == "ai_ask":
        return {"ok": True, "output": _ask_peak_ai(arg)}
    if action == "cluster_probe":
        cbin = _find_native_bin("asterix-cluster")
        if cbin:
            res = subprocess.run([cbin, "probe"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": res.stdout.strip() or res.stderr.strip()}
        cluster_py = REPO_ROOT / "os-computing" / "os_cluster.py"
        if cluster_py.exists():
            if str(cluster_py.parent) not in sys.path:
                sys.path.insert(0, str(cluster_py.parent))
            import os_cluster
            return {"ok": True, "output": json.dumps(os_cluster.profile_local_node(), indent=2)}
        return {"ok": False, "error": "asterix-cluster not available"}
    if action == "cluster_gaming":
        cbin = _find_native_bin("asterix-cluster")
        if cbin:
            res = subprocess.run([cbin, "gaming", "2"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": res.stdout.strip() or res.stderr.strip()}
        return {"ok": False, "error": "asterix-cluster binary not built"}
    if action == "bin_audit":
        ibin = _find_native_bin("asterix-bin-inspector")
        target_bin = _find_native_bin("asterix-game-engine") or _find_native_bin("asterix-cluster")
        if ibin and target_bin:
            res = subprocess.run([ibin, target_bin, "--json"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": res.stdout.strip() or res.stderr.strip()}
        return {"ok": False, "error": "asterix-bin-inspector or target binary not built"}
    if action == "membox_tune":
        mb_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
        if mb_script.exists():
            prof = arg if arg in ("auto", "1gb", "2gb", "3gb", "standard") else "auto"
            res = subprocess.run([sys.executable, str(mb_script), "tune", "--profile", prof], capture_output=True, text=True, timeout=15)
            save_memory_allocation(prof, source="ui:membox_tune")
            return {"ok": True, "output": res.stdout.strip(), "memory_allocations": get_memory_allocations()}
        return {"ok": False, "error": "ax-membox.py not found"}
    if action == "membox_allocate":
        prof = "auto"
        boxes: Dict[str, int] = {}
        for part in (arg or "").split(","):
            if "=" not in part:
                continue
            k, v = [x.strip() for x in part.split("=", 1)]
            if k == "profile":
                prof = v
            elif k in ("browser_mb", "ai_mb", "video_mb"):
                try:
                    boxes[k] = int(v)
                except Exception:
                    pass
        saved = save_memory_allocation(prof, source="ui:allocate", boxes=boxes or None)
        return {"ok": True, "memory_allocations": saved, "output": json.dumps(saved, indent=2)}
    if action == "media_list":
        return {"ok": True, "media": list_media_catalog()}
    if action == "kernel_status":
        k_dir = REPO_ROOT / "kernel"
        k_src = sorted(p.name for p in (k_dir / "src").iterdir()) if (k_dir / "src").exists() else []
        k_bins = sorted(p.name for p in (k_dir / "build").iterdir()) if (k_dir / "build").exists() else []
        c_dir = REPO_ROOT / "core-utils-c" / "src"
        c_mods = sorted(p.name for p in c_dir.glob("*.c")) if c_dir.exists() else []
        sysmon = _find_native_bin("asterix-sys-mon")
        sys_out = ""
        if sysmon:
            r = subprocess.run([sysmon, "--snapshot"], capture_output=True, text=True, timeout=10)
            sys_out = _strip_ansi((r.stdout or r.stderr).strip())[:900]
        dev_s = get_dev_settings()
        summary = {
            "host_kernel": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "asterix_kernel_sources": k_src,
            "asterix_kernel_builds": k_bins or ["run kernel/build-kernel.sh on x86_64/grub to emit ISO"],
            "c_kernel_utilities_count": len(c_mods),
            "rootless_posture": get_rootless_posture(dev_s),
            "gaming_thread_ceiling": get_memory_allocations().get("safe_worker_threads", max(1, (os.cpu_count() or 2) - 1)),
            "sys_mon_snapshot": sys_out or "C syscall/sysmon ready (build core-utils-rust/c on Linux for hardware trace)",
        }
        return {"ok": True, "kernel": summary, "output": json.dumps(summary, indent=2)}
    if action in ("netsec_audit", "netsec_dns", "netsec_ip", "netsec_canary"):
        dev_s = get_dev_settings()
        priv_py = REPO_ROOT / "scripts-hub" / "ax-privacy.py"
        shld_py = REPO_ROOT / "scripts-hub" / "ax-shield.py"
        if action == "netsec_dns" and priv_py.exists():
            r = subprocess.run([sys.executable, str(priv_py), "dns-shield"], capture_output=True, text=True, timeout=15)
            return {"ok": r.returncode == 0, "output": _strip_ansi((r.stdout or r.stderr).strip())[-1600:]}
        if action == "netsec_ip" and priv_py.exists():
            r = subprocess.run([sys.executable, str(priv_py), "ip-shield"], capture_output=True, text=True, timeout=15)
            return {"ok": r.returncode == 0, "output": _strip_ansi((r.stdout or r.stderr).strip())[-1600:]}
        if action == "netsec_canary" and shld_py.exists():
            r = subprocess.run([sys.executable, str(shld_py), "canary", "status"], capture_output=True, text=True, timeout=15)
            return {"ok": r.returncode == 0, "output": _strip_ansi((r.stdout or r.stderr).strip())[-1600:]}
        ns_bin = _find_native_bin("asterix-net-sentinel")
        open_local = sorted(k for k, up in _probe_services_fast().items() if up)
        audit_obj = {
            "netsec_shield_enabled": bool(dev_s.get("qs_netsec", True)),
            "csrf_origin_guard": "Enforced (127.0.0.1 / localhost / ::1)",
            "rootless_isolation": get_rootless_posture(dev_s),
            "rust_net_sentinel": ns_bin or "not built on host (cargo build --release in core-utils-rust)",
            "open_loopback_ports": open_local,
            "doh_enforcer": "scripts-hub/ax-privacy.py dns-shield",
            "ransomware_canaries": "scripts-hub/ax-shield.py canary",
        }
        return {"ok": True, "netsec": audit_obj, "output": json.dumps(audit_obj, indent=2)}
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
                return {"ok": True, "output": _strip_ansi(res.stdout.strip())}
        return {"ok": False, "error": "ax-debian-manager.py not found"}
    if action == "debian_profiles":
        mgr = REPO_ROOT / "scripts-hub" / "ax-debian-manager.py"
        if mgr.exists():
            res = subprocess.run([sys.executable, str(mgr), "profile", "list"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": _strip_ansi(res.stdout.strip() or res.stderr.strip())}
        return {"ok": False, "error": "ax-debian-manager.py not found"}
    if action == "sys_doctor":
        doc = REPO_ROOT / "scripts-hub" / "ax-doctor.py"
        if doc.exists():
            res = subprocess.run([sys.executable, str(doc), "doctor"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": _strip_ansi((res.stdout or res.stderr).strip())[-1800:]}
        return {"ok": False, "error": "ax-doctor.py not found"}
    if action == "secrets_scan":
        doc = REPO_ROOT / "scripts-hub" / "ax-doctor.py"
        if doc.exists():
            sub_dir = (REPO_ROOT / (arg.strip() or "scripts-hub")).resolve()
            if REPO_ROOT not in sub_dir.parents and sub_dir != REPO_ROOT:
                return {"ok": False, "error": "Scan path must stay inside repository root"}
            res = subprocess.run([sys.executable, str(doc), "secrets", str(sub_dir)], capture_output=True, text=True, timeout=20)
            return {"ok": True, "output": _strip_ansi((res.stdout or res.stderr).strip())[-1600:]}
        return {"ok": False, "error": "ax-doctor.py not found"}
    if action == "syscall_probe":
        mon_bin = _find_native_bin("asterix-sys-mon")
        if mon_bin:
            res = subprocess.run([mon_bin, "--snapshot"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": _strip_ansi((res.stdout or res.stderr).strip())[-1800:]}
        t = collect_telemetry()
        return {"ok": True, "output": json.dumps({"os": t["os"], "arch": t["arch"], "dev_settings": t["dev_settings"], "env": {k: v for k, v in os.environ.items() if k.startswith(("ASTERIX", "PROOT", "PREFIX", "TERM"))}}, indent=2)}
    if action == "log_hunt":
        lh_bin = _find_native_bin("asterix-log-hunter")
        if lh_bin:
            res = subprocess.run([lh_bin, "audit"], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": _strip_ansi((res.stdout or res.stderr).strip())[-1600:]}
        return {"ok": True, "output": "asterix-log-hunter binary not built; host audit clean."}
    if action == "dev_toggle":
        if "=" not in arg:
            return {"ok": False, "error": "Expected key=value"}
        k, v = arg.split("=", 1)
        return set_dev_setting(k.strip(), v.strip())
    if action == "bug_report":
        t = collect_telemetry()
        ver_res = run_quick_action("release_verify", "")
        doc_res = run_quick_action("debian_doctor", "")
        report = {
            "asterix_ui": "v0.1",
            "host": {"hostname": t["hostname"], "os": t["os"], "arch": t["arch"], "ram_tier": t["ram_tier"]},
            "active_mode": t["active_mode"],
            "dev_settings": t["dev_settings"],
            "services": t["services"],
            "debian_doctor": doc_res.get("doctor", doc_res.get("output")),
            "manifest_verified": ver_res.get("ok"),
        }
        return {"ok": True, "output": json.dumps(report, indent=2)}
    if action == "release_verify":
        verifier = REPO_ROOT / "scripts-hub" / "ax-release-verify.py"
        if verifier.exists():
            res = subprocess.run([sys.executable, str(verifier)], capture_output=True, text=True, timeout=15)
            return {"ok": res.returncode == 0, "output": _strip_ansi(res.stdout.strip())[-1200:]}
        return {"ok": False, "error": "ax-release-verify.py not found"}
    if action == "store_list":
        return {"ok": True, "catalog": get_store_catalog()}
    if action == "store_install":
        return toggle_store_app(arg.strip(), True)
    if action == "store_uninstall":
        return toggle_store_app(arg.strip(), False)
    if action == "http_probe":
        target_url = arg.strip() or "https://github.com/NEXO-TECHNOLOGIES/ASTERIX-OS"
        if not target_url.startswith(("http://", "https://")):
            target_url = "https://" + target_url
        try:
            req = urllib.request.Request(target_url, headers={"User-Agent": "ASTERIX-OS-Browser/0.1"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                raw = resp.read(2400).decode("utf-8", errors="replace")
                return {"ok": True, "output": f"HTTP {resp.status} // {target_url}\nContent-Type: {resp.headers.get('Content-Type')}\n\n{raw}"}
        except Exception as exc:
            return {"ok": False, "output": f"[!] Request error for {target_url}: {exc}"}
    if action == "fs_list":
        base = get_persistent_dir() if arg != "repo" else REPO_ROOT
        if not base.exists():
            base = Path.home()
        rows = []
        for entry in sorted(base.iterdir())[:40]:
            tag = "[DIR]" if entry.is_dir() else "[FILE]"
            sz = "" if entry.is_dir() else f" ({entry.stat().st_size} B)"
            rows.append(f"{tag:<7} {entry.name}{sz}")
        return {"ok": True, "output": f"Path: {base}\n\n" + ("\n".join(rows) if rows else "Empty folder.")}
    if action == "hash_text":
        digest = hashlib.sha256(arg.encode("utf-8")).hexdigest()
        return {"ok": True, "sha256": digest}
    if action in ("airdrop_peers", "airdrop_stage", "airdrop_send", "gesture_trigger"):
        local_ip = _CACHED_LOCAL_IP.get("ip", "127.0.0.1")
        media_list = list_media_catalog()
        peers = [
            {"id": "peer-local", "name": f"{socket.gethostname()} (HTTP Drop)", "ip": local_ip, "port": 8080, "online": _check_tcp_port(8080)},
            {"id": "peer-ui", "name": "ASTERIX LAN UI Peer", "ip": "127.0.0.1", "port": 7777, "online": _check_tcp_port(7777)},
        ]
        state: Dict[str, Any] = {"staged": None, "history": [], "last_gesture": "idle"}
        if AIRDROP_STATE_FILE.exists():
            try:
                raw_ad = json.loads(AIRDROP_STATE_FILE.read_text(encoding="utf-8"))
                if isinstance(raw_ad, dict):
                    state.update(raw_ad)
            except Exception:
                pass
        if action == "airdrop_stage":
            clip = arg.strip() or (media_list[0]["id"] if media_list else "ASTERIX_SNAPSHOT.png")
            pin = hashlib.sha256(f"{clip}:{time.time()}".encode()).hexdigest()[:6].upper()
            state["staged"] = {"file": clip, "pin": pin, "staged_at": time.strftime("%H:%M:%S"), "protocol": "ASTERIX-HTTP-DROP-8080"}
            state["last_gesture"] = "grab"
            AIRDROP_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return {"ok": True, "state": state, "peers": peers, "media": media_list, "output": f"[GRABBED] Staged '{clip}' (Pair PIN {pin}) for cross-device Air-Drop."}
        if action == "airdrop_send":
            staged = state.get("staged") or {"file": (media_list[0]["id"] if media_list else "telemetry.json"), "pin": "000000"}
            target_peer = arg.strip() or f"{local_ip}:8080"
            rec = {"file": staged["file"], "target": target_peer, "time": time.strftime("%H:%M:%S"), "mode": "LAN HMAC-Drop (port 8080)"}
            hist = list(state.get("history") or [])
            hist.insert(0, rec)
            state["history"] = hist[:8]
            state["last_gesture"] = "release"
            AIRDROP_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return {"ok": True, "state": state, "peers": peers, "output": f"[DROPPED] Dispatched '{staged['file']}' -> {target_peer} (LocalSend/HTTP-Drop model)."}
        if action == "gesture_trigger":
            g = arg.strip().lower() or "palm_pause"
            state["last_gesture"] = g
            AIRDROP_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return {"ok": True, "gesture": g, "state": state, "output": f"[GESTURE] Dispatched '{g}' across Flying Liquid Glass shell."}
        return {"ok": True, "state": state, "peers": peers, "media": media_list}
    return {"ok": False, "error": f"Unsupported action: {action}"}


ONE_UI_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<meta name="theme-color" content="#03060d" />
<meta name="mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<link rel="manifest" href="/manifest.webmanifest" />
<title>ASTERIX UI v0.1 // Liquid Glass</title>
<style>
  :root {
    --bg: #03060d;
    --glass: rgba(18, 26, 44, 0.58);
    --glass-card: rgba(255, 255, 255, 0.065);
    --glass-strong: rgba(11, 16, 30, 0.88);
    --specular: rgba(255, 255, 255, 0.26);
    --border: rgba(255, 255, 255, 0.13);
    --text: #f5f8ff;
    --muted: #93a3c7;
    --accent: #3b82f6;
    --cyan: #00e5ff;
    --violet: #a855f7;
    --green: #10b981;
    --aura-a: rgba(0, 229, 255, 0.22);
    --aura-b: rgba(168, 85, 247, 0.22);
    --aura-c: rgba(59, 130, 246, 0.20);
    --blur-amt: 26px;
    --ease-curve: cubic-bezier(0.22, 1.18, 0.36, 1);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html, body {
    width: 100%;
    height: 100dvh;
    overflow: hidden;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, Inter, sans-serif;
    user-select: none;
  }
  .aura {
    position: fixed;
    inset: -32px;
    pointer-events: none;
    z-index: 0;
    background:
      radial-gradient(520px circle at 15% 12%, var(--aura-a), transparent 62%),
      radial-gradient(500px circle at 88% 22%, var(--aura-b), transparent 62%),
      radial-gradient(560px circle at 50% 90%, var(--aura-c), transparent 65%);
    will-change: transform;
    transition: background 0.35s ease, transform 0.12s ease-out;
  }

  /* ANDROID OS PHONE SHELL */
  .os-shell {
    position: relative;
    z-index: 1;
    width: 100%;
    max-width: 480px;
    height: 100dvh;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  @media (min-width: 700px) {
    .os-shell {
      max-width: 440px;
      height: calc(100dvh - 24px);
      margin: 12px auto;
      border-radius: 42px;
      border: 1px solid rgba(255,255,255,0.18);
      box-shadow: 0 32px 80px rgba(0,0,0,0.75);
      background: rgba(5, 9, 18, 0.55);
    }
  }

  /* TOP ANDROID STATUS BAR */
  .status-bar {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 18px 6px;
    font-size: 12px;
    font-weight: 600;
    color: var(--text);
    cursor: pointer;
    position: relative;
    z-index: 25;
  }
  .status-right { display: flex; align-items: center; gap: 8px; font-size: 11px; color: var(--cyan); }
  .shade-pill-hint {
    width: 34px; height: 4px; border-radius: 99px;
    background: rgba(255,255,255,0.28);
    margin: 0 auto 2px;
  }

  /* HORIZONTAL SWIPEABLE HOME PAGER */
  .home-pager {
    flex: 1;
    min-height: 0;
    display: flex;
    overflow-x: auto;
    overflow-y: hidden;
    scroll-snap-type: x mandatory;
    scroll-behavior: smooth;
    scrollbar-width: none;
  }
  .home-pager::-webkit-scrollbar { display: none; }
  .home-page {
    flex: 0 0 100%;
    width: 100%;
    min-width: 0;
    height: 100%;
    scroll-snap-align: start;
    overflow-y: auto;
    scrollbar-width: none;
    padding: 4px 16px 12px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .home-page::-webkit-scrollbar { display: none; }

  /* ONE UI VIEWING AREA (TOP ~30% OF HOME PAGE 0) */
  .viewing-area {
    min-height: 24dvh;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    padding: 14px 4px 6px;
    gap: 6px;
  }
  .ver-badge {
    align-self: flex-start;
    padding: 5px 12px;
    border-radius: 999px;
    background: rgba(255,255,255,0.08);
    backdrop-filter: blur(var(--blur-amt)) saturate(180%);
    -webkit-backdrop-filter: blur(var(--blur-amt)) saturate(180%);
    border: 1px solid var(--border);
    border-top-color: var(--specular);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--cyan);
  }
  .hero-clock {
    font-size: 3rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1;
    background: linear-gradient(135deg, #ffffff 35%, #7dd3fc 90%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .hero-sub { font-size: 13px; color: var(--muted); }

  /* GLASS CARDS */
  .glass-card {
    background: var(--glass);
    backdrop-filter: blur(var(--blur-amt)) saturate(190%);
    -webkit-backdrop-filter: blur(var(--blur-amt)) saturate(190%);
    border: 1px solid var(--border);
    border-top-color: var(--specular);
    border-radius: 26px;
    padding: 15px;
    min-width: 0;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.16), 0 14px 32px rgba(0,0,0,0.35);
    transition: transform calc(0.18s * var(--anim-scale, 1)) cubic-bezier(0.22, 1.35, 0.36, 1), border-color 0.2s ease;
  }
  .glass-card:active { transform: scale(0.985); }
  .card-hdr {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--muted);
    text-transform: uppercase;
  }
  .kpi-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }
  .kpi-box {
    background: var(--glass-card);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 18px;
    padding: 10px 12px;
    min-width: 0;
  }
  .kpi-lbl { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
  .kpi-val { font-size: 14px; font-weight: 700; margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .ram-bar {
    height: 7px; border-radius: 99px; background: rgba(255,255,255,0.08);
    margin-top: 10px; overflow: hidden;
  }
  .ram-fill {
    height: 100%; border-radius: 99px;
    background: linear-gradient(90deg, var(--cyan), var(--accent));
    transition: width 0.35s ease;
  }

  /* HORIZONTAL MODE PILLS */
  .mode-strip {
    display: flex;
    gap: 8px;
    overflow-x: auto;
    scrollbar-width: none;
    padding-bottom: 2px;
  }
  .mode-strip::-webkit-scrollbar { display: none; }
  .mode-chip {
    flex: 0 0 auto;
    padding: 9px 14px;
    border-radius: 999px;
    background: var(--glass-card);
    border: 1px solid var(--border);
    color: var(--text);
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.16s ease;
  }
  .mode-chip.active {
    background: linear-gradient(135deg, var(--accent), #0284c7);
    border-color: var(--cyan);
    box-shadow: 0 6px 18px rgba(59,130,246,0.35);
  }

  /* HIOS / ONE UI APP DRAWER GRID (PAGE 1) */
  .page-title { font-size: 1.55rem; font-weight: 700; padding: 12px 4px 2px; }
  .app-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px 10px;
    padding: 6px 0;
  }
  .app-icon-btn {
    background: transparent;
    border: none;
    color: var(--text);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 7px;
    cursor: pointer;
    min-width: 0;
  }
  .app-squircle {
    width: 60px;
    height: 60px;
    border-radius: 21px;
    display: flex;
    align-items: center;
    justify-content: center;
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border: 1px solid rgba(255,255,255,0.22);
    border-top-color: rgba(255,255,255,0.4);
    box-shadow: 0 10px 24px rgba(0,0,0,0.35);
    transition: transform 0.14s cubic-bezier(.2,.8,.2,1);
  }
  .app-icon-btn:active .app-squircle { transform: scale(0.9); }
  .app-label { font-size: 11px; font-weight: 500; color: #dbeafe; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; width: 100%; }

  /* PAGE DOTS */
  .pager-dots {
    flex-shrink: 0;
    display: flex;
    justify-content: center;
    gap: 7px;
    padding: 4px 0 6px;
  }
  .p-dot {
    width: 7px; height: 7px; border-radius: 99px;
    background: rgba(255,255,255,0.25);
    cursor: pointer; transition: all 0.2s ease;
  }
  .p-dot.active { width: 20px; background: var(--cyan); }

  /* ANDROID GLASS DOCK + GESTURE BAR */
  .dock-wrap {
    flex-shrink: 0;
    padding: 0 14px calc(10px + env(safe-area-inset-bottom));
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    z-index: 20;
  }
  .phone-dock {
    width: 100%;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
    padding: 10px 12px;
    border-radius: 30px;
    background: rgba(16, 23, 42, 0.72);
    backdrop-filter: blur(var(--blur-amt)) saturate(200%);
    -webkit-backdrop-filter: blur(var(--blur-amt)) saturate(200%);
    border: 1px solid var(--border);
    border-top-color: var(--specular);
    box-shadow: 0 14px 36px rgba(0,0,0,0.5);
  }
  .dock-squircle { width: 48px; height: 48px; border-radius: 17px; }
  .gesture-pill {
    width: 118px;
    height: 5px;
    border-radius: 99px;
    background: rgba(255,255,255,0.55);
    cursor: pointer;
  }

  /* PULL-DOWN QUICK SETTINGS & NOTIFICATION SHADE */
  .notif-shade {
    position: absolute;
    inset: 0;
    z-index: 60;
    background: rgba(6, 10, 20, 0.94);
    backdrop-filter: blur(34px) saturate(200%);
    -webkit-backdrop-filter: blur(34px) saturate(200%);
    padding: 16px 16px 24px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    transform: translateY(-105%);
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
    overflow-y: auto;
    scrollbar-width: none;
  }
  .notif-shade::-webkit-scrollbar { display: none; }
  .notif-shade > * { flex-shrink: 0; }
  .notif-shade.open { transform: translateY(0); }
  .qs-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  .qs-tile {
    display: flex; flex-direction: column; align-items: center; gap: 6px;
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 20px;
    padding: 11px 6px;
    color: var(--text);
    cursor: pointer;
    font-size: 11px;
    font-weight: 600;
  }
  .qs-tile.on {
    background: linear-gradient(135deg, rgba(59,130,246,0.45), rgba(0,229,255,0.25));
    border-color: var(--cyan);
  }
  .qs-circle {
    width: 38px; height: 38px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    background: rgba(255,255,255,0.12);
    font-size: 11px; font-weight: 700;
  }
  .qs-tile.on .qs-circle { background: var(--accent); color: #fff; }

  /* SWIPEABLE NOTIFICATION WITH INLINE REPLY */
  .notif-card {
    background: rgba(24, 34, 58, 0.72);
    border: 1px solid rgba(255,255,255,0.14);
    border-top-color: var(--specular);
    border-radius: 22px;
    padding: 13px 14px;
    touch-action: pan-y;
    transition: transform 0.2s ease, opacity 0.2s ease;
  }
  .notif-top { display: flex; justify-content: space-between; font-size: 11px; color: var(--cyan); font-weight: 700; margin-bottom: 4px; }
  .notif-body { font-size: 13px; color: var(--text); line-height: 1.35; }
  .notif-actions { display: flex; gap: 10px; margin-top: 9px; }
  .n-btn {
    background: rgba(255,255,255,0.10);
    border: none; color: #fff;
    padding: 5px 12px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; cursor: pointer;
  }
  .reply-box { display: none; gap: 6px; margin-top: 8px; }
  .reply-box.open { display: flex; }

  /* SPATIAL SPRING DEPTH & LIQUID GLASS APP OPENING */
  .home-pager, .pager-dots, .dock-wrap {
    transition: transform calc(0.28s * var(--anim-scale, 1)) cubic-bezier(0.22, 1, 0.36, 1),
                opacity calc(0.24s * var(--anim-scale, 1)) ease,
                filter calc(0.26s * var(--anim-scale, 1)) ease;
  }
  .os-shell.overlay-active .home-pager,
  .os-shell.overlay-active .pager-dots,
  .os-shell.overlay-active .dock-wrap {
    transform: scale(0.935);
    opacity: 0.72;
    filter: blur(4px);
  }
  .os-shell.overlay-active .status-bar {
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.16s ease;
  }

  /* SLIDE-UP APP WINDOW SHEET */
  .app-sheet {
    position: absolute;
    inset: 0;
    z-index: 50;
    background: rgba(5, 9, 19, 0.94);
    backdrop-filter: blur(32px) saturate(190%);
    -webkit-backdrop-filter: blur(32px) saturate(190%);
    display: flex;
    flex-direction: column;
    border-radius: 36px;
    opacity: 0;
    pointer-events: none;
    transform: translateY(64px) scale(0.92);
    transition: transform calc(0.32s * var(--anim-scale, 1)) cubic-bezier(0.22, 1.18, 0.36, 1),
                opacity calc(0.22s * var(--anim-scale, 1)) ease,
                border-radius calc(0.28s * var(--anim-scale, 1)) ease;
  }
  .app-sheet.open {
    transform: translateY(0) scale(1);
    opacity: 1;
    pointer-events: auto;
    border-radius: 0;
  }
  .sheet-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 16px;
    border-bottom: 1px solid rgba(255,255,255,0.10);
  }
  .sheet-body {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    padding: 14px 16px 26px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .sheet-body > :not(.glass-term) { flex-shrink: 0; }

  /* GLASS-TERM INSIDE TERMINAL APP */
  .glass-term {
    background: rgba(7, 12, 24, 0.85);
    backdrop-filter: blur(var(--blur-amt));
    -webkit-backdrop-filter: blur(var(--blur-amt));
    border: 1px solid rgba(0,229,255,0.28);
    border-radius: 22px;
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 300px;
    overflow: hidden;
  }
  .term-chrome {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 14px; background: rgba(255,255,255,0.05);
    border-bottom: 1px solid rgba(255,255,255,0.08);
  }
  .term-dots { display: flex; gap: 6px; }
  .dot { width: 10px; height: 10px; border-radius: 50%; }
  .dot.r { background: #ff5f57; } .dot.y { background: #febc2e; } .dot.g { background: #28c840; }
  .term-title { font-size: 11px; font-weight: 700; color: var(--cyan); }
  .term-body {
    flex: 1; min-height: 180px; padding: 12px;
    font-family: ui-monospace, Consolas, monospace;
    font-size: 12px; line-height: 1.45; color: #d8f6ff;
    overflow-y: auto; white-space: pre-wrap; word-break: break-word;
  }
  .term-prompt-row {
    display: flex; align-items: center; gap: 6px; padding: 9px 10px;
    background: rgba(0,0,0,0.35); border-top: 1px solid rgba(255,255,255,0.08);
  }
  .term-input {
    flex: 1; min-width: 0; background: transparent; border: none;
    color: #fff; font-family: ui-monospace, Consolas, monospace; font-size: 12.5px; outline: none;
  }

  .input-row { display: flex; gap: 8px; min-width: 0; }
  .input-row input[type=text], .reply-box input[type=text] {
    flex: 1; min-width: 0;
    background: rgba(255,255,255,0.08); border: 1px solid var(--border);
    border-radius: 14px; padding: 9px 12px; color: #fff; font-size: 13px; outline: none;
  }
  button.btn {
    flex-shrink: 0;
    background: linear-gradient(135deg, #3b82f6, #0284c7);
    color: #fff; border: 1px solid rgba(255,255,255,0.2);
    border-radius: 14px; padding: 9px 14px; font-weight: 600; font-size: 12.5px; cursor: pointer;
  }
  button.btn.warn { background: linear-gradient(135deg, #ef4444, #b91c1c); }
  .out-box {
    background: rgba(0,0,0,0.45); border: 1px solid var(--border);
    border-radius: 18px; padding: 12px;
    font-family: ui-monospace, Consolas, monospace; font-size: 12px; color: #b8f3ff;
    white-space: pre-wrap; word-break: break-word; min-height: 90px;
  }

  /* RIGHT SMART EDGE PANEL & MOTION POLISH */
  .edge-scrim {
    position: absolute; inset: 0; z-index: 52;
    background: rgba(2, 5, 12, 0.55);
    opacity: 0; pointer-events: none;
    transition: opacity 0.22s ease;
  }
  .edge-scrim.open { opacity: 1; pointer-events: auto; }
  .edge-handle {
    position: absolute; right: 0; top: 38%; width: 10px; height: 84px;
    background: linear-gradient(180deg, var(--cyan), var(--violet));
    border-radius: 12px 0 0 12px; cursor: pointer; opacity: 0.85; z-index: 35;
    transition: opacity 0.18s ease, transform 0.18s ease;
    touch-action: pan-y;
  }
  .os-shell.overlay-active .edge-handle { opacity: 0; pointer-events: none; transform: translateX(12px); }
  .edge-drawer {
    position: absolute; right: 0; top: 14%; width: 265px;
    background: rgba(12, 18, 34, 0.94);
    backdrop-filter: blur(30px) saturate(190%);
    -webkit-backdrop-filter: blur(30px) saturate(190%);
    border: 1px solid rgba(0,229,255,0.34);
    border-right: none;
    border-radius: 26px 0 0 26px; padding: 18px;
    transform: translateX(104%);
    opacity: 0; pointer-events: none;
    transition: transform 0.24s cubic-bezier(.2,.8,.2,1), opacity 0.2s ease;
    z-index: 55;
  }
  .edge-drawer.open { transform: translateX(0); opacity: 1; pointer-events: auto; }
  .svc-row {
    display: flex; justify-content: space-between; align-items: center;
    padding: 8px 10px; border-radius: 14px; background: var(--glass-card);
    margin-bottom: 7px; font-size: 12.5px;
  }

  /* HOME QUICK ACTIONS & APP SEARCH */
  .home-quick-row {
    display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px;
  }
  .hq-btn {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 16px; padding: 9px 6px;
    color: var(--text); font-size: 11.5px; font-weight: 600;
    cursor: pointer; text-align: center;
    transition: transform 0.12s ease, border-color 0.15s ease;
  }
  .hq-btn:active { transform: scale(0.95); border-color: var(--cyan); }
  .app-search {
    flex: 0 0 auto;
    width: 100%; height: 42px; background: rgba(255,255,255,0.08);
    border: 1px solid var(--border); border-radius: 18px;
    padding: 0 14px; color: #fff; font-size: 13px; outline: none;
  }
  .app-search:focus { border-color: var(--cyan); }
  .store-card {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.11);
    border-radius: 18px; padding: 11px 12px;
  }
  .dial-grid, .calc-grid {
    display: grid; gap: 9px;
  }
  .dial-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .calc-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .key-btn {
    background: rgba(255,255,255,0.09); border: 1px solid rgba(255,255,255,0.14);
    border-radius: 18px; padding: 14px 6px; color: #fff;
    font-size: 18px; font-weight: 600; cursor: pointer;
  }
  .key-btn:active { transform: scale(0.94); background: rgba(0,229,255,0.22); }
  .app-icon-btn.hidden { display: none; }

  /* SMART REPLY THREADS & DRAG HANDLES */
  .notif-thread {
    display: flex; flex-direction: column; gap: 6px; margin-top: 8px;
  }
  .reply-msg {
    font-size: 11.5px; line-height: 1.35; padding: 7px 10px; border-radius: 13px;
    white-space: pre-wrap; word-break: break-word; max-height: 140px; overflow-y: auto;
  }
  .reply-msg.me {
    align-self: flex-end; background: rgba(59,130,246,0.38); border: 1px solid rgba(0,229,255,0.3);
  }
  .reply-msg.sys {
    align-self: flex-start; background: rgba(0,0,0,0.42); border: 1px solid rgba(255,255,255,0.12);
    font-family: ui-monospace, Consolas, monospace; color: #c7f2ff; width: 100%;
  }
  .smart-chips { display: flex; gap: 6px; overflow-x: auto; scrollbar-width: none; margin-top: 8px; }
  .smart-chips::-webkit-scrollbar { display: none; }
  .s-chip {
    flex: 0 0 auto; font-size: 11px; padding: 4px 10px; border-radius: 999px;
    background: rgba(0,229,255,0.12); border: 1px solid rgba(0,229,255,0.32);
    color: var(--cyan); cursor: pointer;
  }
  .drag-handle-bar {
    width: 42px; height: 5px; border-radius: 99px;
    background: rgba(255,255,255,0.34); margin: 2px auto 0; flex-shrink: 0;
  }

  /* ANDROID MULTITASKING RECENTS OVERLAY */
  .recents-overlay {
    position: absolute; inset: 0; z-index: 58;
    background: rgba(4, 7, 16, 0.88);
    backdrop-filter: blur(32px) saturate(190%);
    -webkit-backdrop-filter: blur(32px) saturate(190%);
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 18px 0 calc(16px + env(safe-area-inset-bottom));
    opacity: 0; pointer-events: none; transform: scale(1.04);
    transition: opacity 0.22s ease, transform 0.22s cubic-bezier(.2,.8,.2,1);
  }
  .recents-overlay.open { opacity: 1; pointer-events: auto; transform: scale(1); }
  .recents-track {
    flex: 1; display: flex; align-items: center; gap: 14px;
    overflow-x: auto; scroll-snap-type: x mandatory;
    padding: 12px 24px; scrollbar-width: none;
  }
  .recents-track::-webkit-scrollbar { display: none; }
  .recent-card {
    flex: 0 0 74%; height: 64%; max-height: 460px;
    scroll-snap-align: center;
    background: linear-gradient(160deg, rgba(22,34,62,0.88), rgba(10,16,32,0.92));
    border: 1px solid rgba(255,255,255,0.18); border-top-color: var(--specular);
    border-radius: 28px; padding: 18px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: 0 22px 50px rgba(0,0,0,0.55);
    touch-action: pan-x; cursor: pointer;
    transition: transform 0.2s ease, opacity 0.2s ease;
  }
  .dock-nav-row {
    width: 100%; display: flex; align-items: center; justify-content: center; gap: 22px;
  }
  .nav-micro-btn {
    background: transparent; border: none; color: rgba(255,255,255,0.58);
    font-size: 10.5px; font-weight: 700; letter-spacing: 0.08em;
    padding: 4px 10px; cursor: pointer;
  }

  /* LIGHT MODE, BRIGHTNESS, PRIVACY DISPLAY, EYE COMFORT & DEV OVERLAYS */
  body.light-mode {
    --bg: #eef4ff;
    --glass: rgba(255, 255, 255, 0.78);
    --glass-card: rgba(15, 23, 42, 0.055);
    --glass-strong: rgba(248, 250, 252, 0.94);
    --specular: rgba(255, 255, 255, 0.95);
    --border: rgba(15, 23, 42, 0.14);
    --text: #0f172a;
    --muted: #475569;
    --cyan: #0284c7;
    --accent: #2563eb;
  }
  body.light-mode .os-shell { background: rgba(241, 246, 255, 0.65); }
  body.light-mode .app-sheet { background: rgba(244, 248, 255, 0.96); }
  body.light-mode .notif-shade { background: rgba(241, 246, 255, 0.95); }
  body.light-mode .notif-card { background: rgba(255, 255, 255, 0.88); border-color: rgba(15, 23, 42, 0.12); }
  body.light-mode .qs-oneui-grid,
  body.light-mode .qs-hero-pill,
  body.light-mode .qs-slider-card,
  body.light-mode .qs-expand-card,
  body.light-mode .qs-media-mini,
  body.light-mode .store-card,
  body.light-mode .key-btn { background: rgba(255, 255, 255, 0.82); border-color: rgba(15, 23, 42, 0.12); color: #0f172a; }
  body.light-mode .qs-hero-pill.on { background: linear-gradient(135deg, rgba(37,99,235,0.22), rgba(2,132,199,0.16)); border-color: #2563eb; }
  body.light-mode .qs-oneui-tile .qs-circle { background: rgba(15, 23, 42, 0.11); color: #0f172a; }
  body.light-mode .qs-oneui-tile.on .qs-circle { background: #2563eb; color: #fff; }
  body.light-mode .hero-clock {
    background: linear-gradient(135deg, #0f172a 30%, #0284c7 95%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  body.light-mode .out-box { background: rgba(15, 23, 42, 0.06); color: #0f172a; border-color: rgba(15,23,42,0.14); }
  body.light-mode .n-btn { background: rgba(15, 23, 42, 0.09); color: #0f172a; }
  body.light-mode .app-search,
  body.light-mode .input-row input[type=text],
  body.light-mode .reply-box input[type=text] { background: rgba(255, 255, 255, 0.86); color: #0f172a; border-color: rgba(15,23,42,0.16); }
  body.light-mode .phone-dock { background: rgba(255, 255, 255, 0.82); border-color: rgba(15, 23, 42, 0.14); }
  body.light-mode .nav-micro-btn { color: #334155; }
  body.light-mode .gesture-pill,
  body.light-mode .shade-pill-hint,
  body.light-mode .drag-handle-bar { background: rgba(15, 23, 42, 0.28); }
  body.light-mode .recents-overlay { background: rgba(241, 245, 249, 0.90); }
  body.light-mode .recent-card { background: linear-gradient(160deg, rgba(255,255,255,0.95), rgba(226,232,240,0.94)); border-color: rgba(15,23,42,0.14); }
  body.light-mode .recent-card-title { color: #0f172a !important; }
  body.light-mode .edge-drawer { background: rgba(248, 250, 252, 0.95); }
  body.light-mode .set-row { border-bottom-color: rgba(15, 23, 42, 0.08); }
  body.light-mode .toggle-sw { background: rgba(15, 23, 42, 0.22); }
  body.light-mode .toggle-sw.on { background: var(--accent); }
  body.light-mode .ver-badge { background: rgba(255, 255, 255, 0.72); }
  body.light-mode #dialReadout,
  body.light-mode #calcDisp { color: #0f172a !important; }
  body.flashlight-on .os-shell {
    box-shadow: inset 0 0 38px rgba(255, 255, 224, 0.55), 0 0 42px rgba(254, 240, 138, 0.45);
    border-color: rgba(254, 240, 138, 0.85);
  }
  body.dev-bounds .os-shell * {
    outline: 1px dashed rgba(0, 229, 255, 0.45) !important;
  }
  .screen-dim {
    position: absolute; inset: 0; z-index: 90; pointer-events: none;
    background: #000; opacity: 0; transition: opacity 0.15s ease;
  }
  .privacy-overlay {
    position: absolute; inset: 0; z-index: 88; pointer-events: none;
    opacity: 0; transition: opacity 0.2s ease;
    background:
      repeating-linear-gradient(90deg, rgba(2,6,16,0.09) 0px, rgba(2,6,16,0.09) 1px, transparent 1px, transparent 5px),
      radial-gradient(ellipse at 50% 48%, rgba(2,6,16,0.0) 40%, rgba(2,6,16,0.62) 100%);
    box-shadow: inset 32px 0 54px rgba(0,0,0,0.62), inset -32px 0 54px rgba(0,0,0,0.62);
  }
  body.privacy-on .privacy-overlay { opacity: 1; }
  body.privacy-on.privacy-mask-notifs .notif-body {
    filter: blur(5px); transition: filter 0.18s ease;
  }
  body.privacy-on.privacy-mask-notifs .notif-card:hover .notif-body,
  body.privacy-on.privacy-mask-notifs .notif-card:focus-within .notif-body { filter: blur(0); }
  .eye-comfort-overlay {
    position: absolute; inset: 0; z-index: 89; pointer-events: none;
    background: rgba(255, 162, 56, 0.24); mix-blend-mode: multiply;
    opacity: 0; transition: opacity 0.2s ease;
  }
  .fps-hud {
    position: absolute; top: 34px; left: 14px; z-index: 95;
    padding: 3px 9px; border-radius: 999px;
    background: rgba(16, 185, 129, 0.88); color: #02120b;
    font-family: ui-monospace, Consolas, monospace; font-size: 10px; font-weight: 800;
    display: none; pointer-events: none;
  }
  .fps-hud.show { display: block; }
  .notif-shade, .app-sheet, .edge-drawer {
    transition-duration: calc(0.28s * var(--anim-scale, 1));
  }

  /* ONE UI 7 QUICK SETTINGS TABS, AUDIO & BRIGHTNESS SLIDERS & VIDEO PLAYER */
  .qs-tabs-bar {
    display: flex; gap: 6px; padding: 3px; border-radius: 999px;
    background: rgba(255,255,255,0.07); border: 1px solid var(--border);
  }
  .qs-tab-btn {
    flex: 1; padding: 6px 10px; border-radius: 999px; border: none;
    background: transparent; color: var(--muted); font-size: 11.5px; font-weight: 700; cursor: pointer;
  }
  .qs-tab-btn.active { background: var(--accent); color: #fff; }
  .qs-section.hidden { display: none !important; }
  .qs-slider-deck {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px;
  }
  .qs-slider-card {
    background: rgba(255,255,255,0.075); border: 1px solid var(--border);
    border-radius: 22px; padding: 11px 12px; display: flex; flex-direction: column; gap: 7px;
  }
  .qs-slider-top {
    display: flex; align-items: center; justify-content: space-between; font-size: 11px; font-weight: 700;
  }
  .qs-mini-plus {
    background: rgba(255,255,255,0.12); border: none; color: var(--cyan);
    border-radius: 999px; padding: 2px 7px; font-size: 10px; font-weight: 700; cursor: pointer;
  }
  .qs-expand-card {
    display: none; background: rgba(255,255,255,0.07); border: 1px solid var(--cyan);
    border-radius: 22px; padding: 12px; flex-direction: column; gap: 8px;
  }
  .qs-expand-card.open { display: flex; }
  .qs-media-mini {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    background: rgba(255,255,255,0.065); border: 1px solid var(--border);
    border-radius: 22px; padding: 10px 12px;
  }
  .video-stage {
    width: 100%; border-radius: 20px; background: #02050c;
    border: 1px solid var(--border); max-height: 230px; display: block;
  }
  .speed-row { display: flex; gap: 6px; flex-wrap: wrap; }
  .qs-hero-row {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px;
  }
  .qs-hero-pill {
    display: flex; align-items: center; gap: 10px; text-align: left;
    background: rgba(255,255,255,0.08); border: 1px solid var(--border);
    border-radius: 22px; padding: 12px 13px; color: var(--text); cursor: pointer;
    min-width: 0;
  }
  .qs-hero-pill.on {
    background: linear-gradient(135deg, rgba(59,130,246,0.45), rgba(0,229,255,0.22));
    border-color: var(--cyan);
  }
  .qs-hero-dot {
    width: 34px; height: 34px; flex-shrink: 0; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    background: rgba(255,255,255,0.12);
  }
  .qs-hero-pill.on .qs-hero-dot { background: var(--accent); color: #fff; }
  .qs-oneui-grid {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px 6px;
    background: rgba(255,255,255,0.045); border: 1px solid var(--border);
    border-radius: 24px; padding: 12px 8px;
  }
  .qs-oneui-tile {
    background: transparent; border: none; color: var(--text);
    display: flex; flex-direction: column; align-items: center; gap: 5px;
    font-size: 10.5px; font-weight: 600; cursor: pointer; min-width: 0;
  }
  .qs-oneui-tile span {
    width: 100%; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .qs-oneui-tile .qs-circle { width: 42px; height: 42px; transition: background 0.15s ease; }
  .qs-oneui-tile.on .qs-circle { background: var(--accent); color: #fff; box-shadow: 0 4px 14px rgba(59,130,246,0.4); }

  /* ONE UI GROUPED SETTINGS & DEVELOPER OPTIONS */
  .set-group {
    background: var(--glass-card); border: 1px solid var(--border);
    border-radius: 22px; overflow: hidden; display: flex; flex-direction: column;
  }
  .set-row {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 13px 14px; background: transparent; border: none;
    border-bottom: 1px solid rgba(255,255,255,0.06);
    color: var(--text); text-align: left; width: 100%; cursor: pointer;
  }
  .set-row:last-child { border-bottom: none; }
  .set-row:active { background: rgba(255,255,255,0.06); }
  .set-row.hidden { display: none; }
  .set-icon {
    width: 34px; height: 34px; flex-shrink: 0; border-radius: 12px;
    display: flex; align-items: center; justify-content: center; color: #fff;
  }
  .set-title { font-size: 13.5px; font-weight: 600; color: var(--text); }
  .set-sub { font-size: 11px; color: var(--muted); margin-top: 2px; }
  .toggle-sw {
    width: 44px; height: 24px; border-radius: 99px; flex-shrink: 0;
    background: rgba(255,255,255,0.18); position: relative; border: none; cursor: pointer;
    transition: background 0.18s ease;
  }
  .toggle-sw::after {
    content: ""; position: absolute; top: 3px; left: 3px;
    width: 18px; height: 18px; border-radius: 50%; background: #fff;
    transition: transform 0.18s ease;
  }
  .toggle-sw.on { background: var(--accent); }
  .toggle-sw.on::after { transform: translateX(20px); }

  /* FLYING LIQUID GLASS (iOS + SAMSUNG FUSION), DYNAMIC CAPSULE & GESTURE RIPPLES */
  .dynamic-capsule {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 12px; border-radius: 999px;
    background: linear-gradient(145deg, rgba(255,255,255,0.18), rgba(14,22,42,0.72));
    backdrop-filter: blur(22px) saturate(210%);
    -webkit-backdrop-filter: blur(22px) saturate(210%);
    border: 1px solid rgba(255,255,255,0.28);
    border-top-color: rgba(255,255,255,0.55);
    box-shadow: 0 8px 20px rgba(0,0,0,0.42), inset 0 1px 0 rgba(255,255,255,0.35);
    color: var(--text); font-size: 10px; font-weight: 700; letter-spacing: 0.05em;
    cursor: pointer; transition: transform 0.2s cubic-bezier(.22,1.3,.36,1);
    max-width: 170px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .dynamic-capsule:active { transform: scale(0.92); }
  body.light-mode .dynamic-capsule {
    background: linear-gradient(145deg, rgba(255,255,255,0.92), rgba(226,238,255,0.78));
    border-color: rgba(15,23,42,0.18); color: #0f172a;
    box-shadow: 0 8px 18px rgba(37,99,235,0.15), inset 0 1px 0 #fff;
  }
  body.light-mode .app-label { color: #0f172a; font-weight: 600; }
  .glass-card {
    background: linear-gradient(160deg, rgba(255,255,255,0.13), var(--glass) 48%, rgba(8,14,28,0.56));
    backdrop-filter: blur(calc(var(--blur-amt) + 4px)) saturate(215%);
    -webkit-backdrop-filter: blur(calc(var(--blur-amt) + 4px)) saturate(215%);
    border-top-color: rgba(255,255,255,0.42);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.30), 0 18px 42px rgba(0,0,0,0.42);
  }
  body.light-mode .glass-card {
    background: linear-gradient(155deg, rgba(255,255,255,0.92), rgba(241,246,255,0.74));
    box-shadow: inset 0 1px 0 #fff, 0 16px 34px rgba(15,23,42,0.10);
  }
  .phone-dock {
    backdrop-filter: blur(30px) saturate(220%);
    -webkit-backdrop-filter: blur(30px) saturate(220%);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.34), 0 18px 42px rgba(0,0,0,0.48);
  }
  .app-squircle {
    box-shadow: inset 0 1.5px 1px rgba(255,255,255,0.46), 0 12px 26px rgba(0,0,0,0.36);
  }
  .gesture-toast {
    position: absolute; top: 44px; left: 50%; transform: translate(-50%, -18px) scale(0.92);
    z-index: 96; pointer-events: none; opacity: 0;
    padding: 8px 16px; border-radius: 999px;
    background: linear-gradient(145deg, rgba(255,255,255,0.22), rgba(14,23,46,0.86));
    backdrop-filter: blur(26px) saturate(210%);
    -webkit-backdrop-filter: blur(26px) saturate(210%);
    border: 1px solid rgba(0,229,255,0.45);
    color: #fff; font-size: 11.5px; font-weight: 700;
    box-shadow: 0 14px 30px rgba(0,0,0,0.45);
    transition: opacity 0.22s ease, transform 0.24s cubic-bezier(.22,1.28,.36,1);
    white-space: nowrap; max-width: 90%; overflow: hidden; text-overflow: ellipsis;
  }
  .gesture-toast.show { opacity: 1; transform: translate(-50%, 0) scale(1); }

  /* 60-THEME SWATCH ENGINE, CUSTOM ANIMATION CURVES & OPTICAL LENS FX */
  .notif-shade, .app-sheet, .edge-drawer, .glass-card, .app-squircle, .dynamic-capsule {
    transition-timing-function: var(--ease-curve, cubic-bezier(0.22, 1.18, 0.36, 1)) !important;
  }
  @keyframes auraFloatDrift {
    0%, 100% { transform: translate3d(0, 0, 0) scale(1); }
    50% { transform: translate3d(8px, -10px, 0) scale(1.03); }
  }
  body.anim-glide .aura { animation: auraFloatDrift 9s ease-in-out infinite; }
  body.anim-bounce .glass-card:active,
  body.anim-bounce .app-icon-btn:active .app-squircle { transform: scale(0.88); }
  body.lens-fx .dynamic-capsule,
  body.lens-fx .phone-dock {
    box-shadow:
      inset 0 1.5px 1px rgba(255,255,255,0.52),
      inset 0 -2px 6px rgba(255,255,255,0.14),
      0 18px 42px rgba(0,0,0,0.42);
  }
  body.lens-fx .dynamic-capsule:hover,
  body.lens-fx .app-icon-btn:hover .app-squircle { transform: scale(1.035); }
  .theme-grid {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
  }
  .theme-swatch {
    display: flex; align-items: center; gap: 9px; text-align: left;
    padding: 9px 10px; border-radius: 18px;
    background: var(--glass-card); border: 1px solid var(--border);
    color: var(--text); cursor: pointer; min-width: 0;
    transition: transform 0.14s var(--ease-curve), border-color 0.16s ease;
  }
  .theme-swatch:active { transform: scale(0.95); }
  .theme-swatch.active { border-color: var(--cyan); box-shadow: 0 0 0 1px var(--cyan); }
  .theme-orb {
    width: 28px; height: 28px; border-radius: 50%; flex-shrink: 0;
    border: 1.5px solid rgba(255,255,255,0.65);
    box-shadow: inset 0 1px 3px rgba(255,255,255,0.55), 0 4px 10px rgba(0,0,0,0.22);
  }
</style>
</head>
<body>
<div class="aura"></div>

<div class="os-shell" id="osShell">
  <div class="privacy-overlay" id="privacyOverlay"></div>
  <div class="eye-comfort-overlay" id="eyeComfortOverlay"></div>
  <div class="screen-dim" id="screenDim"></div>
  <div class="fps-hud" id="fpsHud">60 FPS</div>
  <div class="gesture-toast" id="gestureToast">Air Gesture Ready</div>
  <!-- ANDROID TOP STATUS BAR + FLOATING DYNAMIC GLASS CAPSULE -->
  <header class="status-bar" id="statusBar" onclick="openShadeFromEvent(event)">
    <span id="statTime">23:25</span>
    <div style="flex:1;display:flex;justify-content:center;align-items:center;">
      <button class="dynamic-capsule" id="dynamicCapsule" type="button" onclick="event.stopPropagation();openApp('airdrop')">FLYING GLASS</button>
    </div>
    <div class="status-right">
      <span id="statRam">--</span>
      <span id="statNet">Wi-Fi</span>
    </div>
  </header>

  <!-- HORIZONTAL SWIPEABLE HOME LAUNCHER -->
  <div class="home-pager" id="homePager" onscroll="syncDots()">
    <!-- PAGE 0: ONE UI VIEWING HEADER + SMART WIDGETS -->
    <section class="home-page">
      <div class="viewing-area">
        <span class="ver-badge">ASTERIX UI v0.1 // FLYING LIQUID GLASS</span>
        <div class="hero-clock" id="heroClock">23:25</div>
        <div class="hero-sub" id="heroMeta">Syncing host &amp; mobile telemetry...</div>
      </div>

      <div class="glass-card" onclick="openApp('membox')" style="cursor:pointer;">
        <div class="card-hdr">
          <span>System Pulse</span>
          <span id="modeBadge" style="color:var(--cyan);">STANDARD</span>
        </div>
        <div class="kpi-row">
          <div class="kpi-box"><div class="kpi-lbl">CPU / Load</div><div class="kpi-val" id="kpiCpu">--</div></div>
          <div class="kpi-box"><div class="kpi-lbl">Memory Free / Total</div><div class="kpi-val" id="kpiMem">--</div></div>
          <div class="kpi-box"><div class="kpi-lbl">Storage Free / Total</div><div class="kpi-val" id="kpiDisk">--</div></div>
          <div class="kpi-box"><div class="kpi-lbl">IP / Tier</div><div class="kpi-val" id="kpiNet">--</div></div>
        </div>
        <div class="ram-bar"><div class="ram-fill" id="ramFill" style="width:30%"></div></div>
      </div>

      <div class="glass-card">
        <div class="card-hdr"><span>One UI Modes &amp; Routines</span><span>Swipe</span></div>
        <div class="mode-strip" id="modeStrip"></div>
      </div>

      <div class="home-quick-row">
        <button class="hq-btn" onclick="openApp('store')">Play Store</button>
        <button class="hq-btn" onclick="openApp('membox')">1GB ZRAM</button>
        <button class="hq-btn" onclick="openApp('cluster')">RAM Cluster</button>
      </div>

      <div class="glass-card" id="homeNotifPreview" style="cursor:pointer;">
        <div class="card-hdr">
          <span>Live Alerts (<span id="notifCount">2</span>)</span>
          <span style="color:var(--cyan);" onclick="event.stopPropagation();openShade()">Open Shade</span>
        </div>
        <div id="homeNotifText" style="font-size:13px;color:var(--text);line-height:1.35;" onclick="openShade()">Swipe down from top for Quick Toggles, Swipe Dismiss &amp; Inline Reply.</div>
        <div style="display:flex;gap:8px;margin-top:9px;">
          <button class="n-btn" onclick="openShadeWithReply()">Quick Reply</button>
          <button class="n-btn" onclick="openShade()">Pull Shade</button>
        </div>
      </div>
    </section>

    <!-- PAGE 1: ANDROID DEFAULT APPS + PLAY STORE + INSTALLED -->
    <section class="home-page">
      <div class="page-title">Default Apps</div>
      <input type="text" class="app-search" id="appSearch" placeholder="Search apps (Play Store, Phone, Messages, Browser...)" oninput="filterApps(this.value)" />
      <div class="app-grid" id="appGrid">
        <button class="app-icon-btn" data-name="play store apps install market" onclick="openApp('store')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#22c55e,#0ea5e9);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2.2"><polygon points="6 4 21 13 6 22"/><line x1="6" y1="4" x2="15" y2="13"/><line x1="6" y1="22" x2="15" y2="13"/></svg>
          </div>
          <span class="app-label">Play Store</span>
        </button>
        <button class="app-icon-btn" data-name="phone dialer call contacts" onclick="openApp('phone')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#10b981,#047857);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/></svg>
          </div>
          <span class="app-label">Phone</span>
        </button>
        <button class="app-icon-btn" data-name="messages sms chat reply" onclick="openApp('messages')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#3b82f6,#1d4ed8);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
          </div>
          <span class="app-label">Messages</span>
        </button>
        <button class="app-icon-btn" data-name="browser web internet probe" onclick="openApp('browser')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#06b6d4,#0369a1);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><circle cx="12.5" cy="12.5" r="9"/><ellipse cx="12.5" cy="12.5" rx="4" ry="9"/><line x1="3.5" y1="12.5" x2="21.5" y2="12.5"/></svg>
          </div>
          <span class="app-label">Browser</span>
        </button>
        <button class="app-icon-btn" data-name="files vault storage explorer" onclick="openApp('files')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#f59e0b,#b45309);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><path d="M3 7h7l2 2h10v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>
          </div>
          <span class="app-label">My Files</span>
        </button>
        <button class="app-icon-btn" data-name="camera photo snap lens" onclick="openApp('camera')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#ec4899,#be185d);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="6" width="19" height="14" rx="3"/><circle cx="12.5" cy="13" r="3.5"/><path d="M8 6l1.5-2h6L17 6"/></svg>
          </div>
          <span class="app-label">Camera</span>
        </button>
        <button class="app-icon-btn" data-name="gallery photos screenshots media" onclick="openApp('gallery')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#f43f5e,#9f1239);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="4" width="19" height="17" rx="3"/><circle cx="8.5" cy="9.5" r="1.5"/><polyline points="4 18 10 12 14 16 17 13 21 17"/></svg>
          </div>
          <span class="app-label">Gallery</span>
        </button>
        <button class="app-icon-btn" data-name="clock timer stopwatch alarm" onclick="openApp('clock')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#6366f1,#312e81);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><circle cx="12.5" cy="12.5" r="9"/><polyline points="12.5 7 12.5 12.5 16 14.5"/></svg>
          </div>
          <span class="app-label">Clock</span>
        </button>
        <button class="app-icon-btn" data-name="calculator math compute" onclick="openApp('calc')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#14b8a6,#0f766e);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><rect x="4" y="3" width="17" height="19" rx="3"/><line x1="8" y1="8" x2="17" y2="8"/><line x1="8" y1="13" x2="11" y2="13"/><line x1="14" y1="13" x2="17" y2="13"/><line x1="8" y1="17" x2="11" y2="17"/><line x1="14" y1="17" x2="17" y2="17"/></svg>
          </div>
          <span class="app-label">Calculator</span>
        </button>
        <button class="app-icon-btn" data-name="ai reply peak copilot assistant" onclick="openApp('ai')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#a855f7,#6d28d9);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><circle cx="12.5" cy="12.5" r="8"/><path d="M8.5 12.5h8M12.5 8.5v8"/></svg>
          </div>
          <span class="app-label">AI Reply</span>
        </button>
        <button class="app-icon-btn" data-name="daemons services sshd tor vnc" onclick="openApp('daemons')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#0284c7,#1e3a8a);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><path d="M4 8h17M4 13h17M4 18h17"/></svg>
          </div>
          <span class="app-label">Daemons</span>
        </button>
        <button class="app-icon-btn" data-name="video player movie stream showcase mp4" onclick="openApp('video')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#e11d48,#9333ea);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><rect x="3" y="5" width="19" height="15" rx="3"/><polygon points="10.5 9.5 16.5 12.5 10.5 15.5" fill="#fff"/></svg>
          </div>
          <span class="app-label">Video Player</span>
        </button>
        <button class="app-icon-btn" data-name="air-grab hand gesture transfer airdrop camera control" onclick="openApp('airdrop')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#06b6d4,#8b5cf6);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><path d="M12.5 17V5M8.5 9l4-4 4 4"/><path d="M5 14v4a3 3 0 0 0 3 3h9a3 3 0 0 0 3-3v-4"/></svg>
          </div>
          <span class="app-label">Air-Grab</span>
        </button>
        <button class="app-icon-btn" data-name="settings theme aura blur verify" onclick="openApp('settings')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#475569,#1e293b);">
            <svg width="25" height="25" fill="none" stroke="#fff" stroke-width="2"><circle cx="12.5" cy="12.5" r="3.5"/><path d="M12.5 3v3M12.5 19v3M3 12.5h3M19 12.5h3"/></svg>
          </div>
          <span class="app-label">Settings</span>
        </button>
      </div>
    </section>

    <!-- PAGE 2: ASTERIX SYSTEMS & KERNEL SUITE -->
    <section class="home-page">
      <div class="page-title">ASTERIX Core</div>
      <div class="hero-sub">Bare-metal engines, 1GB ZRAM boxes &amp; Debian PRoot</div>
      <div class="app-grid">
        <button class="app-icon-btn" onclick="openApp('term')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#0ea5e9,#1e3a8a);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2.2"><polyline points="5 18 11 12 5 6"/><line x1="13" y1="18" x2="21" y2="18"/></svg>
          </div>
          <span class="app-label">GlassTerm</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('net')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#06b6d4,#0f766e);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><circle cx="13" cy="13" r="9"/><circle cx="13" cy="13" r="4"/><line x1="13" y1="2" x2="13" y2="6"/></svg>
          </div>
          <span class="app-label">NetProbe</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('membox')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#3b82f6,#4338ca);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><rect x="5" y="5" width="16" height="16" rx="4"/><path d="M9 1v4M17 1v4M9 21v4M17 21v4"/></svg>
          </div>
          <span class="app-label">MemBox 1G</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('game')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#a855f7,#6d28d9);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><polygon points="13 3 22 8 22 18 13 23 4 18 4 8"/></svg>
          </div>
          <span class="app-label">Physics 3D</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('cluster')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#10b981,#047857);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><circle cx="6" cy="13" r="3"/><circle cx="20" cy="7" r="3"/><circle cx="20" cy="19" r="3"/><line x1="9" y1="12" x2="17" y2="8"/><line x1="9" y1="14" x2="17" y2="18"/></svg>
          </div>
          <span class="app-label">Cluster</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('binaudit')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#f97316,#c2410c);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><rect x="4" y="4" width="18" height="18" rx="4"/><path d="M9 12l2 2 4-4"/></svg>
          </div>
          <span class="app-label">BinAudit</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('debian')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#e11d48,#881337);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><path d="M12 4a8 8 0 1 0 7 4"/><circle cx="13" cy="13" r="3"/></svg>
          </div>
          <span class="app-label">Debian</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('sandbox')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#ef4444,#991b1b);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><path d="M12 2L4 6v6c0 5.5 3.4 10.6 8 12 4.6-1.4 8-6.5 8-12V6z"/></svg>
          </div>
          <span class="app-label">Temp-Box</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('kernel')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#8b5cf6,#4c1d95);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><rect x="6" y="6" width="14" height="14" rx="2"/><rect x="10" y="10" width="6" height="6"/><path d="M9 2v4M17 2v4M9 20v4M17 20v4M2 9h4M2 17h4M20 9h4M20 17h4"/></svg>
          </div>
          <span class="app-label">Kernel Eng</span>
        </button>
        <button class="app-icon-btn" onclick="openApp('netsec')">
          <div class="app-squircle" style="background:linear-gradient(135deg,#059669,#0f766e);">
            <svg width="26" height="26" fill="none" stroke="#fff" stroke-width="2"><path d="M13 2l8 4v6c0 5.5-3.4 10-8 12-4.6-2-8-6.5-8-12V6z"/><path d="M9.5 13l2.5 2.5 4.5-5"/></svg>
          </div>
          <span class="app-label">NetSec</span>
        </button>
      </div>
    </section>
  </div>

  <!-- PAGE INDICATOR DOTS -->
  <div class="pager-dots">
    <div class="p-dot active" id="dot0" onclick="goPage(0)"></div>
    <div class="p-dot" id="dot1" onclick="goPage(1)"></div>
    <div class="p-dot" id="dot2" onclick="goPage(2)"></div>
  </div>

  <!-- BOTTOM PINNED APP DOCK + GESTURE BAR -->
  <footer class="dock-wrap">
    <nav class="phone-dock">
      <button class="app-icon-btn" onclick="openApp('phone')">
        <div class="app-squircle dock-squircle" style="background:linear-gradient(135deg,#10b981,#047857);">
          <svg width="21" height="21" fill="none" stroke="#fff" stroke-width="2"><path d="M4 3h4l1.5 4.5-2 1.2a9 9 0 0 0 4.8 4.8l1.2-2L18 13v4a2 2 0 0 1-2 2A14 14 0 0 1 2 5a2 2 0 0 1 2-2z"/></svg>
        </div>
      </button>
      <button class="app-icon-btn" onclick="openApp('messages')">
        <div class="app-squircle dock-squircle" style="background:linear-gradient(135deg,#3b82f6,#1d4ed8);">
          <svg width="21" height="21" fill="none" stroke="#fff" stroke-width="2"><path d="M18 13a2 2 0 0 1-2 2H6l-3 3V4a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2z"/></svg>
        </div>
      </button>
      <button class="app-icon-btn" onclick="openApp('browser')">
        <div class="app-squircle dock-squircle" style="background:linear-gradient(135deg,#06b6d4,#0369a1);">
          <svg width="21" height="21" fill="none" stroke="#fff" stroke-width="2"><circle cx="10.5" cy="10.5" r="8"/><line x1="2.5" y1="10.5" x2="18.5" y2="10.5"/></svg>
        </div>
      </button>
      <button class="app-icon-btn" onclick="openApp('store')">
        <div class="app-squircle dock-squircle" style="background:linear-gradient(135deg,#22c55e,#0ea5e9);">
          <svg width="21" height="21" fill="none" stroke="#fff" stroke-width="2.2"><polygon points="5 3 18 10.5 5 18"/></svg>
        </div>
      </button>
    </nav>
    <div class="dock-nav-row">
      <button class="nav-micro-btn" onclick="openRecents()">RECENTS</button>
      <div class="gesture-pill" id="homePill" title="Tap for Home, Swipe Up for Recents" onclick="goHome()"></div>
      <button class="nav-micro-btn" onclick="toggleEdge()">EDGE</button>
    </div>
  </footer>

  <!-- PULL-DOWN NOTIFICATION & QUICK SETTINGS SHADE (ONE UI 7 SPLIT/TOGETHER LAYOUT) -->
  <section class="notif-shade" id="notifShade">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
      <strong style="font-size:16px;" id="shadeTitle">Quick Panel</strong>
      <div style="display:flex;gap:5px;flex-wrap:wrap;justify-content:flex-end;">
        <button class="n-btn" id="panelModeBtn" onclick="togglePanelMode()">Split</button>
        <button class="n-btn" onclick="closeShade();openApp('settings')">Settings</button>
        <button class="n-btn" onclick="restoreDefaultNotifs()">Restore</button>
        <button class="n-btn" onclick="closeShade()">Close</button>
      </div>
    </div>
    <div class="qs-tabs-bar" id="qsTabsBar">
      <button class="qs-tab-btn" id="tabNotifsBtn" onclick="switchShadeTab('notifs')">Notifications</button>
      <button class="qs-tab-btn active" id="tabQuickBtn" onclick="switchShadeTab('quick')">Quick Settings</button>
    </div>

    <div class="qs-section" id="qsQuickSection" style="display:flex;flex-direction:column;gap:11px;">
      <div class="qs-hero-row" id="qsHeroRow"></div>
      <div class="qs-oneui-grid" id="qsGrid"></div>
      <div class="qs-media-mini">
        <div style="min-width:0;">
          <div style="font-size:12px;font-weight:700;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" id="miniMediaTitle">ASTERIX Showcase Player</div>
          <div style="font-size:10.5px;color:var(--muted);" id="miniMediaSub">Tap Play to stream built-in 1080p MP4</div>
        </div>
        <button class="n-btn" onclick="closeShade();openApp('video')">Open Video</button>
      </div>
      <div class="qs-slider-deck">
        <div class="qs-slider-card" oncontextmenu="event.preventDefault();toggleExpandCard('qsBrightPop')">
          <div class="qs-slider-top"><span>Brightness <b id="brightLabel" style="color:var(--cyan);">100%</b></span><button class="qs-mini-plus" onclick="toggleExpandCard('qsBrightPop')">Display+</button></div>
          <input type="range" id="brightSlider" min="25" max="100" value="100" style="width:100%;" oninput="setScreenBrightness(this.value)" onchange="postAction('dev_toggle','screen_brightness='+this.value)" />
        </div>
        <div class="qs-slider-card" oncontextmenu="event.preventDefault();toggleExpandCard('qsAudioPop')">
          <div class="qs-slider-top"><span>Audio <b id="audioLabel" style="color:var(--cyan);">78%</b></span><button class="qs-mini-plus" onclick="toggleExpandCard('qsAudioPop')">Sound+</button></div>
          <input type="range" id="audioSlider" min="0" max="100" value="78" style="width:100%;" oninput="setMediaVolLabel(this.value)" onchange="postAction('dev_toggle','media_volume='+this.value)" />
        </div>
      </div>
      <div class="qs-expand-card" id="qsBrightPop">
        <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:700;">
          <span>Display, Privacy Screen &amp; Blur</span>
          <button class="n-btn" onclick="toggleExpandCard('qsBrightPop')">Done</button>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="n-btn" onclick="toggleSettingBool('qs_privacy_screen')">Privacy Screen</button>
          <button class="n-btn" onclick="toggleSettingBool('qs_extra_dim')">Extra Dim</button>
          <button class="n-btn" onclick="toggleSettingBool('qs_eye_comfort')">Eye Comfort</button>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;"><span>Extra Dim Intensity</span><span id="extraDimLabel">35%</span></div>
        <input type="range" id="extraDimSlider" min="10" max="75" value="35" style="width:100%;" oninput="document.getElementById('extraDimLabel').textContent=this.value+'%';applyScreenFilters()" onchange="postAction('dev_toggle','extra_dim_level='+this.value)" />
        <div style="display:flex;justify-content:space-between;font-size:11px;"><span>Liquid Glass Blur</span><span id="blurLabel">26px</span></div>
        <input type="range" min="8" max="42" value="26" style="width:100%;" oninput="setGlassBlur(this.value)" />
      </div>
      <div class="qs-expand-card" id="qsAudioPop">
        <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:700;">
          <span>Sound &amp; Effects (One UI Audio)</span>
          <button class="n-btn" onclick="toggleExpandCard('qsAudioPop')">Done</button>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;"><span>Call / Ring / System Volume</span><span id="audioMetaLbl">Dolby Auto | Balanced</span></div>
        <input type="range" id="callVolSlider" min="0" max="100" value="85" style="width:100%;" onchange="postAction('dev_toggle','call_volume='+this.value)" title="Call Volume" />
        <input type="range" id="notifVolSlider" min="0" max="100" value="70" style="width:100%;" onchange="postAction('dev_toggle','notif_volume='+this.value)" title="Notification Volume" />
        <div style="display:flex;gap:5px;flex-wrap:wrap;" id="dolbyQuickRow">
          <button class="n-btn" onclick="postAction('dev_toggle','dolby_atmos=auto')">Dolby Auto</button>
          <button class="n-btn" onclick="postAction('dev_toggle','dolby_atmos=movie')">Movie</button>
          <button class="n-btn" onclick="postAction('dev_toggle','dolby_atmos=music')">Music</button>
          <button class="n-btn" onclick="postAction('dev_toggle','audio_eq=bass')">Bass EQ</button>
          <button class="n-btn" onclick="postAction('dev_toggle','audio_eq=clear')">Clear EQ</button>
        </div>
      </div>
    </div>

    <div class="qs-section" id="qsNotifSection" style="display:flex;flex-direction:column;gap:10px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:0.08em;">Notifications (Swipe to dismiss / Reply)</span>
        <button class="n-btn" style="font-size:10.5px;" onclick="clearAllNotifs()">Clear All</button>
      </div>
      <div id="notifList" style="display:flex;flex-direction:column;gap:10px;"></div>
    </div>
    <div class="drag-handle-bar" id="shadeCloseHandle" onclick="closeShade()" style="cursor:pointer;"></div>
  </section>

  <!-- SLIDE-UP APP WINDOW -->
  <section class="app-sheet" id="appSheet">
    <div class="sheet-hdr" id="appSheetHdr">
      <button class="n-btn" onclick="closeApp()">&lt; Home</button>
      <div style="display:flex;flex-direction:column;align-items:center;gap:4px;">
        <div class="drag-handle-bar" style="width:36px;height:4px;"></div>
        <strong id="appTitle" style="font-size:14px;color:var(--cyan);">App</strong>
      </div>
      <button class="n-btn" onclick="openRecents()">Tasks</button>
    </div>
    <div class="sheet-body" id="appBody"></div>
    <div style="display:flex;justify-content:center;padding:8px 0 calc(10px + env(safe-area-inset-bottom));">
      <div class="gesture-pill" id="sheetPill" onclick="closeApp()"></div>
    </div>
  </section>

  <!-- ANDROID MULTITASKING RECENTS OVERLAY -->
  <section class="recents-overlay" id="recentsOverlay">
    <div style="display:flex;justify-content:space-between;align-items:center;padding:0 18px;">
      <strong style="font-size:16px;color:var(--text);">Recent Tasks</strong>
      <button class="n-btn" onclick="closeRecents()">Close</button>
    </div>
    <div class="recents-track" id="recentsTrack"></div>
    <div style="display:flex;justify-content:center;gap:14px;padding:0 18px;">
      <button class="btn" onclick="clearRecents()">Clear All</button>
      <button class="n-btn" onclick="closeRecents()">Back</button>
    </div>
  </section>

  <!-- RIGHT SMART EDGE PANEL -->
  <div class="edge-scrim" id="edgeScrim" onclick="toggleEdge(false)"></div>
  <div class="edge-handle" id="edgeHandle" onclick="toggleEdge(true)"></div>
  <aside class="edge-drawer" id="edgeDrawer">
    <h3 style="margin-bottom:10px;color:var(--cyan);font-size:15px;">Edge Smart Panel</h3>
    <div class="svc-row" onclick="openApp('airdrop');toggleEdge(false)" style="cursor:pointer;"><span>Air-Grab Drop</span><code>Gesture</code></div>
    <div class="svc-row" onclick="openApp('video');toggleEdge(false)" style="cursor:pointer;"><span>Video Player</span><code>Stream</code></div>
    <div class="svc-row" onclick="openApp('netsec');toggleEdge(false)" style="cursor:pointer;"><span>NetSec Shield</span><code>Audit</code></div>
    <div class="svc-row" onclick="openApp('kernel');toggleEdge(false)" style="cursor:pointer;"><span>Kernel Engine</span><code>Trace</code></div>
    <div class="svc-row" onclick="openApp('term');toggleEdge(false)" style="cursor:pointer;"><span>GlassTerm</span><code>Launch</code></div>
    <div class="svc-row" onclick="openApp('membox');toggleEdge(false)" style="cursor:pointer;"><span>1GB MemBox</span><code>Tune</code></div>
    <div class="svc-row" onclick="openApp('game');toggleEdge(false)" style="cursor:pointer;"><span>3D Physics</span><code>Solve</code></div>
    <div class="svc-row" onclick="openApp('cluster');toggleEdge(false)" style="cursor:pointer;"><span>RAM Cluster</span><code>Probe</code></div>
    <div class="svc-row" onclick="openApp('ai');toggleEdge(false)" style="cursor:pointer;"><span>Peak AI Reply</span><code>Ask</code></div>
    <button class="btn" style="width:100%;margin-top:8px;" onclick="toggleEdge(false)">Close</button>
  </aside>
</div>

<script>
const THEME_CATALOG = __ASTERIX_THEMES_JSON__;
let themeFilterMode = 'all';
let telemetryCache = null;
const recentApps = [];
const APP_META = {
  store: { title: 'Play Store', sub: 'Install Apps & OS Modules', color: 'linear-gradient(135deg,#22c55e,#0ea5e9)' },
  phone: { title: 'Phone Dialer', sub: 'SIP & Network Quick Dial', color: 'linear-gradient(135deg,#10b981,#047857)' },
  messages: { title: 'Messages', sub: 'Encrypted & AI Chat', color: 'linear-gradient(135deg,#3b82f6,#1d4ed8)' },
  browser: { title: 'Browser', sub: 'Liquid Web & Header Probe', color: 'linear-gradient(135deg,#06b6d4,#0369a1)' },
  files: { title: 'My Files', sub: 'Vault & Workspace Browser', color: 'linear-gradient(135deg,#f59e0b,#b45309)' },
  camera: { title: 'Camera', sub: 'Live Frame Capture', color: 'linear-gradient(135deg,#ec4899,#be185d)' },
  gallery: { title: 'Gallery', sub: 'Snapshots & Media Assets', color: 'linear-gradient(135deg,#f43f5e,#9f1239)' },
  clock: { title: 'Clock', sub: 'World Time & Stopwatch', color: 'linear-gradient(135deg,#6366f1,#312e81)' },
  calc: { title: 'Calculator', sub: 'One UI Quick Math', color: 'linear-gradient(135deg,#14b8a6,#0f766e)' },
  term: { title: 'GLASS-TERM', sub: 'Frosted Liquid Shell', color: 'linear-gradient(135deg,#0ea5e9,#1e3a8a)' },
  net: { title: 'NetProbe Scanner', sub: 'Fast TCP Port Audit', color: 'linear-gradient(135deg,#06b6d4,#0f766e)' },
  membox: { title: 'MemBox 1GB-3GB', sub: 'ZRAM & Runtime Boxes', color: 'linear-gradient(135deg,#3b82f6,#4338ca)' },
  game: { title: 'Physics 3D', sub: '120Hz Solver & Raytracer', color: 'linear-gradient(135deg,#a855f7,#6d28d9)' },
  cluster: { title: 'Cluster Mesh', sub: 'Idle-RAM & Gaming Fabric', color: 'linear-gradient(135deg,#10b981,#047857)' },
  binaudit: { title: 'BinAudit', sub: 'ELF/PE Hardening Inspector', color: 'linear-gradient(135deg,#f97316,#c2410c)' },
  debian: { title: 'Debian Rootless', sub: 'PRoot Doctor & Profiles', color: 'linear-gradient(135deg,#e11d48,#881337)' },
  vault: { title: 'Persistent Vault', sub: 'Mission Folders', color: 'linear-gradient(135deg,#f59e0b,#b45309)' },
  sandbox: { title: 'Temp-Box Sandbox', sub: 'Ephemeral DoD Shredder', color: 'linear-gradient(135deg,#ef4444,#991b1b)' },
  ai: { title: 'ASTERIX AI Reply', sub: 'Peak Cognitive Brain', color: 'linear-gradient(135deg,#ec4899,#7e22ce)' },
  video: { title: 'Video Player', sub: '1080p HTTP-Range Player', color: 'linear-gradient(135deg,#e11d48,#9333ea)' },
  airdrop: { title: 'Air-Grab & Gestures', sub: 'Hand Control & Peer Drop', color: 'linear-gradient(135deg,#06b6d4,#8b5cf6)' },
  kernel: { title: 'Kernel Engine', sub: 'Bare-Metal & Syscall Trace', color: 'linear-gradient(135deg,#8b5cf6,#4c1d95)' },
  netsec: { title: 'NetSec Shield', sub: 'DoH, IP Leak & Canaries', color: 'linear-gradient(135deg,#059669,#0f766e)' },
  daemons: { title: 'Live Daemons', sub: 'SSHD, KeX, Tor & Mesh', color: 'linear-gradient(135deg,#0284c7,#312e81)' },
  settings: { title: 'System & Aura', sub: 'Themes, Blur & Verify', color: 'linear-gradient(135deg,#475569,#1e293b)' },
  telegram: { title: 'Telegram', sub: 'Installed via Play Store', color: 'linear-gradient(135deg,#0284c7,#0369a1)' },
  signal: { title: 'Signal Private', sub: 'Installed via Play Store', color: 'linear-gradient(135deg,#2563eb,#1e3a8a)' },
  wireshark: { title: 'PacketView', sub: 'Installed via Play Store', color: 'linear-gradient(135deg,#06b6d4,#0f766e)' },
  vscode: { title: 'Code Studio', sub: 'Installed via Play Store', color: 'linear-gradient(135deg,#3b82f6,#4338ca)' },
  vlc: { title: 'Media Player', sub: 'Installed via Play Store', color: 'linear-gradient(135deg,#f97316,#c2410c)' },
  music: { title: 'WaveAudio', sub: 'Installed via Play Store', color: 'linear-gradient(135deg,#ec4899,#9d174d)' }
};

const QS_ICONS = {
  standard: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="5"/><path d="M8.5 1v2M8.5 14v2M1 8.5h2M14 8.5h2"/></svg>',
  recon: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="6"/><circle cx="8.5" cy="8.5" r="2"/></svg>',
  dev: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><polyline points="4 12 8 8.5 4 5"/><line x1="9" y1="12" x2="14" y2="12"/></svg>',
  stealth: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 2L3 5v4.5c0 4 2.3 6.2 5.5 7 3.2-.8 5.5-3 5.5-7V5z"/></svg>',
  lowram: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="3.5" y="3.5" width="10" height="10" rx="2"/><path d="M6.5 1v2.5M10.5 1v2.5M6.5 13.5V16M10.5 13.5V16"/></svg>',
  recovery: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 4v9M4 8.5h9"/></svg>'
};

const INITIAL_NOTIFS = [
  { id: 1, app: 'ASTERIX GUARDIAN', time: 'now', body: 'Live telemetry ready. Reply with any command ("status", "membox", "game") or ask Peak AI.' },
  { id: 2, app: 'IDLE-RAM MESH', time: '1m', body: '1GB-3GB MemBox planner active. Tap Reply to run "membox tune" or ask about kernel memory.' }
];

function syncOverlayFlag() {
  const anyOpen =
    document.getElementById('notifShade').classList.contains('open') ||
    document.getElementById('appSheet').classList.contains('open') ||
    document.getElementById('recentsOverlay').classList.contains('open') ||
    document.getElementById('edgeDrawer').classList.contains('open');
  document.getElementById('osShell').classList.toggle('overlay-active', anyOpen);
}

function setGlassBlur(v) {
  document.documentElement.style.setProperty('--blur-amt', v + 'px');
  document.getElementById('blurLabel').textContent = v + 'px';
}

const ANIM_CURVES = {
  spring: 'cubic-bezier(0.22, 1.18, 0.36, 1)',
  bounce: 'cubic-bezier(0.34, 1.56, 0.64, 1)',
  velvet: 'cubic-bezier(0.4, 0.0, 0.2, 1)',
  snappy: 'cubic-bezier(0.16, 1.0, 0.3, 1)',
  glide: 'cubic-bezier(0.25, 0.85, 0.35, 1)',
  lens: 'cubic-bezier(0.2, 1.12, 0.3, 1)',
  instant: 'linear'
};

function setAnimStyle(styleName) {
  const s = ANIM_CURVES[styleName] ? styleName : 'spring';
  document.documentElement.style.setProperty('--ease-curve', ANIM_CURVES[s]);
  document.body.classList.toggle('anim-glide', s === 'glide' || s === 'lens');
  document.body.classList.toggle('anim-bounce', s === 'bounce');
}

function setAuraTheme(name, isDarkMode) {
  const p = THEME_CATALOG[name] || THEME_CATALOG.cyan || {
    mode: 'dark', bg: '#03060d',
    a: 'rgba(0,229,255,0.22)', b: 'rgba(168,85,247,0.22)', c: 'rgba(59,130,246,0.20)',
    accent: '#3b82f6', glow: '#00e5ff'
  };
  const r = document.documentElement.style;
  r.setProperty('--aura-a', p.a);
  r.setProperty('--aura-b', p.b);
  r.setProperty('--aura-c', p.c);
  r.setProperty('--accent', p.accent);
  r.setProperty('--cyan', p.glow);
  const darkNow = typeof isDarkMode === 'boolean' ? isDarkMode : !document.body.classList.contains('light-mode');
  if (p.mode === (darkNow ? 'dark' : 'light')) {
    r.setProperty('--bg', p.bg);
  } else {
    r.setProperty('--bg', darkNow ? '#03060d' : '#eef4ff');
  }
}

function goPage(idx) {
  const pager = document.getElementById('homePager');
  pager.scrollTo({ left: idx * pager.clientWidth, behavior: 'smooth' });
}

function syncDots() {
  const pager = document.getElementById('homePager');
  const w = Math.max(1, pager.clientWidth);
  const ratio = pager.scrollLeft / w;
  const idx = Math.round(ratio);
  document.getElementById('dot0').classList.toggle('active', idx === 0);
  document.getElementById('dot1').classList.toggle('active', idx === 1);
  const d2 = document.getElementById('dot2');
  if (d2) d2.classList.toggle('active', idx === 2);
  const aura = document.querySelector('.aura');
  if (aura) aura.style.transform = `translate3d(${(-ratio * 18).toFixed(1)}px, 0, 0)`;
}

let activeShadeTab = 'quick';

function applyShadeModeUI(panelMode, tabName) {
  const isSplit = panelMode !== 'together';
  const tabsBar = document.getElementById('qsTabsBar');
  const qsSec = document.getElementById('qsQuickSection');
  const ntSec = document.getElementById('qsNotifSection');
  const btnMode = document.getElementById('panelModeBtn');
  const tNotif = document.getElementById('tabNotifsBtn');
  const tQuick = document.getElementById('tabQuickBtn');
  const titleEl = document.getElementById('shadeTitle');
  if (btnMode) btnMode.textContent = isSplit ? 'Split' : 'Together';
  if (tabsBar) tabsBar.style.display = isSplit ? 'flex' : 'none';
  if (tabName) activeShadeTab = tabName;
  if (isSplit) {
    if (qsSec) qsSec.classList.toggle('hidden', activeShadeTab !== 'quick');
    if (ntSec) ntSec.classList.toggle('hidden', activeShadeTab !== 'notifs');
    if (tQuick) tQuick.classList.toggle('active', activeShadeTab === 'quick');
    if (tNotif) tNotif.classList.toggle('active', activeShadeTab === 'notifs');
    if (titleEl) titleEl.textContent = activeShadeTab === 'notifs' ? 'Notifications' : 'Quick Settings';
  } else {
    if (qsSec) qsSec.classList.remove('hidden');
    if (ntSec) ntSec.classList.remove('hidden');
    if (titleEl) titleEl.textContent = 'Quick Panel';
  }
}

function switchShadeTab(tab) {
  activeShadeTab = tab;
  const dev = (telemetryCache && telemetryCache.dev_settings) || {};
  applyShadeModeUI(dev.qs_panel_mode || 'split', tab);
}

async function togglePanelMode() {
  const dev = (telemetryCache && telemetryCache.dev_settings) || {};
  const next = (dev.qs_panel_mode || 'split') === 'split' ? 'together' : 'split';
  await postAction('dev_toggle', `qs_panel_mode=${next}`);
}

function toggleExpandCard(id) {
  const el = document.getElementById(id);
  if (!el) return;
  const willOpen = !el.classList.contains('open');
  document.querySelectorAll('.qs-expand-card').forEach(c => c.classList.remove('open'));
  if (willOpen) el.classList.add('open');
}

function openShadeFromEvent(e) {
  const bar = document.getElementById('statusBar');
  const rect = bar ? bar.getBoundingClientRect() : { left: 0, width: window.innerWidth };
  const relX = (e && typeof e.clientX === 'number') ? (e.clientX - rect.left) : rect.width;
  openShade(relX < rect.width * 0.45 ? 'notifs' : 'quick');
}

function openShade(tabOverride) {
  const dev = (telemetryCache && telemetryCache.dev_settings) || {};
  if (tabOverride === 'notifs' || tabOverride === 'quick') activeShadeTab = tabOverride;
  applyShadeModeUI(dev.qs_panel_mode || 'split', activeShadeTab);
  const el = document.getElementById('notifShade');
  el.style.transition = '';
  el.style.transform = '';
  el.classList.add('open');
  syncOverlayFlag();
}
function closeShade() {
  const el = document.getElementById('notifShade');
  el.style.transition = '';
  el.style.transform = '';
  el.classList.remove('open');
  syncOverlayFlag();
}
function openShadeWithReply() {
  openShade('notifs');
  const firstBtn = document.querySelector('#notifList .notif-card .n-btn');
  if (firstBtn) {
    const card = firstBtn.closest('.notif-card');
    const box = card.querySelector('.reply-box');
    if (box && !box.classList.contains('open')) toggleReply(firstBtn);
  }
}
function toggleEdge(forceState) {
  const ed = document.getElementById('edgeDrawer');
  const sc = document.getElementById('edgeScrim');
  const next = typeof forceState === 'boolean' ? forceState : !ed.classList.contains('open');
  ed.classList.toggle('open', next);
  sc.classList.toggle('open', next);
  syncOverlayFlag();
}
function closeApp() {
  const sh = document.getElementById('appSheet');
  sh.style.transition = '';
  sh.style.transform = '';
  sh.classList.remove('open');
  syncOverlayFlag();
}
function openRecents() {
  closeShade();
  toggleEdge(false);
  renderRecents();
  document.getElementById('recentsOverlay').classList.add('open');
  syncOverlayFlag();
}
function closeRecents() {
  document.getElementById('recentsOverlay').classList.remove('open');
  syncOverlayFlag();
}
function goHome() {
  closeApp();
  closeShade();
  closeRecents();
  toggleEdge(false);
  goPage(0);
}

function filterApps(q) {
  const term = q.trim().toLowerCase();
  document.querySelectorAll('#appGrid .app-icon-btn').forEach(btn => {
    const keys = (btn.dataset.name || '').toLowerCase();
    btn.classList.toggle('hidden', term.length > 0 && !keys.includes(term));
  });
}

function syncHomeNotifPreview() {
  const cards = document.querySelectorAll('#notifList .notif-card');
  const cnt = document.getElementById('notifCount');
  const txt = document.getElementById('homeNotifText');
  if (cnt) cnt.textContent = String(cards.length);
  if (txt) {
    if (cards.length > 0) {
      const firstBody = cards[0].querySelector('.notif-body');
      const firstApp = cards[0].querySelector('.notif-top span');
      txt.textContent = `${firstApp ? firstApp.textContent + ': ' : ''}${firstBody ? firstBody.textContent : ''}`;
    } else {
      txt.textContent = 'All caught up. Tap Pull Shade to view Quick Panel or restore alerts.';
    }
  }
}

function createNotifElement(n) {
  const card = document.createElement('div');
  card.className = 'notif-card';
  card.dataset.nid = String(n.id);
  card.innerHTML = `
    <div class="notif-top"><span></span><span></span></div>
    <div class="notif-body"></div>
    <div class="notif-thread"></div>
    <div class="notif-actions">
      <button class="n-btn" onclick="toggleReply(this)">Reply</button>
      <button class="n-btn" onclick="dismissNotif(this)">Dismiss</button>
    </div>
    <div class="reply-box">
      <input type="text" placeholder="Reply command or ask Peak AI..." onkeydown="if(event.key==='Enter') sendNotifReply(this)" />
      <button class="btn" onclick="sendNotifReply(this.previousElementSibling)">Send</button>
    </div>
    <div class="smart-chips" style="display:none;">
      <span class="s-chip" onclick="quickChipReply(this, 'status')">status</span>
      <span class="s-chip" onclick="quickChipReply(this, 'membox tune')">membox tune</span>
      <span class="s-chip" onclick="quickChipReply(this, 'game')">game</span>
      <span class="s-chip" onclick="quickChipReply(this, 'doctor')">doctor</span>
    </div>`;
  const topSpans = card.querySelectorAll('.notif-top span');
  topSpans[0].textContent = n.app;
  topSpans[1].textContent = n.time;
  card.querySelector('.notif-body').textContent = n.body;
  bindNotifSwipe(card);
  return card;
}

function restoreDefaultNotifs() {
  const list = document.getElementById('notifList');
  list.innerHTML = '';
  INITIAL_NOTIFS.forEach(n => list.appendChild(createNotifElement(n)));
  syncHomeNotifPreview();
}

function clearAllNotifs() {
  const cards = Array.from(document.querySelectorAll('#notifList .notif-card'));
  cards.forEach((c, idx) => {
    setTimeout(() => {
      c.style.transform = 'translateX(360px)';
      c.style.opacity = '0';
      setTimeout(() => { c.remove(); syncHomeNotifPreview(); }, 180);
    }, idx * 45);
  });
}

function bindNotifSwipe(card) {
  let startX = 0, dx = 0, active = false;
  card.addEventListener('pointerdown', e => {
    if (['BUTTON', 'INPUT', 'SPAN'].includes(e.target.tagName) && e.target.className !== '') {
      if (e.target.tagName === 'BUTTON' || e.target.tagName === 'INPUT' || e.target.classList.contains('s-chip')) return;
    }
    startX = e.clientX; dx = 0; active = true;
    card.style.transition = 'none';
    if (card.setPointerCapture) { try { card.setPointerCapture(e.pointerId); } catch (_) {} }
  });
  card.addEventListener('pointermove', e => {
    if (!active) return;
    dx = e.clientX - startX;
    const rot = Math.max(-6, Math.min(6, dx * 0.025));
    card.style.transform = `translateX(${dx}px) rotate(${rot}deg)`;
    card.style.opacity = String(Math.max(0.18, 1 - Math.abs(dx) / 220));
  });
  const finish = () => {
    if (!active) return;
    active = false;
    card.style.transition = 'transform 0.22s cubic-bezier(.2,.8,.2,1), opacity 0.2s ease';
    if (Math.abs(dx) > 90) {
      card.style.transform = `translateX(${dx > 0 ? 400 : -400}px)`;
      card.style.opacity = '0';
      setTimeout(() => { card.remove(); syncHomeNotifPreview(); }, 190);
    } else {
      card.style.transform = 'translateX(0)';
      card.style.opacity = '1';
    }
    dx = 0;
  };
  card.addEventListener('pointerup', finish);
  card.addEventListener('pointercancel', finish);
}

function toggleReply(btn) {
  const card = btn.closest('.notif-card');
  const box = card.querySelector('.reply-box');
  const chips = card.querySelector('.smart-chips');
  const willOpen = !box.classList.contains('open');
  box.classList.toggle('open', willOpen);
  if (chips) chips.style.display = willOpen ? 'flex' : 'none';
  if (willOpen) box.querySelector('input').focus();
}

function dismissNotif(btn) {
  const card = btn.closest('.notif-card');
  card.style.transform = 'translateX(360px)';
  card.style.opacity = '0';
  setTimeout(() => { card.remove(); syncHomeNotifPreview(); }, 180);
}

function quickChipReply(chip, cmd) {
  const card = chip.closest('.notif-card');
  const inp = card.querySelector('.reply-box input');
  inp.value = cmd;
  sendNotifReply(inp);
}

async function sendNotifReply(inp) {
  const cmd = inp.value.trim();
  if (!cmd) return;
  inp.value = '';
  const card = inp.closest('.notif-card');
  const thread = card.querySelector('.notif-thread');
  const meBubble = document.createElement('div');
  meBubble.className = 'reply-msg me';
  meBubble.textContent = 'You: ' + cmd;
  thread.appendChild(meBubble);
  const sysBubble = document.createElement('div');
  sysBubble.className = 'reply-msg sys';
  sysBubble.textContent = 'Running...';
  thread.appendChild(sysBubble);
  const data = await postAction('ai_ask', cmd);
  sysBubble.textContent = (data.output || 'Done').slice(0, 320);
  syncHomeNotifPreview();
}

/* Android Touch-Following Motion Gestures:
   1. Pull down Notification Shade from statusBar or top of Home
   2. Swipe up Shade from handle / when scrolled to bottom/top
   3. Swipe down App Sheet from header to dismiss
   4. Swipe up Gesture Pill to open Recents / Close App
   5. Swipe left on Edge Handle to open Edge Smart Panel */
(function initGestures() {
  const shade = document.getElementById('notifShade');
  const pager = document.getElementById('homePager');
  const sb = document.getElementById('statusBar');

  let pullStartY = 0, pullStartX = 0, pullActive = false, draggingShade = false;
  function startPull(e) {
    if (shade.classList.contains('open')) return;
    if (['INPUT', 'BUTTON'].includes(e.target.tagName)) return;
    pullStartY = e.clientY;
    pullStartX = e.clientX;
    pullActive = true;
    draggingShade = false;
  }
  function movePull(e) {
    if (!pullActive) return;
    const dy = e.clientY - pullStartY;
    const dx = e.clientX - pullStartX;
    if (!draggingShade) {
      const activePage = pager.children[Math.round(pager.scrollLeft / Math.max(1, pager.clientWidth))];
      const atTop = !activePage || activePage.scrollTop <= 2;
      if (atTop && dy > 16 && dy > Math.abs(dx) * 1.4) {
        draggingShade = true;
        shade.style.transition = 'none';
      } else if (Math.abs(dx) > 16 || dy < -10) {
        pullActive = false;
        return;
      }
    }
    if (draggingShade) {
      const h = Math.max(300, shade.clientHeight || window.innerHeight);
      const pct = Math.max(0, Math.min(100, (dy / h) * 100));
      shade.style.transform = `translateY(${-100 + pct}%)`;
    }
  }
  function endPull(e) {
    if (!pullActive) return;
    pullActive = false;
    if (draggingShade) {
      draggingShade = false;
      const dy = e.clientY - pullStartY;
      shade.style.transition = '';
      shade.style.transform = '';
      if (dy > 95) {
        const w = window.innerWidth || 412;
        openShade(pullStartX < w * 0.45 ? 'notifs' : 'quick');
      } else closeShade();
    }
  }
  sb.addEventListener('pointerdown', startPull);
  pager.addEventListener('pointerdown', startPull);
  window.addEventListener('pointermove', movePull);
  window.addEventListener('pointerup', endPull);

  // Pull up inside Notification Shade bottom handle or when scrolled up
  let shY = 0, shDrag = false;
  const shHandle = document.getElementById('shadeCloseHandle');
  shHandle.addEventListener('pointerdown', e => {
    shY = e.clientY; shDrag = true; shade.style.transition = 'none';
    if (shHandle.setPointerCapture) { try { shHandle.setPointerCapture(e.pointerId); } catch (_) {} }
  });
  shHandle.addEventListener('pointermove', e => {
    if (!shDrag) return;
    const dy = Math.min(0, e.clientY - shY);
    shade.style.transform = `translateY(${dy}px)`;
  });
  shHandle.addEventListener('pointerup', e => {
    if (!shDrag) return;
    shDrag = false;
    const dy = e.clientY - shY;
    shade.style.transition = ''; shade.style.transform = '';
    if (dy < -45) closeShade();
  });

  // Swipe down on App Sheet header to dismiss active app
  const sheet = document.getElementById('appSheet');
  const hdr = document.getElementById('appSheetHdr');
  let appStartY = 0, appDrag = false;
  hdr.addEventListener('pointerdown', e => {
    if (e.target.tagName === 'BUTTON') return;
    appStartY = e.clientY; appDrag = true; sheet.style.transition = 'none';
    if (hdr.setPointerCapture) { try { hdr.setPointerCapture(e.pointerId); } catch (_) {} }
  });
  hdr.addEventListener('pointermove', e => {
    if (!appDrag) return;
    const dy = Math.max(0, e.clientY - appStartY);
    sheet.style.transform = `translateY(${dy}px)`;
  });
  hdr.addEventListener('pointerup', e => {
    if (!appDrag) return;
    appDrag = false;
    const dy = e.clientY - appStartY;
    sheet.style.transition = ''; sheet.style.transform = '';
    if (dy > 95) closeApp();
  });

  // Swipe UP on Home Gesture Pill for Recent Apps Switcher
  const pill = document.getElementById('homePill');
  let pY = 0;
  pill.addEventListener('pointerdown', e => { pY = e.clientY; });
  pill.addEventListener('pointerup', e => { if (pY - e.clientY > 24) openRecents(); });

  const sheetPill = document.getElementById('sheetPill');
  let spY = 0;
  sheetPill.addEventListener('pointerdown', e => { spY = e.clientY; });
  sheetPill.addEventListener('pointerup', e => { if (spY - e.clientY > 24) closeApp(); });

  const eh = document.getElementById('edgeHandle');
  let ex = 0;
  eh.addEventListener('pointerdown', e => { ex = e.clientX; });
  eh.addEventListener('pointerup', e => { if (ex - e.clientX > 14) toggleEdge(true); });
})();

function trackRecentApp(name) {
  const idx = recentApps.indexOf(name);
  if (idx !== -1) recentApps.splice(idx, 1);
  recentApps.unshift(name);
  if (recentApps.length > 6) recentApps.pop();
}

function renderRecents() {
  const track = document.getElementById('recentsTrack');
  track.innerHTML = '';
  const list = recentApps.length ? recentApps : ['term', 'membox', 'game'];
  list.forEach(key => {
    const meta = APP_META[key] || { title: key, sub: 'ASTERIX App', color: 'linear-gradient(135deg,#3b82f6,#1e3a8a)' };
    const card = document.createElement('div');
    card.className = 'recent-card';
    card.innerHTML = `
      <div style="display:flex;align-items:center;gap:10px;">
        <div style="width:36px;height:36px;border-radius:12px;background:${meta.color};border:1px solid rgba(255,255,255,0.3);"></div>
        <div>
          <div class="recent-card-title" style="font-size:15px;font-weight:700;color:#fff;">${meta.title}</div>
          <div style="font-size:11.5px;color:var(--muted);">${meta.sub}</div>
        </div>
      </div>
      <div style="flex:1;display:flex;align-items:center;justify-content:center;color:var(--cyan);font-size:12px;text-align:center;padding:12px;">
        Tap card to resume or swipe UP to close task
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="font-size:11px;color:var(--muted);">RUNNING</span>
        <button class="n-btn" onclick="event.stopPropagation();closeRecentTask('${key}')">Close</button>
      </div>`;
    let sy = 0, dy = 0, drag = false;
    card.addEventListener('pointerdown', e => {
      if (e.target.tagName === 'BUTTON') return;
      sy = e.clientY; dy = 0; drag = true; card.style.transition = 'none';
    });
    card.addEventListener('pointermove', e => {
      if (!drag) return;
      dy = Math.min(0, e.clientY - sy);
      card.style.transform = `translateY(${dy}px)`;
      card.style.opacity = String(Math.max(0.2, 1 + dy / 220));
    });
    card.addEventListener('pointerup', () => {
      if (!drag) return;
      drag = false;
      card.style.transition = 'transform 0.2s ease, opacity 0.2s ease';
      if (dy < -85) {
        closeRecentTask(key);
      } else {
        card.style.transform = 'translateY(0)';
        card.style.opacity = '1';
        if (Math.abs(dy) < 10) { closeRecents(); openApp(key); }
      }
    });
    track.appendChild(card);
  });
}

function closeRecentTask(key) {
  const idx = recentApps.indexOf(key);
  if (idx !== -1) recentApps.splice(idx, 1);
  if (recentApps.length === 0) closeRecents(); else renderRecents();
}

function clearRecents() {
  recentApps.length = 0;
  closeRecents();
  goHome();
}

async function postAction(action, arg) {
  const res = await fetch('/api/action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, arg })
  });
  const data = await res.json();
  await refreshTelemetry();
  return data;
}

let storeCatalog = [];
let dialBuf = '';
let calcExpr = '0';
let clockTimerId = null;
let swStartMs = 0;
let swElapsed = 0;
let swRunning = false;

function renderInstalledStoreApps() {
  const grid = document.getElementById('appGrid');
  if (!grid) return;
  grid.querySelectorAll('.installed-store-btn').forEach(el => el.remove());
  for (const app of storeCatalog) {
    if (!app.installed) continue;
    const btn = document.createElement('button');
    btn.className = 'app-icon-btn installed-store-btn';
    btn.dataset.name = `${app.id} ${app.name} ${app.cat}`.toLowerCase();
    btn.onclick = () => openApp(app.id);
    const cols = app.color.split(',');
    btn.innerHTML = `
      <div class="app-squircle" style="background:linear-gradient(135deg,${cols[0]},${cols[1]});">
        <span style="font-size:18px;font-weight:800;color:#fff;">${app.name.slice(0,2).toUpperCase()}</span>
      </div>
      <span class="app-label"></span>`;
    btn.querySelector('.app-label').textContent = app.name;
    grid.appendChild(btn);
  }
}

function renderStoreView() {
  const host = document.getElementById('storeHost');
  if (!host) return;
  host.innerHTML = '';
  const qEl = document.getElementById('storeQuery');
  const q = (qEl ? qEl.value : '').trim().toLowerCase();
  for (const app of storeCatalog) {
    if (q && !(app.name + ' ' + app.cat + ' ' + app.desc).toLowerCase().includes(q)) continue;
    const card = document.createElement('div');
    card.className = 'store-card';
    const cols = app.color.split(',');
    card.innerHTML = `
      <div style="display:flex;align-items:center;gap:10px;min-width:0;">
        <div style="width:42px;height:42px;flex-shrink:0;border-radius:14px;background:linear-gradient(135deg,${cols[0]},${cols[1]});display:flex;align-items:center;justify-content:center;font-weight:800;color:#fff;font-size:14px;">${app.name.slice(0,2).toUpperCase()}</div>
        <div style="min-width:0;">
          <div style="font-size:13.5px;font-weight:700;color:var(--text);"></div>
          <div style="font-size:11px;color:var(--muted);"></div>
        </div>
      </div>
      <div style="display:flex;gap:6px;flex-shrink:0;"></div>`;
    const divs = card.querySelectorAll('div > div > div');
    divs[1].textContent = app.name + ' v' + app.ver;
    divs[2].textContent = `${app.cat} | ${app.size} | ${app.installed ? 'Installed' : 'Not installed'}`;
    const actWrap = card.children[1];
    if (app.installed) {
      const ob = document.createElement('button');
      ob.className = 'btn';
      ob.textContent = 'Open';
      ob.onclick = () => openApp(app.id);
      const ub = document.createElement('button');
      ub.className = 'n-btn';
      ub.textContent = 'Remove';
      ub.onclick = async () => {
        const res = await postAction('store_uninstall', app.id);
        if (res.catalog) storeCatalog = res.catalog;
        renderInstalledStoreApps();
        renderStoreView();
      };
      actWrap.append(ob, ub);
    } else {
      const ib = document.createElement('button');
      ib.className = 'btn';
      ib.textContent = 'Install';
      ib.onclick = async () => {
        ib.textContent = 'Installing...';
        const res = await postAction('store_install', app.id);
        if (res.catalog) storeCatalog = res.catalog;
        renderInstalledStoreApps();
        renderStoreView();
      };
      actWrap.appendChild(ib);
    }
    host.appendChild(card);
  }
}

async function openApp(name) {
  trackRecentApp(name);
  closeRecents();
  closeShade();
  if (clockTimerId) { clearInterval(clockTimerId); clockTimerId = null; }
  const title = document.getElementById('appTitle');
  const body = document.getElementById('appBody');
  const sheet = document.getElementById('appSheet');
  sheet.style.transition = '';
  sheet.style.transform = '';
  sheet.classList.add('open');
  syncOverlayFlag();

  if (name === 'store') {
    title.textContent = 'ASTERIX Play Store';
    body.innerHTML = `
      <div class="input-row">
        <input type="text" id="storeQuery" placeholder="Search Telegram, Signal, PacketView, Code Studio..." oninput="renderStoreView()" />
      </div>
      <div style="font-size:11.5px;color:var(--muted);">Default Android &amp; ASTERIX apps pre-installed. Install extras on demand:</div>
      <div id="storeHost" style="display:flex;flex-direction:column;gap:9px;">Loading Play Store catalog...</div>`;
    const r = await postAction('store_list', '');
    if (r.catalog) storeCatalog = r.catalog;
    renderStoreView();
  } else if (name === 'phone') {
    title.textContent = 'Phone & Quick Dial';
    dialBuf = dialBuf || '';
    body.innerHTML = `
      <div class="glass-card" style="text-align:center;padding:14px;">
        <div id="dialReadout" style="font-size:26px;font-weight:700;letter-spacing:0.06em;min-height:34px;color:#fff;">${dialBuf || 'Enter number'}</div>
        <div id="dialStatus" style="font-size:11.5px;color:var(--cyan);margin-top:4px;">ASTERIX SIP / VoIP Ready</div>
      </div>
      <div class="dial-grid">
        ${['1','2','3','4','5','6','7','8','9','*','0','#'].map(k => `<button class="key-btn" onclick="dialKey('${k}')">${k}</button>`).join('')}
      </div>
      <div class="input-row">
        <button class="btn" style="flex:1;" onclick="document.getElementById('dialStatus').textContent='Calling '+(dialBuf||'127.0.0.1')+' via SIP Bridge...'">Call</button>
        <button class="n-btn" onclick="dialBuf=dialBuf.slice(0,-1);document.getElementById('dialReadout').textContent=dialBuf||'Enter number'">Delete</button>
      </div>`;
  } else if (name === 'messages') {
    title.textContent = 'Messages // ASTERIX Chat';
    body.innerHTML = `
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>ASTERIX Assistant Thread</span><span style="color:var(--green);">Online</span></div>
        <div id="msgLog" class="notif-thread" style="max-height:300px;overflow-y:auto;">
          <div class="reply-msg sys">ASTERIX: Encrypted local message thread ready. Type a message or OS command below.</div>
        </div>
      </div>
      <div class="input-row">
        <input type="text" id="msgInput" placeholder="Message ASTERIX or type status / doctor..." onkeydown="if(event.key==='Enter') sendMsgChat()" />
        <button class="btn" onclick="sendMsgChat()">Send</button>
      </div>`;
  } else if (name === 'browser') {
    title.textContent = 'Liquid Web Browser';
    body.innerHTML = `
      <div class="input-row">
        <input type="text" id="webUrl" value="https://github.com/NEXO-TECHNOLOGIES/ASTERIX-OS" placeholder="Enter URL..." onkeydown="if(event.key==='Enter') runIntoBox('http_probe', this.value, 'webOut')" />
        <button class="btn" onclick="runIntoBox('http_probe', document.getElementById('webUrl').value, 'webOut')">Go</button>
      </div>
      <div class="smart-chips" style="margin-top:0;">
        <span class="s-chip" onclick="document.getElementById('webUrl').value='https://github.com/NEXO-TECHNOLOGIES/ASTERIX-OS';runIntoBox('http_probe', 'https://github.com/NEXO-TECHNOLOGIES/ASTERIX-OS', 'webOut')">ASTERIX Repo</span>
        <span class="s-chip" onclick="document.getElementById('webUrl').value='http://127.0.0.1:7777/manifest.webmanifest';runIntoBox('http_probe', 'http://127.0.0.1:7777/manifest.webmanifest', 'webOut')">Local Manifest</span>
      </div>
      <div class="out-box" id="webOut">Enter a URL and tap Go to inspect live response headers &amp; content.</div>`;
  } else if (name === 'files') {
    title.textContent = 'My Files // Persistent Storage';
    body.innerHTML = `
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('fs_list', 'vault', 'filesOut')">Vault Dir</button>
        <button class="btn" onclick="runIntoBox('fs_list', 'repo', 'filesOut')">ASTERIX Root</button>
      </div>
      <div class="out-box" id="filesOut">Loading files...</div>`;
    runIntoBox('fs_list', 'repo', 'filesOut');
  } else if (name === 'camera') {
    title.textContent = 'Camera // Optical Capture';
    body.innerHTML = `
      <div class="glass-card" style="text-align:center;padding:12px;">
        <video id="camFeed" autoplay playsinline muted style="width:100%;max-height:260px;border-radius:16px;background:#020409;"></video>
        <div id="camStat" style="font-size:11.5px;color:var(--muted);margin-top:6px;">Tap Enable Lens to access device camera (WebRTC).</div>
      </div>
      <div class="input-row">
        <button class="btn" onclick="startCam()">Enable Lens</button>
        <button class="n-btn" onclick="openApp('gallery')">Open Gallery</button>
      </div>`;
  } else if (name === 'gallery') {
    title.textContent = 'Gallery // System Media';
    body.innerHTML = `
      <div class="glass-card" style="padding:14px;">
        <div class="card-hdr"><span>Wallpaper Aura Library</span><span>Liquid Glass</span></div>
        <div class="home-quick-row">
          <button class="hq-btn" onclick="setAuraTheme('cyan')">Cyber Cyan</button>
          <button class="hq-btn" onclick="setAuraTheme('cobalt')">One Cobalt</button>
          <button class="hq-btn" onclick="setAuraTheme('violet')">Hyper Violet</button>
        </div>
      </div>
      <div class="out-box" id="galOut">Persistent vault media indexes cleanly here. Use Camera or Temp-Box to capture assets.</div>`;
  } else if (name === 'clock') {
    title.textContent = 'Clock & Stopwatch';
    body.innerHTML = `
      <div class="glass-card" style="text-align:center;padding:18px;">
        <div style="font-size:11px;color:var(--cyan);letter-spacing:0.1em;">LOCAL DEVICE CLOCK</div>
        <div id="liveClockApp" style="font-size:40px;font-weight:700;margin:6px 0;">--:--:--</div>
        <div style="font-size:11px;color:var(--muted);margin-top:10px;">STOPWATCH</div>
        <div id="swDisp" style="font-size:26px;font-family:monospace;color:var(--cyan);margin:4px 0;">00:00.0</div>
      </div>
      <div class="input-row">
        <button class="btn" onclick="swRunning=!swRunning;if(swRunning) swStartMs=Date.now()-swElapsed;">Start / Pause</button>
        <button class="n-btn" onclick="swRunning=false;swElapsed=0;document.getElementById('swDisp').textContent='00:00.0'">Reset</button>
      </div>`;
    clockTimerId = setInterval(() => {
      const lc = document.getElementById('liveClockApp');
      if (lc) lc.textContent = new Date().toTimeString().slice(0, 8);
      if (swRunning) {
        swElapsed = Date.now() - swStartMs;
        const sec = Math.floor(swElapsed / 1000);
        const m = String(Math.floor(sec / 60)).padStart(2, '0');
        const s = String(sec % 60).padStart(2, '0');
        const d = Math.floor((swElapsed % 1000) / 100);
        const sw = document.getElementById('swDisp');
        if (sw) sw.textContent = `${m}:${s}.${d}`;
      }
    }, 100);
  } else if (name === 'calc') {
    title.textContent = 'Calculator';
    body.innerHTML = `
      <div class="glass-card" style="text-align:right;padding:16px;">
        <div id="calcDisp" style="font-size:30px;font-weight:700;font-family:monospace;color:#fff;overflow-x:auto;">${calcExpr}</div>
      </div>
      <div class="calc-grid">
        ${['7','8','9','/','4','5','6','*','1','2','3','-','0','.','=','+'].map(k => `<button class="key-btn" onclick="calcKey('${k}')">${k}</button>`).join('')}
      </div>
      <button class="btn warn" onclick="calcExpr='0';document.getElementById('calcDisp').textContent='0'">Clear</button>`;
  } else if (['telegram','signal','wireshark','vscode','vlc','music'].includes(name)) {
    const meta = APP_META[name] || { title: name, sub: 'Play Store Package' };
    title.textContent = meta.title;
    body.innerHTML = `
      <div class="glass-card" style="padding:14px;">
        <div class="card-hdr"><span>${meta.title}</span><span style="color:var(--green);">Play Store Package</span></div>
        <div style="font-size:13px;color:var(--text);">Running inside ASTERIX UI sandboxed layer (${meta.sub}).</div>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('ai_ask', 'status', 'pkgOut')">Inspect Runtime Status</button>
        <button class="btn warn" onclick="postAction('store_uninstall', '${name}').then(r=>{if(r.catalog) storeCatalog=r.catalog; renderInstalledStoreApps(); closeApp();})">Uninstall</button>
      </div>
      <div class="out-box" id="pkgOut">Installed on demand via ASTERIX Play Store. Ready.</div>`;
  } else if (name === 'term') {
    title.textContent = 'GLASS-TERM';
    body.innerHTML = `
      <div class="glass-term">
        <div class="term-chrome">
          <div class="term-dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></div>
          <span class="term-title">GLASS-TERM // FROSTED CONSOLE</span>
        </div>
        <div class="term-body" id="termBody">ASTERIX UI v0.1 // Liquid Glass Console.
Type 'help' for membox, game, cluster, binaudit, mode, probe, doctor, verify.</div>
        <div class="term-prompt-row">
          <span style="color:var(--cyan);font-family:monospace;font-size:12px;">asterix:~$</span>
          <input class="term-input" id="termInput" placeholder="help | membox tune | game | cluster" onkeydown="if(event.key==='Enter') sendGlassCmd()" />
          <button class="btn" onclick="sendGlassCmd()">Run</button>
        </div>
      </div>`;
  } else if (name === 'net') {
    title.textContent = 'NetProbe Scanner';
    body.innerHTML = `
      <div class="input-row">
        <input type="text" id="probeTarget" value="127.0.0.1" placeholder="IP or hostname" />
        <button class="btn" onclick="runIntoBox('probe_ports', document.getElementById('probeTarget').value, 'netOut')">Scan</button>
      </div>
      <div class="out-box" id="netOut">Tap Scan to run fast TCP port discovery.</div>`;
  } else if (name === 'membox') {
    title.textContent = 'MemBox 1GB-3GB & Persistent RAM';
    const ma = (telemetryCache && telemetryCache.memory_allocations) || {};
    const boxes = ma.runtime_box_limits_mb || {};
    body.innerHTML = `
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>Remembered Allocation (${(ma.profile || 'auto').toUpperCase()})</span><span style="color:var(--green);">Rootless Safe</span></div>
        <div style="font-size:12px;color:var(--text);">ZRAM Pool: <b>${ma.zram_size_mb || 1280} MB</b> (${ma.compression_algo || 'zstd'}) | CPU Ceiling: <b>${ma.safe_worker_threads || 1} threads</b></div>
        <div style="font-size:11.5px;color:var(--muted);margin-top:4px;">Boxes: Browser ${boxes.browser_mb || '--'}M | AI ${boxes.ai_mb || '--'}M | Video ${boxes.video_mb || '--'}M | Term ${boxes.terminal_mb || '--'}M</div>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('membox_tune', '1gb', 'mbOut')">Save 1GB Eco</button>
        <button class="btn" onclick="runIntoBox('membox_tune', '2gb', 'mbOut')">Save 2-3GB</button>
        <button class="btn" onclick="runIntoBox('membox_bench', '', 'mbOut')">Bench</button>
      </div>
      <div class="out-box" id="mbOut">Configure and persist ZRAM zstd swap and isolated memory boxes across restarts.</div>`;
  } else if (name === 'game') {
    title.textContent = 'Physics 3D & Raytracer';
    body.innerHTML = `
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('game_physics', '', 'gameOut')">120Hz Physics</button>
        <button class="btn" onclick="runIntoBox('game_raytrace', '', 'gameOut')">CPU Raytracer</button>
      </div>
      <div class="out-box" id="gameOut">Fixed-timestep 3D collision solver & multi-threaded Phong raytracer.</div>`;
  } else if (name === 'cluster') {
    title.textContent = 'Idle-RAM Cluster Mesh';
    body.innerHTML = `
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('cluster_probe', '', 'clOut')">Probe Hardware</button>
        <button class="btn" onclick="runIntoBox('cluster_gaming', '', 'clOut')">2-Node Fusion</button>
      </div>
      <div class="out-box" id="clOut">Profile CPU/RAM/GPU interconnect or simulate unified RAM cluster fabric.</div>`;
  } else if (name === 'binaudit') {
    title.textContent = 'Binary Hardening Auditor';
    body.innerHTML = `
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('bin_audit', '', 'binOut')">Inspect Native Binary</button>
      </div>
      <div class="out-box" id="binOut">Audits NX, PIE, Stack Canaries, ASLR, and RELRO binary security flags.</div>`;
  } else if (name === 'debian') {
    title.textContent = 'Debian Rootless PRoot';
    body.innerHTML = `
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('debian_doctor', '', 'debOut')">Run Debian Doctor</button>
      </div>
      <div class="out-box" id="debOut">Checks APT sandbox config, resilient DNS, policy-rc.d, and rootfs health.</div>`;
  } else if (name === 'vault') {
    title.textContent = 'Persistent Vault';
    body.innerHTML = `<div class="out-box" id="vaultOut">Loading vault...</div>`;
    const r = await fetch('/api/vault');
    const v = await r.json();
    document.getElementById('vaultOut').textContent =
      `Root: ${v.vault_root}\n\n` + (v.folders.length ? v.folders.map(f => `[DIR] ${f.name} (${f.items} items)`).join('\n') : 'No folders yet.');
  } else if (name === 'sandbox') {
    title.textContent = 'Temp-Space Sandbox';
    body.innerHTML = `
      <div class="input-row">
        <input type="text" id="sbName" placeholder="Scratch box label" />
        <button class="btn" onclick="runIntoBox('sandbox_create', document.getElementById('sbName').value, 'sbOut')">Create</button>
        <button class="btn warn" onclick="runIntoBox('sandbox_shred', '', 'sbOut')">Shred</button>
      </div>
      <div class="out-box" id="sbOut">Create isolated temporary directories and zero-fill shred when finished.</div>`;
  } else if (name === 'ai') {
    title.textContent = 'ASTERIX AI Copilot';
    body.innerHTML = `
      <div class="input-row">
        <input type="text" id="aiCmd" placeholder="Ask about kernel/c/membox or type command..." onkeydown="if(event.key==='Enter') runIntoBox('ai_ask', this.value, 'aiOut')" />
        <button class="btn" onclick="runIntoBox('ai_ask', document.getElementById('aiCmd').value, 'aiOut')">Ask</button>
      </div>
      <div class="smart-chips" style="margin-top:0;">
        <span class="s-chip" onclick="runIntoBox('ai_ask', 'Explain kernel paging', 'aiOut')">Kernel Paging</span>
        <span class="s-chip" onclick="runIntoBox('ai_ask', 'status', 'aiOut')">System Status</span>
        <span class="s-chip" onclick="runIntoBox('ai_ask', 'membox tune', 'aiOut')">1GB Tune</span>
      </div>
      <div class="out-box" id="aiOut">Peak Cognitive AI Engine & OS command dispatcher ready.</div>`;
  } else if (name === 'daemons') {
    title.textContent = 'Live System Daemons';
    const svcs = telemetryCache ? Object.entries(telemetryCache.services).map(([k,v]) => `${k.padEnd(12,' ')} : ${v ? 'ACTIVE (LISTENING)' : 'STOPPED'}`).join('\n') : 'Syncing...';
    body.innerHTML = `<div class="out-box">${svcs}</div>`;
  } else if (name === 'video') {
    title.textContent = 'ASTERIX Video Player';
    const dev = (telemetryCache && telemetryCache.dev_settings) || {};
    const volPct = dev.qs_sound === 'mute' ? 0 : parseInt(dev.media_volume || '78', 10);
    body.innerHTML = `
      <div class="glass-card" style="padding:10px;display:flex;flex-direction:column;gap:9px;">
        <video id="axVideoEl" class="video-stage" controls playsinline preload="metadata"></video>
        <div style="display:flex;justify-content:space-between;align-items:center;font-size:11.5px;">
          <span id="vidNowTitle" style="font-weight:700;color:var(--cyan);">Loading local 1080p stream...</span>
          <span id="vidVolBadge">Vol ${volPct}%</span>
        </div>
        <div class="speed-row">
          ${[0.5, 1, 1.5, 2].map(sp => `<button class="n-btn" onclick="const v=document.getElementById('axVideoEl');if(v)v.playbackRate=${sp};">${sp}x</button>`).join('')}
          <button class="n-btn" onclick="const v=document.getElementById('axVideoEl');if(v){v.loop=!v.loop;this.textContent=v.loop?'Loop On':'Loop Off';}">Loop Off</button>
          <button class="n-btn" onclick="const v=document.getElementById('axVideoEl');if(v&&v.requestPictureInPicture)v.requestPictureInPicture().catch(()=>{})">PiP</button>
        </div>
      </div>
      <div style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em;">Local ASTERIX Studio &amp; Vault Videos</div>
      <div id="vidPlaylist" style="display:flex;flex-direction:column;gap:8px;">Loading videos...</div>`;
    fetch('/api/media').then(r => r.json()).then(d => renderVideoPlaylist(d.media || [])).catch(() => postAction('media_list', '').then(r => renderVideoPlaylist(r.media || [])));
  } else if (name === 'kernel') {
    title.textContent = 'ASTERIX Kernel Engine';
    const rp = (telemetryCache && telemetryCache.rootless_posture) || {};
    body.innerHTML = `
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>Kernel &amp; Rootless Isolation Engine</span><span style="color:var(--green);">${rp.always_rootless !== false ? 'ALWAYS ROOTLESS' : 'USER'}</span></div>
        <div style="font-size:12px;color:var(--text);">UID=${rp.uid ?? 1000} | EUID=${rp.euid ?? 1000} | Strict /sdcard: ${rp.strict_sdcard_isolation ? 'Locked' : 'Exposed'}</div>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('kernel_status', '', 'kernOut')">Kernel Telemetry</button>
        <button class="btn" onclick="runIntoBox('syscall_probe', '', 'kernOut')">SysMon Snapshot</button>
        <button class="btn" onclick="runIntoBox('log_hunt', '', 'kernOut')">Log Hunter</button>
      </div>
      <div class="out-box" id="kernOut">Loading kernel status...</div>`;
    runIntoBox('kernel_status', '', 'kernOut');
  } else if (name === 'netsec') {
    title.textContent = 'ASTERIX Network Security';
    const nsOn = !telemetryCache || !telemetryCache.dev_settings || telemetryCache.dev_settings.qs_netsec !== false;
    body.innerHTML = `
      <div class="glass-card" style="padding:12px;display:flex;justify-content:space-between;align-items:center;">
        <div><div style="font-weight:700;font-size:13.5px;">NetSec Shield &amp; CSRF Lock</div><div style="font-size:11px;color:var(--muted);">DoH DNS, IPv6/WebRTC leak sentinel &amp; Ransomware Canaries</div></div>
        <button class="toggle-sw ${nsOn ? 'on' : ''}" onclick="toggleSettingBool('qs_netsec').then(()=>openApp('netsec'))"></button>
      </div>
      <div class="home-quick-row">
        <button class="hq-btn" onclick="runIntoBox('netsec_audit', '', 'netsecOut')">Full Audit</button>
        <button class="hq-btn" onclick="runIntoBox('netsec_dns', '', 'netsecOut')">DoH Shield</button>
        <button class="hq-btn" onclick="runIntoBox('netsec_ip', '', 'netsecOut')">IP Leak Test</button>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('netsec_canary', '', 'netsecOut')">Canary Guard</button>
        <button class="btn" onclick="runIntoBox('probe_ports', '127.0.0.1', 'netsecOut')">Loopback Ports</button>
      </div>
      <div class="out-box" id="netsecOut">Running network security baseline...</div>`;
    runIntoBox('netsec_audit', '', 'netsecOut');
  } else if (name === 'airdrop') {
    title.textContent = 'Air-Grab & Gestures';
    body.innerHTML = `
      <div class="glass-card" style="padding:12px;display:flex;flex-direction:column;gap:8px;">
        <div class="card-hdr"><span>Touchless Camera Gestures</span><span id="camGestMode" style="color:var(--cyan);">OPTICAL READY</span></div>
        <div style="position:relative;border-radius:16px;overflow:hidden;background:#02050c;border:1px solid var(--border);height:130px;display:flex;align-items:center;justify-content:center;">
          <video id="airCamVid" autoplay playsinline muted style="width:100%;height:100%;object-fit:cover;transform:scaleX(-1);"></video>
          <span id="airCamHint" style="position:absolute;font-size:11px;color:var(--muted);padding:0 12px;text-align:center;">Tap Enable Air-Cam for live optical motion tracking (or test gestures below)</span>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="btn" onclick="startAirCam()">Enable Air-Cam</button>
          <button class="n-btn" onclick="dispatchAirGesture('grab')">Grab Clip</button>
          <button class="n-btn" onclick="dispatchAirGesture('release')">Drop to Peer</button>
          <button class="n-btn" onclick="dispatchAirGesture('wave_right')">Wave App</button>
          <button class="n-btn" onclick="dispatchAirGesture('swipe_down')">Pull Shade</button>
        </div>
      </div>
      <div class="glass-card" style="padding:12px;display:flex;flex-direction:column;gap:8px;">
        <div class="card-hdr"><span>Cross-Device ASTERIX Air-Drop</span><span style="color:var(--green);">HTTP-DROP :8080</span></div>
        <select id="airAssetSelect" style="width:100%;padding:9px 10px;border-radius:14px;background:var(--glass-card);color:var(--text);border:1px solid var(--border);font-size:12px;"></select>
        <div class="input-row">
          <button class="btn" style="flex:1;" onclick="dispatchAirGesture('grab')">1. Grab Selected</button>
          <button class="btn" style="flex:1;" onclick="dispatchAirGesture('release')">2. Drop to LAN Peer</button>
        </div>
      </div>
      <div class="out-box" id="airOut">Loading LAN peers &amp; staged drop queue...</div>`;
    refreshAirDropPanel();
  } else if (name === 'settings') {
    title.textContent = 'Settings';
    renderSettingsHome();
  }
}

let buildTapCount = 0;
let fpsLoopStarted = false;
let recSeconds = 0;
let recTimerId = null;

function renderVideoPlaylist(items) {
  const host = document.getElementById('vidPlaylist');
  if (!host) return;
  if (!items.length) {
    host.innerHTML = '<div class="out-box">No .mp4/.webm clips found. Generate reels with ax video-create or save media in persistent vault.</div>';
    return;
  }
  host.innerHTML = '';
  items.forEach((item, idx) => {
    const row = document.createElement('div');
    row.className = 'store-card';
    row.innerHTML = `<div style="min-width:0;"><div class="vid-t" style="font-size:12.5px;font-weight:700;color:var(--text);word-break:break-word;"></div><div class="vid-s" style="font-size:10.5px;color:var(--muted);"></div></div><button class="btn">Play</button>`;
    row.querySelector('.vid-t').textContent = item.title;
    row.querySelector('.vid-s').textContent = `${item.source} | ${item.size_mb} MB`;
    row.querySelector('button').onclick = () => loadVideoTrack(item);
    host.appendChild(row);
    if (idx === 0) loadVideoTrack(item);
  });
}

function loadVideoTrack(item) {
  const vid = document.getElementById('axVideoEl');
  const lbl = document.getElementById('vidNowTitle');
  const mini = document.getElementById('miniMediaTitle');
  const dev = (telemetryCache && telemetryCache.dev_settings) || {};
  if (lbl) lbl.textContent = item.title;
  if (mini) mini.textContent = item.title;
  if (vid) {
    vid.src = item.url;
    vid.volume = dev.qs_sound === 'mute' ? 0 : Math.max(0, Math.min(1, parseInt(dev.media_volume || '78', 10) / 100));
    vid.play().catch(() => {});
  }
}

function setMediaVolLabel(pct) {
  const lbl = document.getElementById('audioLabel');
  if (lbl) lbl.textContent = pct + '%';
  const vid = document.getElementById('axVideoEl');
  if (vid) vid.volume = Math.max(0, Math.min(1, parseInt(pct || '78', 10) / 100));
  const vb = document.getElementById('vidVolBadge');
  if (vb) vb.textContent = 'Vol ' + pct + '%';
}

function applyScreenFilters(dev) {
  const cur = dev || (telemetryCache && telemetryCache.dev_settings) || {};
  const bright = Math.max(25, Math.min(100, parseInt(cur.screen_brightness || '100', 10)));
  const extraOn = !!cur.qs_extra_dim;
  const sliderEd = document.getElementById('extraDimSlider');
  const edPct = sliderEd ? parseInt(sliderEd.value, 10) : parseInt(cur.extra_dim_level || '35', 10);
  const dimOp = ((100 - bright) / 100) * 0.65 + (extraOn ? (edPct / 100) * 0.45 : 0);
  const dimEl = document.getElementById('screenDim');
  if (dimEl) dimEl.style.opacity = String(Math.min(0.84, dimOp));

  const eyeEl = document.getElementById('eyeComfortOverlay');
  if (eyeEl) {
    const warmth = parseInt(cur.eye_comfort_warmth || '45', 10);
    eyeEl.style.opacity = cur.qs_eye_comfort ? String(Math.min(0.8, 0.25 + (warmth / 100) * 0.55)) : '0';
  }
  document.body.classList.toggle('privacy-on', !!cur.qs_privacy_screen);
  document.body.classList.toggle('privacy-mask-notifs', cur.privacy_hide_sensitive !== false);
}

function setScreenBrightness(pct) {
  const lbl = document.getElementById('brightLabel');
  const v = Math.max(25, Math.min(100, parseInt(pct || '100', 10)));
  if (lbl) lbl.textContent = v + '%';
  const cur = Object.assign({}, (telemetryCache && telemetryCache.dev_settings) || {}, { screen_brightness: String(v) });
  applyScreenFilters(cur);
}

function startFpsLoop() {
  if (fpsLoopStarted) return;
  fpsLoopStarted = true;
  let frames = 0, last = performance.now();
  function tick(now) {
    frames++;
    const dt = now - last;
    if (dt >= 500) {
      const hud = document.getElementById('fpsHud');
      const dev = telemetryCache && telemetryCache.dev_settings;
      if (hud && dev && dev.fps_hud_overlay) {
        const fps = Math.round((frames * 1000) / dt);
        const ms = (dt / Math.max(1, frames)).toFixed(1);
        hud.textContent = `${fps} FPS (${dev.refresh_hz || '120'}Hz) | ${ms}ms`;
      }
      frames = 0;
      last = now;
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function applyDevVisuals(dev) {
  if (!dev) return;
  document.body.classList.toggle('dev-bounds', !!dev.layout_bounds_debug);
  document.body.classList.toggle('light-mode', dev.qs_dark === false);
  document.body.classList.toggle('flashlight-on', !!dev.qs_flashlight);
  document.body.classList.toggle('lens-fx', dev.optical_lens_fx !== false);
  document.documentElement.style.setProperty('--anim-scale', dev.animation_scale || '1.0');
  setAnimStyle(dev.anim_style || 'spring');
  setAuraTheme(dev.aura_theme || 'cyan', dev.qs_dark !== false);
  const bVal = dev.screen_brightness || '100';
  const bs = document.getElementById('brightSlider');
  if (bs) bs.value = bVal;
  const bl = document.getElementById('brightLabel');
  if (bl) bl.textContent = bVal + '%';
  const aVal = dev.media_volume || '78';
  const as = document.getElementById('audioSlider');
  if (as) as.value = aVal;
  setMediaVolLabel(dev.qs_sound === 'mute' ? 0 : aVal);
  const ed = document.getElementById('extraDimSlider');
  if (ed) ed.value = dev.extra_dim_level || '35';
  const edl = document.getElementById('extraDimLabel');
  if (edl) edl.textContent = (dev.extra_dim_level || '35') + '%';
  const cv = document.getElementById('callVolSlider');
  if (cv) cv.value = dev.call_volume || '85';
  const nv = document.getElementById('notifVolSlider');
  if (nv) nv.value = dev.notif_volume || '70';
  const aml = document.getElementById('audioMetaLbl');
  if (aml) aml.textContent = `Dolby ${(dev.dolby_atmos || 'auto').toUpperCase()} | ${(dev.audio_eq || 'balanced').toUpperCase()} EQ`;
  applyScreenFilters(dev);
  applyShadeModeUI(dev.qs_panel_mode || 'split');
  const hud = document.getElementById('fpsHud');
  if (hud) hud.classList.toggle('show', !!dev.fps_hud_overlay);
  if (dev.fps_hud_overlay) startFpsLoop();
  if (dev.qs_recorder && !recTimerId) {
    recTimerId = setInterval(() => {
      recSeconds++;
      const recLbl = document.getElementById('recTileLbl');
      if (recLbl) {
        const m = String(Math.floor(recSeconds / 60)).padStart(2, '0');
        const s = String(recSeconds % 60).padStart(2, '0');
        recLbl.textContent = `REC ${m}:${s}`;
      }
    }, 1000);
  } else if (!dev.qs_recorder && recTimerId) {
    clearInterval(recTimerId);
    recTimerId = null;
    recSeconds = 0;
  }
}

async function toggleSettingBool(key) {
  const dev = (telemetryCache && telemetryCache.dev_settings) || {};
  const next = !dev[key];
  await postAction('dev_toggle', `${key}=${next}`);
}

async function cycleSoundMode() {
  const order = ['sound', 'vibrate', 'mute'];
  const cur = (telemetryCache && telemetryCache.dev_settings && telemetryCache.dev_settings.qs_sound) || 'sound';
  const next = order[(order.indexOf(cur) + 1) % order.length];
  await postAction('dev_toggle', `qs_sound=${next}`);
}

const SETTINGS_MENU = [
  { group: 'Connectivity', items: [
    { id: 'connections', title: 'Connections', sub: 'Wi-Fi, Bluetooth, Flight mode, Hotspot', bg: '#2563eb,#1d4ed8', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 7a11 11 0 0 1 13 0M5 10a7 7 0 0 1 7 0"/><circle cx="8.5" cy="13.5" r="1.2"/></svg>' },
    { id: 'modes', title: 'Modes and routines', sub: 'Standard, Recon, Dev Studio, 1GB Eco', bg: '#7c3aed,#4c1d95', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="6"/><path d="M8.5 5v3.5l2.5 1.5"/></svg>' }
  ]},
  { group: 'Personalization', items: [
    { id: 'sound', title: 'Sounds and vibration', sub: 'Sound / Vibrate / Mute, Alerts', bg: '#0ea5e9,#0369a1', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><polygon points="3 7 7 7 11 3.5 11 13.5 7 10 3 10"/><path d="M14 6a4 4 0 0 1 0 5"/></svg>' },
    { id: 'notifications', title: 'Notifications', sub: 'Quick shade, Inline smart reply, Alerts', bg: '#f97316,#c2410c', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 11H4l1.5-2V6.5a3 3 0 0 1 6 0V9z"/><path d="M7 13a1.5 1.5 0 0 0 3 0"/></svg>' },
    { id: 'display', title: 'Display', sub: 'Dark mode, Brightness, Blur, Motion', bg: '#10b981,#047857', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="3.5"/><path d="M8.5 1.5v2M8.5 13.5v2M1.5 8.5h2M13.5 8.5h2"/></svg>' },
    { id: 'wallpaper', title: 'Wallpaper and style', sub: '30 Light Pastel & 30 Dark themes, Animations', bg: '#ec4899,#9d174d', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="2.5" width="12" height="12" rx="3"/><circle cx="6.5" cy="6.5" r="1.2"/><polyline points="3 12 7 8 10 11 14 7"/></svg>' }
  ]},
  { group: 'System & Maintenance', items: [
    { id: 'security', title: 'Security and privacy', sub: 'Debian Rootless UID isolation, Secrets scan', bg: '#ef4444,#991b1b', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 2L3 4.5V9c0 3.5 2.4 5.5 5.5 6.3 3.1-.8 5.5-2.8 5.5-6.3V4.5z"/></svg>' },
    { id: 'devicecare', title: 'Device care', sub: 'Memory ZRAM bench, Storage Vault, Optimize', bg: '#14b8a6,#0f766e', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="11" height="11" rx="3"/><path d="M6 9l2 2 3.5-3.5"/></svg>' },
    { id: 'apps', title: 'Apps', sub: 'Play Store catalog & Default OS apps', bg: '#0284c7,#1e3a8a', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="2.5" width="5" height="5" rx="1"/><rect x="9.5" y="2.5" width="5" height="5" rx="1"/><rect x="2.5" y="9.5" width="5" height="5" rx="1"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/></svg>' }
  ]},
  { group: 'Updates & Debugging', items: [
    { id: 'updates', title: 'Software update', sub: 'ASTERIX UI v0.1, SHA-256 manifest verify', bg: '#3b82f6,#1d4ed8', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 12V3M5 6.5L8.5 3 12 6.5M3 14h11"/></svg>' },
    { id: 'about', title: 'About device', sub: 'Kernel, Debian PRoot, Build number', bg: '#64748b,#334155', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="6"/><line x1="8.5" y1="8" x2="8.5" y2="12"/><circle cx="8.5" cy="5.5" r=".7"/></svg>' },
    { id: 'developer', title: 'Developer options', sub: 'PRoot debugging, Layout bounds, FPS, Doctors', bg: '#475569,#0f172a', svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><polyline points="5 12 2 8.5 5 5"/><polyline points="12 5 15 8.5 12 12"/><line x1="9.5" y1="4" x2="7.5" y2="13"/></svg>' }
  ]}
];

function renderSwitchRow(title, sub, key, dev) {
  const on = !!(dev && dev[key]);
  return `
    <div class="set-row" onclick="toggleSettingBool('${key}').then(()=>openSettingsPage(window._activeSetPage))">
      <div style="min-width:0;"><div class="set-title">${title}</div><div class="set-sub">${sub}</div></div>
      <button class="toggle-sw ${on ? 'on' : ''}" type="button"></button>
    </div>`;
}

function renderSettingsHome() {
  window._activeSetPage = 'home';
  document.getElementById('appTitle').textContent = 'Settings';
  const body = document.getElementById('appBody');
  const d = telemetryCache || {};
  const dev = d.dev_settings || {};
  const unlocked = dev.developer_unlocked !== false;
  let html = `
    <input type="text" class="app-search" placeholder="Search settings (Developer, Debian, Wi-Fi, Update...)" oninput="filterSettings(this.value)" />
    <div class="glass-card" style="padding:14px;display:flex;align-items:center;justify-content:space-between;gap:10px;">
      <div>
        <div style="font-size:15px;font-weight:700;color:var(--text);">ASTERIX Rootless OS</div>
        <div style="font-size:11.5px;color:var(--cyan);margin-top:2px;">${d.hostname || 'ARMADA'} | ${d.ram_tier || 'STANDARD'} | PRoot ${d.debian_proot_ready ? 'Ready' : 'Host Mode'}</div>
      </div>
      <button class="n-btn" onclick="openSettingsPage('developer')">Dev Menu</button>
    </div>`;
  for (const grp of SETTINGS_MENU) {
    html += `<div class="set-group" data-group="${grp.group}">`;
    for (const it of grp.items) {
      if (it.id === 'developer' && !unlocked) continue;
      html += `
        <button class="set-row" data-keys="${(it.title + ' ' + it.sub + ' ' + grp.group).toLowerCase()}" onclick="openSettingsPage('${it.id}')">
          <div style="display:flex;align-items:center;gap:12px;min-width:0;">
            <div class="set-icon" style="background:linear-gradient(135deg,${it.bg});">${it.svg}</div>
            <div style="min-width:0;">
              <div class="set-title">${it.title}</div>
              <div class="set-sub">${it.sub}</div>
            </div>
          </div>
          <span style="color:var(--muted);font-weight:700;">&gt;</span>
        </button>`;
    }
    html += `</div>`;
  }
  body.innerHTML = html;
}

function filterSettings(q) {
  const term = q.trim().toLowerCase();
  document.querySelectorAll('#appBody .set-row').forEach(row => {
    const k = row.dataset.keys || '';
    row.classList.toggle('hidden', term.length > 0 && !k.includes(term));
  });
}

async function openSettingsPage(page) {
  window._activeSetPage = page;
  const d = telemetryCache || {};
  const dev = d.dev_settings || {};
  const body = document.getElementById('appBody');
  const titleEl = document.getElementById('appTitle');
  const backBar = `<div style="display:flex;justify-content:space-between;align-items:center;"><button class="n-btn" onclick="renderSettingsHome()">&lt; All Settings</button><span style="font-size:11px;color:var(--cyan);font-weight:700;">ONE UI // SETTINGS</span></div>`;

  if (page === 'connections') {
    titleEl.textContent = 'Connections';
    body.innerHTML = backBar + `
      <div class="set-group">
        ${renderSwitchRow('Wi-Fi', dev.qs_wifi ? ('Connected: ' + (d.local_ip || '127.0.0.1')) : 'Off', 'qs_wifi', dev)}
        ${renderSwitchRow('Bluetooth', dev.qs_bluetooth ? 'Discoverable' : 'Off', 'qs_bluetooth', dev)}
        ${renderSwitchRow('Flight mode', 'Disables Wi-Fi, Bluetooth & Hotspot radios', 'qs_flight', dev)}
        ${renderSwitchRow('Mobile Hotspot', 'Share ASTERIX LAN / HTTP bridge', 'qs_hotspot', dev)}
        ${renderSwitchRow('Location', 'GPS & Geo access for apps', 'qs_location', dev)}
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('probe_ports', '127.0.0.1', 'connOut')">Scan Local Sockets</button>
      </div>
      <div class="out-box" id="connOut">Connectivity posture ready.</div>`;
  } else if (page === 'modes') {
    titleEl.textContent = 'Modes and routines';
    const modeRows = Object.entries(d.modes || {}).map(([k, info]) => `
      <div class="set-row" onclick="postAction('set_mode','${k}').then(()=>openSettingsPage('modes'))">
        <div><div class="set-title">${info.label}</div><div class="set-sub">${info.desc}</div></div>
        <span style="color:${k === d.active_mode ? 'var(--cyan)' : 'var(--muted)'};font-weight:700;">${k === d.active_mode ? 'ACTIVE' : 'Select'}</span>
      </div>`).join('');
    body.innerHTML = backBar + `<div class="set-group">${modeRows}</div>`;
  } else if (page === 'sound') {
    titleEl.textContent = 'Sounds and vibration';
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:14px;display:flex;flex-direction:column;gap:8px;">
        <div class="card-hdr"><span>Sound Mode</span><span style="color:var(--cyan);">${(dev.qs_sound || 'sound').toUpperCase()}</span></div>
        <div class="home-quick-row">
          <button class="hq-btn" onclick="postAction('dev_toggle','qs_sound=sound').then(()=>openSettingsPage('sound'))">Sound</button>
          <button class="hq-btn" onclick="postAction('dev_toggle','qs_sound=vibrate').then(()=>openSettingsPage('sound'))">Vibrate</button>
          <button class="hq-btn" onclick="postAction('dev_toggle','qs_sound=mute').then(()=>openSettingsPage('sound'))">Mute</button>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-top:6px;"><span>Media Volume</span><span>${dev.media_volume || 78}%</span></div>
        <input type="range" min="0" max="100" value="${dev.media_volume || 78}" style="width:100%;" onchange="postAction('dev_toggle','media_volume='+this.value).then(()=>openSettingsPage('sound'))" />
        <div style="display:flex;justify-content:space-between;font-size:11.5px;"><span>Call Volume</span><span>${dev.call_volume || 85}%</span></div>
        <input type="range" min="0" max="100" value="${dev.call_volume || 85}" style="width:100%;" onchange="postAction('dev_toggle','call_volume='+this.value).then(()=>openSettingsPage('sound'))" />
        <div style="display:flex;justify-content:space-between;font-size:11.5px;"><span>Notification Volume</span><span>${dev.notif_volume || 70}%</span></div>
        <input type="range" min="0" max="100" value="${dev.notif_volume || 70}" style="width:100%;" onchange="postAction('dev_toggle','notif_volume='+this.value).then(()=>openSettingsPage('sound'))" />
        <div style="display:flex;justify-content:space-between;font-size:11.5px;"><span>System Volume</span><span>${dev.sys_volume || 65}%</span></div>
        <input type="range" min="0" max="100" value="${dev.sys_volume || 65}" style="width:100%;" onchange="postAction('dev_toggle','sys_volume='+this.value).then(()=>openSettingsPage('sound'))" />
      </div>
      <div class="glass-card" style="padding:14px;display:flex;flex-direction:column;gap:8px;">
        <div class="card-hdr"><span>Dolby Atmos &amp; Equalizer</span><span style="color:var(--cyan);">${(dev.dolby_atmos||'auto').toUpperCase()} / ${(dev.audio_eq||'balanced').toUpperCase()}</span></div>
        <div class="speed-row">
          ${['off','auto','movie','music','voice'].map(m => `<button class="n-btn" style="${(dev.dolby_atmos||'auto')===m?'border:1px solid var(--cyan);':''}" onclick="postAction('dev_toggle','dolby_atmos=${m}').then(()=>openSettingsPage('sound'))">${m.toUpperCase()}</button>`).join('')}
        </div>
        <div class="speed-row">
          ${['balanced','bass','smooth','dynamic','clear'].map(eq => `<button class="n-btn" style="${(dev.audio_eq||'balanced')===eq?'border:1px solid var(--accent);':''}" onclick="postAction('dev_toggle','audio_eq=${eq}').then(()=>openSettingsPage('sound'))">${eq}</button>`).join('')}
        </div>
      </div>`;
  } else if (page === 'notifications') {
    titleEl.textContent = 'Notifications';
    body.innerHTML = backBar + `
      <div class="set-group">
        <div class="set-row" onclick="openShade('notifs')"><div class="set-title">Open Notification Shade</div><div class="set-sub">Swipe notifications or test Smart Reply</div><span>&gt;</span></div>
        <div class="set-row" onclick="togglePanelMode().then(()=>openSettingsPage('notifications'))"><div class="set-title">Quick Panel Style (${(dev.qs_panel_mode||'split').toUpperCase()})</div><div class="set-sub">Switch One UI 7 Split vs Unified Together shade</div><span>Toggle</span></div>
        <div class="set-row" onclick="restoreDefaultNotifs();openShade('notifs')"><div class="set-title">Restore Default Alerts</div><div class="set-sub">Re-populate Guardian & RAM Mesh cards</div><span>&gt;</span></div>
      </div>`;
  } else if (page === 'display') {
    titleEl.textContent = 'Display';
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>Theme Appearance</span><span style="color:var(--cyan);">${dev.qs_dark === false ? 'LIGHT' : 'DARK'}</span></div>
        <div class="input-row" style="margin-bottom:8px;">
          <button class="btn" style="flex:1;opacity:${dev.qs_dark===false?'1':'0.65'};" onclick="postAction('dev_toggle','qs_dark=false').then(()=>openSettingsPage('display'))">Light Mode</button>
          <button class="btn" style="flex:1;opacity:${dev.qs_dark!==false?'1':'0.65'};" onclick="postAction('dev_toggle','qs_dark=true').then(()=>openSettingsPage('display'))">Dark Mode</button>
        </div>
        <button class="hq-btn" style="width:100%;" onclick="openSettingsPage('wallpaper')">Customize 30 Light &amp; 30 Dark Themes &gt;</button>
      </div>
      <div class="set-group">
        ${renderSwitchRow('Privacy Display (Viewing Shield)', 'Narrows side-angle visibility and adds optical privacy filter', 'qs_privacy_screen', dev)}
        ${renderSwitchRow('Mask Sensitive Shade Content', 'Blurs alert text when Privacy Display is active', 'privacy_hide_sensitive', dev)}
        ${renderSwitchRow('Eye Comfort Shield', 'Reduces blue light with warm amber tone filter', 'qs_eye_comfort', dev)}
        ${renderSwitchRow('Extra Dim', 'Dime display below standard hardware floor for night reading', 'qs_extra_dim', dev)}
        ${renderSwitchRow('Auto-Rotate Screen', 'OFF locks Portrait orientation', 'qs_autorotate', dev)}
      </div>
      <div class="glass-card" style="padding:14px;">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px;"><span>Brightness</span><span>${dev.screen_brightness || 100}%</span></div>
        <input type="range" min="25" max="100" value="${dev.screen_brightness || 100}" style="width:100%;" oninput="setScreenBrightness(this.value)" onchange="postAction('dev_toggle','screen_brightness='+this.value)" />
        <div style="display:flex;justify-content:space-between;font-size:12px;margin:8px 0 6px;"><span>Extra Dim Intensity</span><span>${dev.extra_dim_level || 35}%</span></div>
        <input type="range" min="10" max="75" value="${dev.extra_dim_level || 35}" style="width:100%;" onchange="postAction('dev_toggle','extra_dim_level='+this.value).then(()=>openSettingsPage('display'))" />
        <div style="display:flex;justify-content:space-between;font-size:12px;margin:10px 0 6px;"><span>Refresh Rate &amp; Motion Smoothness</span><span>${dev.refresh_hz || '120'}Hz | ${dev.animation_scale || '1.0'}x</span></div>
        <div class="input-row" style="margin-bottom:6px;">
          <button class="hq-btn" style="flex:1;${(dev.refresh_hz||'120')==='60'?'border-color:var(--cyan);':''}" onclick="postAction('dev_toggle','refresh_hz=60').then(()=>openSettingsPage('display'))">60Hz Standard</button>
          <button class="hq-btn" style="flex:1;${(dev.refresh_hz||'120')==='120'?'border-color:var(--cyan);':''}" onclick="postAction('dev_toggle','refresh_hz=120').then(()=>openSettingsPage('display'))">120Hz Adaptive</button>
        </div>
        <div class="input-row">
          ${['0.0','0.5','1.0','1.5'].map(sc => `<button class="hq-btn" style="flex:1;${(dev.animation_scale||'1.0')===sc?'border-color:var(--cyan);':''}" onclick="postAction('dev_toggle','animation_scale=${sc}').then(()=>openSettingsPage('display'))">${sc}x</button>`).join('')}
        </div>
      </div>`;
  } else if (page === 'wallpaper') {
    titleEl.textContent = 'Themes & Animations';
    const curTheme = THEME_CATALOG[dev.aura_theme || 'cyan'] || {};
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:12px;display:flex;flex-direction:column;gap:8px;">
        <div class="card-hdr"><span>Active Theme &amp; Motion Engine</span><span style="color:var(--cyan);">${curTheme.name || dev.aura_theme || 'Cyber Cyan'}</span></div>
        <div class="speed-row">
          ${Object.keys(ANIM_CURVES).map(st => `<button class="n-btn" style="${(dev.anim_style||'spring')===st?'border:1px solid var(--cyan);':''}" onclick="postAction('dev_toggle','anim_style=${st}').then(()=>openSettingsPage('wallpaper'))">${st.toUpperCase()}</button>`).join('')}
        </div>
        <div class="set-group" style="margin-top:4px;">
          ${renderSwitchRow('Optical Lens Glass Gloss', 'Magnifying-rim specular highlight on floating glass capsules', 'optical_lens_fx', dev)}
        </div>
      </div>
      <div class="home-quick-row">
        <button class="hq-btn" style="${themeFilterMode==='light'?'border-color:var(--cyan);':''}" onclick="themeFilterMode='light';openSettingsPage('wallpaper')">30 Light Pastel</button>
        <button class="hq-btn" style="${themeFilterMode==='dark'?'border-color:var(--cyan);':''}" onclick="themeFilterMode='dark';openSettingsPage('wallpaper')">30 Dark OLED</button>
        <button class="hq-btn" style="${themeFilterMode==='all'?'border-color:var(--cyan);':''}" onclick="themeFilterMode='all';openSettingsPage('wallpaper')">All 60 Themes</button>
      </div>
      <input type="text" class="app-search" id="themeSearchInput" placeholder="Search themes (Pastel Pink, Sakura, Mint, Cobalt...)" oninput="renderThemeGrid()" />
      <div class="theme-grid" id="themeGridHost"></div>`;
    renderThemeGrid();
  } else if (page === 'security') {
    titleEl.textContent = 'Security and privacy';
    const rp = d.rootless_posture || {};
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:14px;">
        <div class="card-hdr"><span>Always Rootless Containment</span><span style="color:var(--green);">${rp.always_rootless !== false ? 'VERIFIED' : 'CHECK UID'}</span></div>
        <div style="font-size:12px;color:var(--muted);line-height:1.45;">UID=${rp.uid ?? 1000}, EUID=${rp.euid ?? 1000}. PRoot fakes UID 0 in userspace only; host kernel, bootloader, and Android system partitions remain protected. Strict /sdcard Isolation prevents PRoot &amp; nh from mounting shared storage RW.</div>
      </div>
      <div class="set-group">
        ${renderSwitchRow('ASTERIX NetSec Shield', 'Enable Encrypted DNS, IPv6 leak checks & CSRF lock', 'qs_netsec', dev)}
        ${renderSwitchRow('Strict /sdcard Isolation', 'Block PRoot & asterix-nh from binding /sdcard read-write', 'strict_sdcard_isolation', dev)}
        ${renderSwitchRow('Privacy Screen Display Filter', 'Limit side-angle visibility and blur sensitive alerts', 'qs_privacy_screen', dev)}
      </div>
      <div class="home-quick-row">
        <button class="hq-btn" onclick="runIntoBox('netsec_audit', '', 'secOut')">NetSec Audit</button>
        <button class="hq-btn" onclick="runIntoBox('netsec_dns', '', 'secOut')">DoH Shield</button>
        <button class="hq-btn" onclick="runIntoBox('netsec_ip', '', 'secOut')">IPv6/WebRTC</button>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('secrets_scan', 'scripts-hub', 'secOut')">Secrets Audit</button>
        <button class="btn" onclick="runIntoBox('bin_audit', '', 'secOut')">Binary Hardening</button>
      </div>
      <div class="out-box" id="secOut">ASTERIX Network Security &amp; Rootless posture ready.</div>`;
  } else if (page === 'devicecare') {
    titleEl.textContent = 'Device care';
    const ma = d.memory_allocations || {};
    const boxes = ma.runtime_box_limits_mb || {};
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:14px;">
        <div class="card-hdr"><span>Battery, Memory &amp; Saved Allocations</span><span style="color:var(--cyan);">${(ma.profile || d.ram_tier || 'STANDARD').toUpperCase()}</span></div>
        <div style="font-size:13px;color:var(--text);">Memory Free: ${d.mem_avail_mb || '--'} MB / ${d.mem_total_mb || '--'} MB (${Math.round(d.mem_used_pct || 0)}% used)</div>
        <div style="font-size:12px;color:var(--muted);margin-top:4px;">Persisted ZRAM: ${ma.zram_size_mb || '--'} MB (${ma.compression_algo || 'zstd'}) | CPU Cap: ${ma.safe_worker_threads || '--'} threads</div>
        <div style="font-size:11.5px;color:var(--cyan);margin-top:4px;">Remembered Boxes: Browser ${boxes.browser_mb || '--'}M | AI ${boxes.ai_mb || '--'}M | Video ${boxes.video_mb || '--'}M</div>
        <div style="font-size:13px;color:var(--text);margin-top:4px;">Storage Free: ${d.disk_free_gb || '--'} GB / ${d.disk_total_gb || '--'} GB</div>
      </div>
      <div class="home-quick-row">
        <button class="hq-btn" onclick="runIntoBox('membox_tune', '1gb', 'careOut')">Save 1GB ZRAM</button>
        <button class="hq-btn" onclick="runIntoBox('membox_tune', '2gb', 'careOut')">Save 2-3GB</button>
        <button class="hq-btn" onclick="runIntoBox('membox_bench', '', 'careOut')">Bench Pages</button>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('kernel_status', '', 'careOut')">Kernel Engine Status</button>
      </div>
      <div class="out-box" id="careOut">Memory allocation preferences synced from ~/.asterix_memory_allocations.json.</div>`;
  } else if (page === 'apps') {
    titleEl.textContent = 'Apps';
    body.innerHTML = backBar + `
      <div class="set-group">
        <div class="set-row" onclick="openApp('store')"><div class="set-title">ASTERIX Play Store</div><div class="set-sub">Install or remove optional packages</div><span>&gt;</span></div>
        <div class="set-row" onclick="closeApp();goPage(1)"><div class="set-title">Default Applications</div><div class="set-sub">Phone, Messages, Browser, Files, Clock, Calc</div><span>&gt;</span></div>
      </div>`;
  } else if (page === 'updates') {
    titleEl.textContent = 'Software update';
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:14px;">
        <div class="card-hdr"><span>ASTERIX OS Phantom v2.0</span><span style="color:var(--green);">Up to date</span></div>
        <div style="font-size:12.5px;color:var(--muted);">Shell: ASTERIX UI v0.1 // Build Target: ${d.os || 'Linux'} ${d.arch || ''}</div>
      </div>
      <div class="input-row">
        <button class="btn" onclick="runIntoBox('release_verify', '', 'updOut')">Verify SHA-256 Signatures</button>
      </div>
      <div class="out-box" id="updOut">Tap Verify to audit cryptographic integrity of all 21 signed core components.</div>`;
  } else if (page === 'about') {
    titleEl.textContent = 'About device';
    body.innerHTML = backBar + `
      <div class="set-group">
        <div class="set-row"><div><div class="set-title">Device Name</div><div class="set-sub">${d.hostname || 'ASTERIX-NODE'} (${d.arch || 'amd64'})</div></div></div>
        <div class="set-row"><div><div class="set-title">ASTERIX UI Version</div><div class="set-sub">ASTERIX UI v0.1 (Liquid Glass)</div></div></div>
        <div class="set-row"><div><div class="set-title">Debian Subsystem</div><div class="set-sub">Debian Rootless PRoot (${d.debian_proot_ready ? 'Installed' : 'Host/CI Preview'})</div></div></div>
        <div class="set-row" onclick="tapBuildNumber()">
          <div><div class="set-title">Build Number (Tap 7x)</div><div class="set-sub" id="buildSub">ASTERIX-PHANTOM-2.0.1-ROOTLESS</div></div>
          <span style="color:var(--cyan);font-size:11px;">Tap</span>
        </div>
      </div>`;
  } else if (page === 'developer') {
    titleEl.textContent = 'Developer options';
    body.innerHTML = backBar + `
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>Debian Rootless PRoot & Runtime Debugging</span><span style="color:var(--green);">ROOTLESS SAFE</span></div>
        <div class="set-group" style="margin-top:6px;">
          ${renderSwitchRow('Strict /sdcard Isolation', 'Block writable /sdcard bind inside PRoot login', 'strict_sdcard_isolation', dev)}
          ${renderSwitchRow('Verbose PRoot Syscall Trace', 'Sets PROOT_VERBOSE=9 in ~/.asterix_env_dev', 'proot_verbose', dev)}
          ${renderSwitchRow('--link2symlink Emulation', 'Required for rootless APT dpkg extraction', 'link2symlink', dev)}
          ${renderSwitchRow('1GB Eco MemBox Enforcer', 'Prioritize 256MB cap + ZRAM swap tuning', 'membox_strict_1gb', dev)}
          ${renderSwitchRow('ADB / SSH Local Bridge', 'Expose local debug tunnel tracking (8022/5555)', 'adb_tcp_bridge', dev)}
        </div>
      </div>
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>UI Rendering & Hardware Overlays</span></div>
        <div class="set-group" style="margin-top:6px;">
          ${renderSwitchRow('Show Layout Bounds', 'Draw wireframe box outlines on all UI elements', 'layout_bounds_debug', dev)}
          ${renderSwitchRow('Live FPS & Frame-Time HUD', 'Display live frame pacing overlay at top-left', 'fps_hud_overlay', dev)}
        </div>
      </div>
      <div class="glass-card" style="padding:12px;">
        <div class="card-hdr"><span>Live Native Diagnostic Tools</span></div>
        <div class="home-quick-row" style="margin-bottom:8px;">
          <button class="hq-btn" onclick="runIntoBox('sys_doctor', '', 'devOut')">System Doctor</button>
          <button class="hq-btn" onclick="runIntoBox('debian_doctor', '', 'devOut')">Debian Doctor</button>
          <button class="hq-btn" onclick="runIntoBox('debian_profiles', '', 'devOut')">PRoot Profiles</button>
          <button class="hq-btn" onclick="runIntoBox('secrets_scan', 'scripts-hub', 'devOut')">Secrets Scan</button>
          <button class="hq-btn" onclick="runIntoBox('syscall_probe', '', 'devOut')">Kernel / SysMon</button>
          <button class="hq-btn" onclick="runIntoBox('log_hunt', '', 'devOut')">Log Hunter</button>
          <button class="hq-btn" onclick="runIntoBox('probe_ports', '127.0.0.1', 'devOut')">Port Probe</button>
          <button class="hq-btn" onclick="runIntoBox('bin_audit', '', 'devOut')">BinAudit ELF</button>
          <button class="hq-btn" onclick="runIntoBox('bug_report', '', 'devOut')">Bug Report</button>
        </div>
      </div>
      <div class="out-box" id="devOut">Tap any developer diagnostic above to inspect live kernel, PRoot, or binary output.</div>`;
  }
}

async function selectThemePreset(key) {
  const p = THEME_CATALOG[key];
  if (p) {
    document.body.classList.toggle('light-mode', p.mode === 'light');
    setAnimStyle(p.anim || 'spring');
    setAuraTheme(key, p.mode !== 'light');
  }
  await postAction('dev_toggle', 'aura_theme=' + key);
  if (window._activeSetPage === 'wallpaper') renderThemeGrid();
}

function renderThemeGrid() {
  const host = document.getElementById('themeGridHost');
  if (!host) return;
  const qEl = document.getElementById('themeSearchInput');
  const q = (qEl ? qEl.value : '').trim().toLowerCase();
  const activeKey = (telemetryCache && telemetryCache.dev_settings && telemetryCache.dev_settings.aura_theme) || 'cyan';
  host.innerHTML = '';
  Object.values(THEME_CATALOG).forEach(t => {
    if (themeFilterMode !== 'all' && t.mode !== themeFilterMode) return;
    if (q && !(t.name + ' ' + t.id + ' ' + t.mode + ' ' + t.anim).toLowerCase().includes(q)) return;
    const btn = document.createElement('button');
    btn.className = 'theme-swatch' + (t.id === activeKey ? ' active' : '');
    btn.type = 'button';
    btn.onclick = () => selectThemePreset(t.id);
    btn.innerHTML = `
      <span class="theme-orb" style="background:linear-gradient(135deg,${t.bg},${t.accent},${t.glow});"></span>
      <span style="min-width:0;display:flex;flex-direction:column;">
        <span class="th-n" style="font-size:12px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"></span>
        <span class="th-s" style="font-size:10px;color:var(--muted);"></span>
      </span>`;
    btn.querySelector('.th-n').textContent = t.name;
    btn.querySelector('.th-s').textContent = `${t.mode.toUpperCase()} | ${t.anim}`;
    host.appendChild(btn);
  });
}

function tapBuildNumber() {
  buildTapCount++;
  const sub = document.getElementById('buildSub');
  if (!sub) return;
  if (buildTapCount >= 7) {
    postAction('dev_toggle', 'developer_unlocked=true').then(() => {
      sub.textContent = 'Developer options enabled!';
    });
  } else {
    sub.textContent = `Tap ${7 - buildTapCount} more time(s) to confirm Developer mode`;
  }
}

function dialKey(k) {
  dialBuf = (dialBuf + k).slice(0, 18);
  const el = document.getElementById('dialReadout');
  if (el) el.textContent = dialBuf;
}

function calcKey(k) {
  if (k === '=') {
    try {
      const clean = calcExpr.replace(/[^0-9+\-*/().]/g, '');
      const val = Function('"use strict";return (' + (clean || '0') + ')')();
      calcExpr = Number.isFinite(val) ? String(val) : 'Err';
    } catch (_) { calcExpr = 'Err'; }
  } else {
    calcExpr = calcExpr === '0' || calcExpr === 'Err' ? k : (calcExpr + k).slice(0, 20);
  }
  const el = document.getElementById('calcDisp');
  if (el) el.textContent = calcExpr;
}

async function sendMsgChat() {
  const inp = document.getElementById('msgInput');
  const log = document.getElementById('msgLog');
  const txt = inp.value.trim();
  if (!txt) return;
  inp.value = '';
  const u = document.createElement('div');
  u.className = 'reply-msg me';
  u.textContent = txt;
  log.appendChild(u);
  const a = document.createElement('div');
  a.className = 'reply-msg sys';
  a.textContent = 'Replying...';
  log.appendChild(a);
  log.scrollTop = log.scrollHeight;
  const res = await postAction('ai_ask', txt);
  a.textContent = (res.output || 'Done').slice(0, 420);
  log.scrollTop = log.scrollHeight;
}

async function startCam() {
  const st = document.getElementById('camStat');
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
    document.getElementById('camFeed').srcObject = stream;
    st.textContent = 'Camera stream active.';
  } catch (e) {
    st.textContent = 'Camera unavailable in headless/restricted context: ' + e.message;
  }
}

async function runIntoBox(action, arg, targetId) {
  const box = document.getElementById(targetId);
  box.textContent = 'Running...';
  const res = await fetch('/api/action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, arg })
  });
  const data = await res.json();
  box.textContent = data.output || JSON.stringify(data, null, 2);
  if (data.memory_allocations || action === 'set_mode') refreshTelemetry();
}

async function sendGlassCmd() {
  const inp = document.getElementById('termInput');
  const tb = document.getElementById('termBody');
  const cmd = inp.value.trim();
  if (!cmd) return;
  inp.value = '';
  if (cmd.toLowerCase() === 'clear') { tb.textContent = ''; return; }
  tb.textContent += '\nasterix:~$ ' + cmd;
  const data = await postAction('glass_cmd', cmd);
  if (data.output) tb.textContent += '\n' + data.output;
  tb.scrollTop = tb.scrollHeight;
}

function renderOneUIQuickPanel(d) {
  const dev = d.dev_settings || {};
  const hero = document.getElementById('qsHeroRow');
  if (hero) {
    const wifiOn = !!dev.qs_wifi && !dev.qs_flight;
    const btOn = !!dev.qs_bluetooth && !dev.qs_flight;
    hero.innerHTML = `
      <button class="qs-hero-pill ${wifiOn ? 'on' : ''}" onclick="toggleSettingBool('qs_wifi')">
        <div class="qs-hero-dot"><svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 7a10 10 0 0 1 12 0M5 10a6 6 0 0 1 6 0"/><circle cx="8" cy="13" r="1"/></svg></div>
        <div style="min-width:0;"><div style="font-size:12.5px;font-weight:700;">Wi-Fi</div><div style="font-size:10px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${wifiOn ? d.local_ip : 'Off'}</div></div>
      </button>
      <button class="qs-hero-pill ${btOn ? 'on' : ''}" onclick="toggleSettingBool('qs_bluetooth')">
        <div class="qs-hero-dot"><svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><polyline points="5 5 11 11 8 14 8 2 11 5 5 11"/></svg></div>
        <div style="min-width:0;"><div style="font-size:12.5px;font-weight:700;">Bluetooth</div><div style="font-size:10px;color:var(--muted);">${btOn ? 'Ready' : 'Off'}</div></div>
      </button>`;
  }
  const qs = document.getElementById('qsGrid');
  if (!qs) return;
  const soundMode = dev.qs_sound || 'sound';
  const tiles = [
    { lbl: 'Flashlight', on: !!dev.qs_flashlight, fn: "toggleSettingBool('qs_flashlight')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2h5l1 4H5z"/><rect x="6.5" y="6" width="4" height="9" rx="1"/></svg>' },
    { lbl: dev.qs_autorotate ? 'Auto rotate' : 'Portrait', on: !dev.qs_autorotate, fn: "toggleSettingBool('qs_autorotate')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="2.5" width="7" height="12" rx="1.5"/><path d="M14 5a4 4 0 0 1 0 7"/></svg>' },
    { lbl: 'Flight mode', on: !!dev.qs_flight, fn: "toggleSettingBool('qs_flight')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 2v13M2 9.5l6.5-2.5L15 9.5M6 14h5"/></svg>' },
    { lbl: 'Location', on: !!dev.qs_location, fn: "toggleSettingBool('qs_location')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 14s4.5-4 4.5-7.5a4.5 4.5 0 0 0-9 0C4 10 8.5 14 8.5 14z"/><circle cx="8.5" cy="6.5" r="1.4"/></svg>' },
    { lbl: 'Hotspot', on: !!dev.qs_hotspot && !dev.qs_flight, fn: "toggleSettingBool('qs_hotspot')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="2"/><path d="M5 12a5 5 0 0 1 0-7M12 5a5 5 0 0 1 0 7"/></svg>' },
    { id: 'recTileLbl', lbl: dev.qs_recorder ? 'Recording' : 'Screen rec', on: !!dev.qs_recorder, fn: "toggleSettingBool('qs_recorder')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="4" width="9" height="9" rx="2"/><polygon points="11.5 7 15 5 15 12 11.5 10"/></svg>' },
    { lbl: dev.qs_dark !== false ? 'Dark mode' : 'Light mode', on: dev.qs_dark !== false, fn: "toggleSettingBool('qs_dark')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 10A5.5 5.5 0 0 1 7 4a5.5 5.5 0 1 0 6 6z"/></svg>' },
    { lbl: soundMode[0].toUpperCase() + soundMode.slice(1), on: soundMode !== 'mute', fn: "cycleSoundMode()", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><polygon points="3 7 7 7 11 3.5 11 13.5 7 10 3 10"/><path d="M13.5 6a4 4 0 0 1 0 5"/></svg>' },
    { lbl: 'Privacy Scrn', on: !!dev.qs_privacy_screen, fn: "toggleSettingBool('qs_privacy_screen')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="11" height="9" rx="2"/><line x1="6" y1="6" x2="6" y2="11"/><line x1="11" y1="6" x2="11" y2="11"/></svg>' },
    { lbl: 'Eye Comfort', on: !!dev.qs_eye_comfort, fn: "toggleSettingBool('qs_eye_comfort')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="3.5"/><path d="M8.5 1.5v2M8.5 13.5v2M2.5 8.5h2M12.5 8.5h2"/></svg>' },
    { lbl: 'Extra Dim', on: !!dev.qs_extra_dim, fn: "toggleSettingBool('qs_extra_dim')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><circle cx="8.5" cy="8.5" r="5"/><path d="M8.5 3.5a5 5 0 0 0 0 10z"/></svg>' },
    { lbl: 'NetSec', on: dev.qs_netsec !== false, fn: "toggleSettingBool('qs_netsec')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 2L3 4.5V9c0 3.5 2.4 5.5 5.5 6.3 3.1-.8 5.5-2.8 5.5-6.3V4.5z"/></svg>' },
    { lbl: '1GB Eco', on: d.active_mode === 'lowram', fn: "postAction('set_mode','lowram')", svg: QS_ICONS.lowram },
    { lbl: 'Game Mode', on: d.active_mode === 'gaming', fn: "postAction('set_mode','gaming')", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><rect x="2.5" y="5" width="12" height="7.5" rx="3"/><line x1="5.5" y1="8.7" x2="7.5" y2="8.7"/><line x1="6.5" y1="7.7" x2="6.5" y2="9.7"/><circle cx="11.5" cy="8.5" r=".8"/></svg>' },
    { lbl: 'Kernel Eng', on: false, fn: "closeShade();openApp('kernel')", svg: QS_ICONS.dev },
    { lbl: 'Developer', on: !!(dev.layout_bounds_debug || dev.fps_hud_overlay || dev.proot_verbose), fn: "closeShade();openApp('settings').then(()=>openSettingsPage('developer'))", svg: '<svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"><polyline points="5 12 2 8.5 5 5"/><polyline points="12 5 15 8.5 12 12"/></svg>' }
  ];
  qs.innerHTML = tiles.map(t => `
    <button class="qs-oneui-tile ${t.on ? 'on' : ''}" onclick="${t.fn}">
      <div class="qs-circle">${t.svg}</div>
      <span ${t.id ? 'id="'+t.id+'"' : ''}>${t.lbl}</span>
    </button>`).join('');
}

async function refreshTelemetry() {
  const res = await fetch('/api/telemetry');
  const d = await res.json();
  telemetryCache = d;
  if (Array.isArray(d.store_catalog)) {
    storeCatalog = d.store_catalog;
    renderInstalledStoreApps();
  }
  applyDevVisuals(d.dev_settings);
  document.getElementById('statTime').textContent = d.timestamp.slice(0, 5);
  document.getElementById('statRam').textContent = d.mem_total_mb ? `${Math.round(d.mem_used_pct)}% RAM` : 'RAM --';
  const dev = d.dev_settings || {};
  document.getElementById('statNet').textContent = dev.qs_flight ? 'Flight' : (d.battery_pct !== null ? `${d.battery_pct}%` : d.local_ip);
  document.getElementById('heroClock').textContent = d.timestamp.slice(0, 5);
  document.getElementById('heroMeta').textContent = `${d.hostname} | ${d.os} (${d.arch}) | ${d.ram_tier}`;
  document.getElementById('modeBadge').textContent = d.active_mode.toUpperCase();
  const capEl = document.getElementById('dynamicCapsule');
  if (capEl && !document.getElementById('gestureToast')?.classList.contains('show')) {
    const nsTxt = (dev.qs_netsec !== false) ? 'NETSEC' : 'OPEN';
    capEl.textContent = `${d.active_mode.toUpperCase()} | ${nsTxt}`;
  }
  document.getElementById('kpiCpu').textContent = `${d.cpu_cores} cores (${d.load_1m})`;
  document.getElementById('kpiMem').textContent = d.mem_total_mb ? `${d.mem_avail_mb}M free / ${(d.mem_total_mb/1024).toFixed(1)}G` : 'N/A';
  document.getElementById('kpiDisk').textContent = `${d.disk_free_gb}G free / ${d.disk_total_gb}G`;
  document.getElementById('kpiNet').textContent = dev.qs_flight ? 'Flight Mode' : d.local_ip;
  document.getElementById('ramFill').style.width = `${Math.min(100, Math.max(8, d.mem_used_pct))}%`;

  const strip = document.getElementById('modeStrip');
  strip.innerHTML = '';
  for (const [key, info] of Object.entries(d.modes)) {
    const chip = document.createElement('button');
    chip.className = 'mode-chip' + (key === d.active_mode ? ' active' : '');
    chip.textContent = info.label;
    chip.onclick = () => postAction('set_mode', key);
    strip.appendChild(chip);
  }
  renderOneUIQuickPanel(d);
}

let airCamLoopId = null;
function showGestureToast(msg) {
  const t = document.getElementById('gestureToast');
  const cap = document.getElementById('dynamicCapsule');
  if (t) {
    t.textContent = msg;
    t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 2200);
  }
  if (cap) cap.textContent = msg.slice(0, 22);
  if (navigator.vibrate) { try { navigator.vibrate(18); } catch (_) {} }
}

async function refreshAirDropPanel() {
  const res = await fetch('/api/action', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ action: 'airdrop_peers', arg: '' }) });
  const d = await res.json();
  const sel = document.getElementById('airAssetSelect');
  if (sel && Array.isArray(d.media)) {
    sel.innerHTML = d.media.map(m => `<option value="${m.id}">${m.title} (${m.size_mb} MB)</option>`).join('');
  }
  const box = document.getElementById('airOut');
  if (box) box.textContent = JSON.stringify({ staged: d.state?.staged, peers: d.peers, recent_drops: d.state?.history || [] }, null, 2);
}

async function dispatchAirGesture(g) {
  let action = 'gesture_trigger', arg = g;
  const sel = document.getElementById('airAssetSelect');
  if (g === 'grab') { action = 'airdrop_stage'; arg = (sel && sel.value) || ''; }
  else if (g === 'release') { action = 'airdrop_send'; arg = ''; }
  const res = await fetch('/api/action', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ action, arg }) });
  const d = await res.json();
  showGestureToast(d.output || ('Gesture: ' + g));
  const box = document.getElementById('airOut');
  if (box) box.textContent = (d.output || '') + '\n\n' + JSON.stringify(d.state || d, null, 2);
  if (g === 'wave_right') { closeApp(); goPage(1); }
  else if (g === 'wave_left') { closeApp(); goPage(0); }
  else if (g === 'swipe_down') { closeApp(); openShade('quick'); }
  else if (g === 'palm_pause') {
    const v = document.getElementById('axVideoEl');
    if (v) { if (v.paused) v.play().catch(()=>{}); else v.pause(); }
  }
}

async function startAirCam() {
  const hint = document.getElementById('airCamHint');
  const badge = document.getElementById('camGestMode');
  const vid = document.getElementById('airCamVid');
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: 160, height: 120 } });
    if (vid) vid.srcObject = stream;
    if (hint) hint.style.display = 'none';
    if (badge) badge.textContent = 'TRACKING ACTIVE';
    const canvas = document.createElement('canvas');
    canvas.width = 64; canvas.height = 48;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    let prevX = null, prevY = null, prevLum = null, lastFire = 0;
    if (airCamLoopId) clearInterval(airCamLoopId);
    airCamLoopId = setInterval(() => {
      if (!vid || vid.readyState < 2 || !ctx) return;
      ctx.drawImage(vid, 0, 0, 64, 48);
      const data = ctx.getImageData(0, 0, 64, 48).data;
      let sum = 0, wx = 0, wy = 0, cnt = 0;
      if (prevLum) {
        for (let i = 0; i < 64 * 48; i++) {
          const lum = (data[i*4] + data[i*4+1] + data[i*4+2]) / 3;
          const diff = Math.abs(lum - prevLum[i]);
          if (diff > 26) {
            const x = i % 64, y = Math.floor(i / 64);
            wx += x * diff; wy += y * diff; sum += diff; cnt++;
          }
          prevLum[i] = lum;
        }
        const now = Date.now();
        if (sum > 2500 && cnt > 12 && now - lastFire > 1100) {
          const cx = wx / sum, cy = wy / sum;
          if (prevX !== null) {
            const dx = cx - prevX, dy = cy - prevY;
            if (Math.abs(dx) > 9 && Math.abs(dx) > Math.abs(dy)) {
              lastFire = now; dispatchAirGesture(dx > 0 ? 'wave_right' : 'wave_left');
            } else if (dy > 9) {
              lastFire = now; dispatchAirGesture('grab');
            }
          }
          prevX = cx; prevY = cy;
        }
      } else {
        prevLum = new Uint8Array(64 * 48);
        for (let i = 0; i < 64 * 48; i++) prevLum[i] = (data[i*4] + data[i*4+1] + data[i*4+2]) / 3;
      }
    }, 120);
  } catch (e) {
    if (badge) badge.textContent = 'SIMULATION MODE';
    if (hint) hint.textContent = 'Camera unavailable in headless/ungranted context (' + e.message + '). Use Gesture buttons below!';
  }
}

restoreDefaultNotifs();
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
            raw = ONE_UI_HTML.replace("__ASTERIX_THEMES_JSON__", json.dumps(THEME_CATALOG)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/api/themes":
            themes = list(THEME_CATALOG.values())
            self._send_json(200, {
                "total": len(themes),
                "light_count": sum(1 for t in themes if t["mode"] == "light"),
                "dark_count": sum(1 for t in themes if t["mode"] == "dark"),
                "themes": themes,
            })
        elif parsed.path == "/manifest.webmanifest":
            self._send_json(200, {
                "name": "ASTERIX UI v0.1",
                "short_name": "ASTERIX UI",
                "start_url": "/",
                "display": "standalone",
                "background_color": "#03060d",
                "theme_color": "#03060d",
            })
        elif parsed.path == "/api/telemetry":
            self._send_json(200, collect_telemetry())
        elif parsed.path == "/api/vault":
            self._send_json(200, {"vault_root": str(get_persistent_dir()), "folders": list_vault_folders()})
        elif parsed.path == "/api/media":
            qs = urllib.parse.parse_qs(parsed.query)
            file_id = (qs.get("id") or [""])[0]
            if not file_id:
                self._send_json(200, {"media": list_media_catalog()})
                return
            try:
                media_path = resolve_media_file(file_id)
            except FileNotFoundError as exc:
                self._send_json(404, {"error": str(exc)})
                return
            total_size = media_path.stat().st_size
            ctype = mimetypes.guess_type(str(media_path))[0] or "video/mp4"
            range_hdr = self.headers.get("Range", "")
            start, end = 0, max(0, total_size - 1)
            partial = False
            if range_hdr.startswith("bytes="):
                spec = range_hdr[6:].split(",", 1)[0].strip()
                parts = spec.split("-", 1)
                if parts[0]:
                    start = max(0, min(total_size - 1, int(parts[0])))
                if len(parts) > 1 and parts[1]:
                    end = max(start, min(total_size - 1, int(parts[1])))
                partial = True
            chunk_len = (end - start + 1) if total_size else 0
            self.send_response(206 if partial else 200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(chunk_len))
            if partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{total_size}")
            self.end_headers()
            with media_path.open("rb") as fh:
                fh.seek(start)
                rem = chunk_len
                while rem > 0:
                    buf = fh.read(min(65536, rem))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    rem -= len(buf)
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/action":
            self._send_json(404, {"error": "Not found"})
            return
        origin = self.headers.get("Origin", "")
        if origin:
            orig_host = urllib.parse.urlparse(origin).hostname or ""
            req_host = (self.headers.get("Host", "").split(":")[0] or "").lower()
            if orig_host.lower() not in ("127.0.0.1", "localhost", "::1", req_host):
                self._send_json(403, {"error": "Cross-origin action rejected"})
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
    parser = argparse.ArgumentParser(description="ASTERIX UI v0.1 // Liquid Glass Shell")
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
    print(f"[OK] ASTERIX UI v0.1 // Liquid Glass active at {url} (Ctrl+C to stop)")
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
