#!/usr/bin/env python3
"""
Unit tests for ASTERIX One UI, Debian Rootless profiles, and strict emoji hygiene.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
UI_SERVER = REPO_ROOT / "desktop-env" / "asterix-ui" / "asterix_ui_server.py"
UI_THEME_SCRIPT = REPO_ROOT / "desktop-env" / "asterix-ui" / "apply-oneui-kex.sh"
DEBIAN_MGR = REPO_ROOT / "scripts-hub" / "ax-debian-manager.py"


def test_asterix_ui_files_exist_and_zero_emojis():
    assert UI_SERVER.is_file()
    assert UI_THEME_SCRIPT.is_file()

    emoji_pattern = re.compile(
        r"[\U0001F600-\U0001F64F]|"
        r"[\U0001F300-\U0001F5FF]|"
        r"[\U0001F680-\U0001F6FF]|"
        r"[\U0001F1E0-\U0001F1FF]|"
        r"[\U00002702-\U000027B0]|"
        r"[\U0001F900-\U0001F9FF]|"
        r"[\U0001FA70-\U0001FAFF]"
    )
    for fpath in [UI_SERVER, UI_THEME_SCRIPT]:
        text = fpath.read_text(encoding="utf-8", errors="ignore")
        assert len(emoji_pattern.findall(text)) == 0, f"Forbidden emoji in {fpath.name}"


def test_asterix_ui_tui_snapshot():
    res = subprocess.run(
        [sys.executable, str(UI_SERVER), "tui"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res.returncode == 0
    assert "ASTERIX ONE UI // VIEWING HUD" in res.stdout
    assert "INTERACTION ZONE // QUICK TILES" in res.stdout


def test_asterix_ui_mode_and_sandbox_actions():
    res_mode = subprocess.run(
        [sys.executable, str(UI_SERVER), "mode", "recon"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res_mode.returncode == 0
    data = json.loads(res_mode.stdout)
    assert data["ok"] is True
    assert data["mode"] == "recon"

    res_sb = subprocess.run(
        [sys.executable, str(UI_SERVER), "sandbox", "ci_test"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res_sb.returncode == 0
    sb_data = json.loads(res_sb.stdout)
    assert sb_data["ok"] is True
    assert Path(sb_data["path"]).is_dir()

    res_shred = subprocess.run(
        [sys.executable, str(UI_SERVER), "sandbox", "shred"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res_shred.returncode == 0
    shred_data = json.loads(res_shred.stdout)
    assert shred_data["ok"] is True
    assert not Path(sb_data["path"]).exists()


def test_debian_manager_profiles_list():
    res = subprocess.run(
        [sys.executable, str(DEBIAN_MGR), "profile", "list"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res.returncode == 0
    assert "pentest" in res.stdout
    assert "forensics" in res.stdout
    assert "osint" in res.stdout


def test_ax_membox_1gb_tune_and_bench():
    membox_script = REPO_ROOT / "scripts-hub" / "ax-membox.py"
    assert membox_script.is_file()

    res_tune = subprocess.run(
        [sys.executable, str(membox_script), "tune", "--profile", "1gb"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res_tune.returncode == 0
    assert "zram0" in res_tune.stdout
    assert "vm.swappiness = 135" in res_tune.stdout

    res_bench = subprocess.run(
        [sys.executable, str(membox_script), "bench", "--size-mb", "2"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res_bench.returncode == 0
    assert "RUNTIME PAGE COMPRESSION BENCHMARK" in res_bench.stdout
    assert "Ratio:" in res_bench.stdout


def test_asterix_game_engine_and_bin_hardening():
    ext = ".exe" if sys.platform == "win32" else ""
    game_bin = REPO_ROOT / "bin" / f"asterix-game-engine{ext}"
    insp_bin = REPO_ROOT / "bin" / f"asterix-bin-inspector{ext}"
    if not game_bin.is_file() or not insp_bin.is_file():
        return

    res_phys = subprocess.run(
        [str(game_bin), "physics", "100", "30"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    assert res_phys.returncode == 0
    assert "FIXED-TIMESTEP 3D PHYSICS SOLVER" in res_phys.stdout
    assert "Collisions Resolved:" in res_phys.stdout

    res_ray = subprocess.run(
        [str(game_bin), "raytrace", "64", "36"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    assert res_ray.returncode == 0
    assert "MULTI-THREADED PHONG RAYTRACER" in res_ray.stdout
    assert "MRays/sec" in res_ray.stdout

    res_insp = subprocess.run(
        [str(insp_bin), str(game_bin), "--json"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res_insp.returncode == 0
    report = json.loads(res_insp.stdout)
    assert "hardening" in report
    assert "score" in report["hardening"]


def test_asterix_ui_liquid_glass_and_glassterm():
    text = UI_SERVER.read_text(encoding="utf-8", errors="ignore")
    assert "ASTERIX UI V0.1" in text.upper()
    assert "LIQUID GLASS" in text.upper()
    assert "GLASS-TERM" in text
    assert "backdrop-filter: blur" in text

