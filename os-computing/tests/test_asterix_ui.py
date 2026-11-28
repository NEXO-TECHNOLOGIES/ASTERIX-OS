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
