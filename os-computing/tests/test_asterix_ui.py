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
    assert "Play Store" in text
    assert "Default Apps" in text


def test_asterix_ui_play_store_default_and_optional_install(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("asterix_ui_server", str(UI_SERVER))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    orig_store_file = mod.STORE_STATE_FILE
    orig_dev_file = mod.DEV_STATE_FILE
    try:
        mod.STORE_STATE_FILE = tmp_path / "store_apps.json"
        mod.DEV_STATE_FILE = tmp_path / "dev_settings.json"
        catalog = mod.get_store_catalog()
        by_id = {c["id"]: c for c in catalog}
        assert "telegram" in by_id
        assert by_id["telegram"]["installed"] is False

        res_in = mod.toggle_store_app("telegram", True)
        assert res_in["ok"] is True
        assert "telegram" in res_in["installed"]

        res_out = mod.toggle_store_app("telegram", False)
        assert res_out["ok"] is True
        assert "telegram" not in res_out["installed"]

        # Verify One UI Settings & Developer Options persistence
        d0 = mod.get_dev_settings()
        assert d0["strict_sdcard_isolation"] is True
        assert mod.set_dev_setting("proot_verbose", True)["dev_settings"]["proot_verbose"] is True
        assert mod.set_dev_setting("layout_bounds_debug", True)["dev_settings"]["layout_bounds_debug"] is True
        res_flight = mod.set_dev_setting("qs_flight", True)
        assert res_flight["dev_settings"]["qs_flight"] is True
        assert res_flight["dev_settings"]["qs_wifi"] is False
    finally:
        mod.STORE_STATE_FILE = orig_store_file
        mod.DEV_STATE_FILE = orig_dev_file


def test_asterix_ui_oneui_settings_and_quick_panel_markup():
    text = UI_SERVER.read_text(encoding="utf-8", errors="ignore")
    for label in [
        "Connections", "Modes and routines", "Sounds and vibration",
        "Display", "Wallpaper and style", "Security and privacy",
        "Device care", "Software update", "About device", "Developer options",
        "Wi-Fi", "Bluetooth", "Flashlight", "Flight mode", "Location", "Screen rec",
        "Game Mode", "cpu_overload_guard"
    ]:
        assert label in text, f"Missing One UI Settings/QS label: {label}"


def test_asterix_ui_gaming_mode_cpu_guard():
    res = subprocess.run(
        [sys.executable, str(UI_SERVER), "mode", "gaming"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    assert res.returncode == 0
    data = json.loads(res.stdout)
    assert data["ok"] is True
    assert data["mode"] == "gaming"
    gs = data["gaming_engine_state"]
    assert gs["cpu_overload_guard"] is True
    if gs["total_cores"] >= 2:
        assert gs["safe_worker_threads"] < gs["total_cores"]


def test_asterix_ui_video_player_memory_rootless_and_netsec(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("asterix_ui_server", str(UI_SERVER))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # 1. Video catalog & traversal protection
    media = mod.run_quick_action("media_list", "")
    assert media["ok"] is True
    assert len(media["media"]) >= 1
    first_clip = mod.resolve_media_file(media["media"][0]["id"])
    assert first_clip.is_file()
    try:
        mod.resolve_media_file("../ax-membox.py")
        assert False, "Expected FileNotFoundError for path traversal"
    except FileNotFoundError:
        pass

    # 2. Persistent memory allocation, Light/Dark, Privacy Display, Audio & Split Quick Panel
    orig_mem = mod.MEM_ALLOC_FILE
    orig_dev = mod.DEV_STATE_FILE
    try:
        mod.MEM_ALLOC_FILE = tmp_path / "mem_alloc.json"
        mod.DEV_STATE_FILE = tmp_path / "dev_settings.json"
        saved = mod.save_memory_allocation("1gb", source="test", boxes={"browser_mb": 300, "video_mb": 180})
        assert saved["runtime_box_limits_mb"]["video_mb"] == 180
        reloaded = mod.get_memory_allocations()
        assert reloaded["profile"] == "1gb"
        assert reloaded["runtime_box_limits_mb"]["browser_mb"] == 300

        assert mod.set_dev_setting("qs_dark", False)["dev_settings"]["qs_dark"] is False
        assert mod.set_dev_setting("qs_privacy_screen", True)["dev_settings"]["qs_privacy_screen"] is True
        assert mod.set_dev_setting("qs_eye_comfort", True)["dev_settings"]["qs_eye_comfort"] is True
        assert mod.set_dev_setting("qs_panel_mode", "together")["dev_settings"]["qs_panel_mode"] == "together"
        assert mod.set_dev_setting("media_volume", "64")["dev_settings"]["media_volume"] == "64"
        assert mod.set_dev_setting("dolby_atmos", "movie")["dev_settings"]["dolby_atmos"] == "movie"
    finally:
        mod.MEM_ALLOC_FILE = orig_mem
        mod.DEV_STATE_FILE = orig_dev

    # 3. Kernel Engine & ASTERIX NetSec audits + strict rootless nh check
    k_res = mod.run_quick_action("kernel_status", "")
    assert k_res["ok"] is True
    assert k_res["kernel"]["c_kernel_utilities_count"] >= 12
    n_res = mod.run_quick_action("netsec_audit", "")
    assert n_res["ok"] is True
    assert "csrf_origin_guard" in n_res["netsec"]

    # 4. Air-Grab cross-device drop & hand-gesture dispatch
    stage = mod.run_quick_action("airdrop_stage", "")
    assert stage["ok"] is True
    assert stage["state"]["staged"]["file"]
    drop = mod.run_quick_action("airdrop_send", "127.0.0.1:8080")
    assert drop["ok"] is True
    assert len(drop["state"]["history"]) >= 1
    gest = mod.run_quick_action("gesture_trigger", "palm_pause")
    assert gest["ok"] is True
    assert gest["gesture"] == "palm_pause"

    nh_txt = (REPO_ROOT / "termux-mobile" / "asterix-nh.sh").read_text(encoding="utf-8", errors="ignore")
    assert "strict_sdcard_isolation" in nh_txt
    assert "run_proot_debian" in nh_txt


def test_asterix_ui_60_themes_light_dark_and_animations(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("asterix_ui_server", str(UI_SERVER))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    light = [t for t in mod.THEME_CATALOG.values() if t["mode"] == "light"]
    dark = [t for t in mod.THEME_CATALOG.values() if t["mode"] == "dark"]
    assert len(light) == 30
    assert len(dark) == 30
    assert "pastel_pink" in mod.THEME_CATALOG

    orig_dev = mod.DEV_STATE_FILE
    try:
        mod.DEV_STATE_FILE = tmp_path / "dev_settings.json"
        r_pink = mod.set_dev_setting("aura_theme", "pastel_pink")
        assert r_pink["ok"] is True
        assert r_pink["dev_settings"]["aura_theme"] == "pastel_pink"
        assert r_pink["dev_settings"]["qs_dark"] is False

        r_dark = mod.set_dev_setting("aura_theme", "midnight_rose")
        assert r_dark["ok"] is True
        assert r_dark["dev_settings"]["qs_dark"] is True

        r_anim = mod.set_dev_setting("anim_style", "bounce")
        assert r_anim["dev_settings"]["anim_style"] == "bounce"
        r_lens = mod.set_dev_setting("optical_lens_fx", False)
        assert r_lens["dev_settings"]["optical_lens_fx"] is False
    finally:
        mod.DEV_STATE_FILE = orig_dev



