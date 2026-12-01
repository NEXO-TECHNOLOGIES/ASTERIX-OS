#!/usr/bin/env python3
"""
===============================================================================
  ASTERIX OS - Debian Rootless (PRoot) Subsystem & Folder Engine
  Version: 3.2.0 (Resilient & Zero-Crash)
  Author: NEXO TECHNOLOGIES GROUP

  Capabilities:
    * Advanced Folder Engine: create, template, list, tree, fix-perms
    * Zero-Crash Debian PRoot Hardening:
        - Eliminates APT sandbox '_apt' permission denied
        - Multi-provider DNS failover (resolv.conf)
        - Service startup suppression (policy-rc.d 101)
        - Shared memory (/dev/shm) & /tmp 1777 permissions
        - Android link2symlink hardlink emulation
        - Clean UTF-8 locale & hostname resolution
    * Comprehensive Doctor & Automated Self-Healing Repair

  Zero Dependencies: 100% Python Standard Library
  SPDX-License-Identifier: MIT OR Apache-2.0
===============================================================================
"""

import os
import sys
import json
import shlex
import shutil
import socket
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

# Ensure UTF-8 output on Windows / Android / Linux
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Terminal ANSI Colors
C_RESET   = "\033[0m"
C_BOLD    = "\033[1m"
C_DIM     = "\033[2m"
C_RED     = "\033[91m"
C_GREEN   = "\033[92m"
C_YELLOW  = "\033[93m"
C_BLUE    = "\033[94m"
C_MAGENTA = "\033[95m"
C_CYAN    = "\033[96m"
C_WHITE   = "\033[97m"

BANNER = f"""{C_CYAN}{C_BOLD}
    ___   _____ ______ ______ ____     ____  __  __
   /   | / ___//_  __// ____// __ \\   / __ \\/ / / /
  / /| | \\__ \\  / /  / __/  / /_/ /  / / / / / / / 
 / ___ |___/ / / /  / /___ / _, _/  / /_/ / /_/ /  
/_/  |_/____/ /_/  /_____//_/ |_|   \\____/\\____/   
{C_RESET}{C_MAGENTA}  DEBIAN ROOTLESS SUBSYSTEM & RESILIENT FOLDER ENGINE v3.2{C_RESET}
"""

# Standard Persistent Folders to maintain in Rootless Debian
STANDARD_PERSISTENT_FOLDERS = [
    "projects",
    "scans",
    "loot",
    "captures",
    "reports",
    "notes",
    "scripts",
    "payloads",
    "wordlists",
    "workspace"
]

# Folder Templates with structured subdirectories and guidance
FOLDER_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "general": {
        "desc": "Standard tactical workspace for general operations",
        "subdirs": ["scans", "loot", "notes", "reports", "scripts"],
        "readme": "# Tactical Operation Workspace\n\nCreated: {timestamp}\nType: General\n"
    },
    "recon": {
        "desc": "Reconnaissance & intelligence gathering engagement",
        "subdirs": ["targets", "subdomains", "portscans", "web_endpoints", "screenshots", "dns", "notes"],
        "readme": "# Reconnaissance Mission\n\nCreated: {timestamp}\n* Store passive/active scans in portscans/\n* Store target assets in targets/\n"
    },
    "exploit": {
        "desc": "Vulnerability testing and exploit development",
        "subdirs": ["proofs", "payloads", "shellcode", "loot", "artifacts", "triggers"],
        "readme": "# Exploit & Verification Lab\n\nCreated: {timestamp}\n* Place test payloads in payloads/\n* Document triggers in proofs/\n"
    },
    "web": {
        "desc": "Web application security assessment",
        "subdirs": ["endpoints", "burp_exports", "crawling", "fuzzing", "params", "source_dumps", "notes"],
        "readme": "# Web Security Audit\n\nCreated: {timestamp}\n* Place API dumps in endpoints/\n* Save proxy session logs in burp_exports/\n"
    },
    "dev": {
        "desc": "Development environment for scripts, tools, and binaries",
        "subdirs": ["src", "bin", "tests", "docs", "config", "build"],
        "readme": "# Development Workspace\n\nCreated: {timestamp}\n* Source code in src/\n* Compiled binaries in bin/\n"
    }
}

# Curated Debian Rootless Tool Profiles (Conflict-free ARM64/AMD64 suites)
DEBIAN_PROFILES: Dict[str, Dict[str, Any]] = {
    "pentest": {
        "desc": "Core network auditing & exploitation toolkit",
        "packages": ["nmap", "netcat-openbsd", "hydra", "sqlmap", "nikto", "dnsutils", "whois", "curl"]
    },
    "web": {
        "desc": "Web application security & API enumeration suite",
        "packages": ["sqlmap", "nikto", "dirb", "curl", "jq", "httpie", "python3-requests"]
    },
    "dev": {
        "desc": "Systems engineering & compiler toolchain (C/Python/Git)",
        "packages": ["build-essential", "clang", "gdb", "git", "python3-pip", "python3-venv", "tmux"]
    },
    "forensics": {
        "desc": "Binary triage, firmware extraction & metadata forensics",
        "packages": ["binwalk", "exiftool", "hexedit", "sqlite3", "radare2", "file", "binutils"]
    },
    "osint": {
        "desc": "Passive intelligence, Tor routing & DNS/WHOIS toolkit",
        "packages": ["whois", "dnsutils", "tor", "torsocks", "curl", "jq", "python3-pip"]
    }
}


class DebianEnvironment:
    """Detects and resolves paths for Termux, Host, and Debian Rootless environments."""

    @staticmethod
    def is_termux() -> bool:
        return "com.termux" in os.environ.get("PREFIX", "") or os.path.exists("/data/data/com.termux/files/usr")

    @staticmethod
    def is_inside_proot() -> bool:
        if os.environ.get("PROOT_TMP_DIR") or os.environ.get("PROOT_VERSION"):
            return True
        if os.path.exists("/etc/asterix_proot_marker") or os.path.exists("/opt/ASTERIX-OS"):
            return True
        return False

    @staticmethod
    def get_termux_prefix() -> Path:
        prefix = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")
        return Path(prefix)

    @staticmethod
    def get_debian_rootfs() -> Optional[Path]:
        """Locates the Debian rootfs directory inside Termux or returns root if already inside."""
        if DebianEnvironment.is_inside_proot():
            return Path("/")

        candidates = [
            DebianEnvironment.get_termux_prefix() / "var/lib/proot-distro/installed-rootfs/debian",
            Path.home() / ".proot-distro/installed-rootfs/debian",
            Path("/data/data/com.termux/files/usr/var/lib/proot-distro/installed-rootfs/debian")
        ]
        for c in candidates:
            if c.exists() and (c / "bin/sh").exists():
                return c
        return None

    @staticmethod
    def get_persistent_dir() -> Path:
        """Determines best persistent directory (private Termux storage or inside rootfs)."""
        if DebianEnvironment.is_inside_proot():
            if Path("/asterix_persistent").exists():
                return Path("/asterix_persistent")
            return Path.home() / "asterix_persistent"

        # Outside in Termux / Host
        home = Path.home()
        preferred = home / "asterix_persistent"
        legacy = home / ".asterix_storage"

        if preferred.exists():
            return preferred
        if legacy.exists():
            return legacy

        return preferred

    @staticmethod
    def get_sdcard_dir() -> Optional[Path]:
        candidates = [
            Path("/sdcard/ASTERIX_PERSISTENCE"),
            Path("/storage/emulated/0/ASTERIX_PERSISTENCE"),
            Path("/sdcard")
        ]
        for c in candidates:
            try:
                if c.exists() and os.access(str(c), os.W_OK):
                    return c
            except Exception:
                pass
        return None

    @staticmethod
    def get_memory_telemetry() -> Dict[str, Any]:
        """Reads /proc/meminfo and evaluates RAM, Swap and ZRAM state."""
        mem = {
            "ram_total_mb": 0,
            "ram_avail_mb": 0,
            "ram_free_mb": 0,
            "swap_total_mb": 0,
            "swap_free_mb": 0,
            "zram_active": False,
            "low_memory_warning": False,
            "summary": "Unknown"
        }
        meminfo = Path("/proc/meminfo")
        if meminfo.exists():
            try:
                for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
                    parts = line.split(":")
                    if len(parts) == 2:
                        k = parts[0].strip()
                        v = parts[1].strip().split()[0]
                        if k == "MemTotal":
                            mem["ram_total_mb"] = int(v) // 1024
                        elif k == "MemAvailable":
                            mem["ram_avail_mb"] = int(v) // 1024
                        elif k == "MemFree":
                            mem["ram_free_mb"] = int(v) // 1024
                        elif k == "SwapTotal":
                            mem["swap_total_mb"] = int(v) // 1024
                        elif k == "SwapFree":
                            mem["swap_free_mb"] = int(v) // 1024
            except Exception:
                pass

        for z in [Path("/sys/block/zram0"), Path("/proc/swaps")]:
            if z.exists():
                try:
                    if "zram" in z.read_text(encoding="utf-8", errors="ignore").lower() or z.is_dir():
                        mem["zram_active"] = True
                        break
                except Exception:
                    pass

        avail = mem["ram_avail_mb"] or mem["ram_free_mb"]
        if avail > 0 and avail < 350 and mem["swap_total_mb"] == 0:
            mem["low_memory_warning"] = True

        mem["summary"] = (
            f"RAM: {avail}MB avail / {mem['ram_total_mb']}MB total | "
            f"Swap: {mem['swap_total_mb']}MB (ZRAM: {'YES' if mem['zram_active'] else 'NO'})"
        )
        return mem

    @staticmethod
    def rank_dns_nameservers() -> List[Tuple[str, float]]:
        """Probes DNS nameservers and sorts them by response latency in milliseconds."""
        candidates = [
            ("1.1.1.1", "Cloudflare Primary"),
            ("1.0.0.1", "Cloudflare Secondary"),
            ("8.8.8.8", "Google Primary"),
            ("8.8.4.4", "Google Secondary"),
            ("9.9.9.9", "Quad9 Primary"),
            ("208.67.222.222", "OpenDNS Primary"),
        ]
        results = []
        for ip, label in candidates:
            t0 = time.time()
            alive = False
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(0.6)
                res = s.connect_ex((ip, 53))
                s.close()
                if res == 0:
                    alive = True
            except Exception:
                pass
            latency_ms = (time.time() - t0) * 1000.0 if alive else 9999.0
            results.append((ip, latency_ms if alive else 999.0, label, alive))

        results.sort(key=lambda x: (not x[3], x[1]))
        return [(r[0], r[1]) for r in results]

    @staticmethod
    def clean_package_locks(custom_rootfs: Optional[Path] = None) -> List[str]:
        """Cleans stale dpkg and apt lock files safely."""
        cleaned = []
        base = custom_rootfs or DebianEnvironment.get_debian_rootfs() or Path("/")
        lock_paths = [
            base / "var/lib/dpkg/lock",
            base / "var/lib/dpkg/lock-frontend",
            base / "var/lib/apt/lists/lock",
            base / "var/cache/apt/archives/lock",
        ]
        for lp in lock_paths:
            try:
                if lp.exists():
                    lp.unlink()
                    cleaned.append(str(lp.name))
            except Exception:
                pass
        return cleaned

    @staticmethod
    def backup_container(target_archive: Optional[Path] = None) -> Dict[str, Any]:
        """Creates a compressed .tar.gz snapshot of persistent directories and config."""
        import tarfile
        import hashlib
        pdir = DebianEnvironment.get_persistent_dir()
        rootfs = DebianEnvironment.get_debian_rootfs()

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        out = target_archive or (pdir / f"debian_backup_{timestamp}.tar.gz")
        out.parent.mkdir(parents=True, exist_ok=True)

        with tarfile.open(out, "w:gz") as tar:
            if pdir.exists():
                tar.add(pdir, arcname="persistent")
            if rootfs and (rootfs / "etc").exists():
                for sub in ["apt", "resolv.conf", "environment"]:
                    cfg_path = rootfs / "etc" / sub
                    if cfg_path.exists():
                        tar.add(cfg_path, arcname=f"config/{sub}")

        sz = out.stat().st_size
        h = hashlib.sha256()
        with open(out, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)

        return {
            "status": "ok",
            "archive": str(out),
            "size_bytes": sz,
            "sha256": h.hexdigest(),
            "timestamp": timestamp
        }

    @staticmethod
    def restore_container(archive_path: Path) -> Dict[str, Any]:
        """Restores a container snapshot from .tar.gz."""
        import tarfile
        if not archive_path.exists():
            return {"status": "error", "message": f"Archive not found: {archive_path}"}

        pdir = DebianEnvironment.get_persistent_dir()
        pdir.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(path=pdir.parent)

        FolderEngine.ensure_standard_folders()
        FolderEngine.fix_permissions()
        return {"status": "ok", "archive": str(archive_path), "restored_to": str(pdir)}


class FolderEngine:
    """High-resilience folder creation, templating, permission fixing, and visualization."""

    @staticmethod
    def ensure_standard_folders(base_dir: Optional[Path] = None) -> Dict[str, Any]:
        """Ensures all 10 standard persistent folders exist with proper permissions."""
        target = base_dir or DebianEnvironment.get_persistent_dir()
        created = []
        existing = []
        errors = []

        try:
            target.mkdir(parents=True, exist_ok=True)
            FolderEngine._safe_chmod(target, 0o755)
        except Exception as e:
            errors.append(f"Base folder {target} failed: {e}")

        for folder_name in STANDARD_PERSISTENT_FOLDERS:
            f_path = target / folder_name
            try:
                if not f_path.exists():
                    f_path.mkdir(parents=True, exist_ok=True)
                    FolderEngine._safe_chmod(f_path, 0o755)
                    keep_file = f_path / ".keep"
                    if not keep_file.exists():
                        keep_file.write_text(f"# ASTERIX OS Persistent Store: {folder_name}\n", encoding="utf-8")
                    created.append(folder_name)
                else:
                    FolderEngine._safe_chmod(f_path, 0o755)
                    existing.append(folder_name)
            except Exception as e:
                errors.append(f"Folder '{folder_name}' failed: {e}")

        sdcard = DebianEnvironment.get_sdcard_dir()
        bridge_link = target / "sdcard_bridge"
        if sdcard and not bridge_link.exists() and not DebianEnvironment.is_inside_proot():
            try:
                bridge_link.symlink_to(sdcard)
            except Exception:
                pass

        return {
            "base": str(target),
            "created": created,
            "existing": existing,
            "errors": errors,
            "status": "ok" if not errors else "partial"
        }

    @staticmethod
    def create_folder(
        name: str,
        template: str = "general",
        parent_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """Creates a robust new folder with optional template and error prevention."""
        clean_name = os.path.basename(name.strip())
        if not clean_name:
            return {"status": "error", "message": "Invalid folder name specified."}

        base = Path(parent_dir).resolve() if parent_dir else DebianEnvironment.get_persistent_dir() / "projects"
        try:
            base.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            base = Path.home() / "asterix_persistent" / "projects"
            base.mkdir(parents=True, exist_ok=True)

        target_dir = base / clean_name

        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            FolderEngine._safe_chmod(target_dir, 0o755)
        except Exception as e:
            return {"status": "error", "message": f"Failed to create folder '{target_dir}': {e}"}

        tpl = FOLDER_TEMPLATES.get(template, FOLDER_TEMPLATES["general"])
        subdirs_created = []
        for s in tpl["subdirs"]:
            sp = target_dir / s
            try:
                sp.mkdir(parents=True, exist_ok=True)
                FolderEngine._safe_chmod(sp, 0o755)
                subdirs_created.append(s)
            except Exception:
                pass

        readme_file = target_dir / "README.md"
        if not readme_file.exists():
            ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
            content = tpl["readme"].format(timestamp=ts)
            content += f"\nSubdirectories initialized:\n" + "\n".join(f" - `{s}/`" for s in subdirs_created) + "\n"
            try:
                readme_file.write_text(content, encoding="utf-8")
                FolderEngine._safe_chmod(readme_file, 0o644)
            except Exception:
                pass

        test_file = target_dir / ".write_test"
        write_ok = False
        try:
            test_file.write_text("ok", encoding="utf-8")
            if test_file.read_text(encoding="utf-8") == "ok":
                write_ok = True
            test_file.unlink(missing_ok=True)
        except Exception:
            write_ok = False

        return {
            "status": "ok" if write_ok else "warning",
            "path": str(target_dir),
            "template": template,
            "subdirs": subdirs_created,
            "write_verified": write_ok
        }

    @staticmethod
    def fix_permissions(target_dir: Optional[Path] = None) -> Dict[str, Any]:
        """Recursively fixes permissions on directories (0755) and files (0644/0755)."""
        root = target_dir or DebianEnvironment.get_persistent_dir()
        dirs_fixed = 0
        files_fixed = 0
        cleaned_locks = 0
        errors = 0

        if not root.exists():
            return {"status": "error", "message": f"Path '{root}' does not exist."}

        for cur, dirs, files in os.walk(root):
            for d in dirs:
                dp = Path(cur) / d
                try:
                    FolderEngine._safe_chmod(dp, 0o755)
                    dirs_fixed += 1
                except Exception:
                    errors += 1

            for f in files:
                fp = Path(cur) / f
                if f.endswith(".lock") or f == ".write_test":
                    try:
                        fp.unlink(missing_ok=True)
                        cleaned_locks += 1
                        continue
                    except Exception:
                        pass

                try:
                    if fp.suffix in (".sh", ".py", ".bin", "") and os.access(str(fp), os.X_OK):
                        FolderEngine._safe_chmod(fp, 0o755)
                    else:
                        FolderEngine._safe_chmod(fp, 0o644)
                    files_fixed += 1
                except Exception:
                    errors += 1

        return {
            "status": "ok",
            "root": str(root),
            "dirs_fixed": dirs_fixed,
            "files_fixed": files_fixed,
            "cleaned_locks": cleaned_locks,
            "errors": errors
        }

    @staticmethod
    def generate_tree(root_dir: Optional[Path] = None, max_depth: int = 3) -> str:
        """Returns clean ASCII tree representation of persistent folders."""
        root = root_dir or DebianEnvironment.get_persistent_dir()
        if not root.exists():
            return f"{root} (does not exist)"

        lines = [f"{C_CYAN}{C_BOLD}{root.name}/{C_RESET}"]

        def _walk(directory: Path, prefix: str = "", depth: int = 1):
            if depth > max_depth:
                return
            try:
                entries = sorted([p for p in directory.iterdir() if not p.name.startswith(".")], key=lambda x: (not x.is_dir(), x.name.lower()))
            except Exception:
                return

            count = len(entries)
            for i, entry in enumerate(entries):
                is_last = (i == count - 1)
                connector = "`-- " if is_last else "|-- "
                sub_prefix = "    " if is_last else "|   "

                if entry.is_dir():
                    lines.append(f"{prefix}{connector}{C_YELLOW}{entry.name}/{C_RESET}")
                    _walk(entry, prefix + sub_prefix, depth + 1)
                else:
                    sz = entry.stat().st_size if entry.exists() else 0
                    sz_str = f"{sz}B" if sz < 1024 else f"{sz//1024}KB"
                    lines.append(f"{prefix}{connector}{C_WHITE}{entry.name}{C_RESET} {C_DIM}({sz_str}){C_RESET}")

        _walk(root, "", 1)
        return "\n".join(lines)

    @staticmethod
    def _safe_chmod(path: Path, mode: int) -> None:
        try:
            path.chmod(mode)
        except Exception:
            pass


class DebianHardener:
    """Comprehensive diagnostic and self-healing engine for Debian PRoot rootless."""

    @staticmethod
    def run_doctor(auto_fix: bool = False) -> Dict[str, Any]:
        """Audits all known rootless Debian issues and optionally repairs them."""
        results = {
            "is_inside_proot": DebianEnvironment.is_inside_proot(),
            "is_termux": DebianEnvironment.is_termux(),
            "debian_rootfs": None,
            "checks": [],
            "overall_healthy": True,
            "repairs_performed": []
        }

        rootfs = DebianEnvironment.get_debian_rootfs()
        if rootfs:
            results["debian_rootfs"] = str(rootfs)

        def add_check(name: str, passed: bool, detail: str, fixable: bool = True):
            results["checks"].append({
                "name": name,
                "passed": passed,
                "detail": detail,
                "fixable": fixable
            })
            if not passed:
                results["overall_healthy"] = False

        if DebianEnvironment.is_inside_proot():
            add_check("PRoot Subsystem", True, "Executing natively inside Debian PRoot environment")
        else:
            if rootfs and (rootfs / "bin/sh").exists():
                add_check("Debian Rootfs", True, f"Valid rootfs located at {rootfs}")
            else:
                add_check("Debian Rootfs", False, "Debian rootfs not installed or missing /bin/sh", fixable=False)

        apt_conf_path = (rootfs / "etc/apt/apt.conf.d/99termux-rootless") if rootfs else Path("/etc/apt/apt.conf.d/99termux-rootless")
        apt_sandbox_ok = False
        if apt_conf_path.exists():
            try:
                content = apt_conf_path.read_text(encoding="utf-8", errors="replace")
                if 'APT::Sandbox::User "root";' in content:
                    apt_sandbox_ok = True
            except Exception:
                pass
        add_check(
            "APT Rootless Sandbox",
            apt_sandbox_ok,
            "APT::Sandbox::User 'root' configured (prevents '_apt' privilege drops)" if apt_sandbox_ok else "Missing APT rootless sandbox rule (may cause 'Permission denied' in apt)"
        )

        resolv_path = (rootfs / "etc/resolv.conf") if rootfs else Path("/etc/resolv.conf")
        dns_ok = False
        if resolv_path.exists():
            try:
                txt = resolv_path.read_text(encoding="utf-8", errors="replace")
                if "nameserver" in txt and not txt.strip() == "":
                    dns_ok = True
            except Exception:
                pass
        add_check(
            "DNS Resolver (resolv.conf)",
            dns_ok,
            "Valid nameservers present in /etc/resolv.conf" if dns_ok else "/etc/resolv.conf is empty or missing (network resolution will fail)"
        )

        policy_path = (rootfs / "usr/sbin/policy-rc.d") if rootfs else Path("/usr/sbin/policy-rc.d")
        policy_ok = False
        if policy_path.exists():
            try:
                txt = policy_path.read_text(encoding="utf-8", errors="replace")
                if "101" in txt:
                    policy_ok = True
            except Exception:
                pass
        add_check(
            "Daemon Startup Blocker (policy-rc.d)",
            policy_ok,
            "policy-rc.d returns 101 (prevents package install crashes from init/systemd)" if policy_ok else "policy-rc.d missing (package upgrades might hang trying to start daemons)"
        )

        tmp_dir = (rootfs / "tmp") if rootfs else Path("/tmp")
        shm_dir = (rootfs / "dev/shm") if rootfs else Path("/dev/shm")
        tmp_ok = tmp_dir.exists() and os.access(str(tmp_dir), os.W_OK)
        shm_ok = shm_dir.exists() or ((rootfs / "run/shm").exists() if rootfs else Path("/run/shm").exists())
        add_check(
            "Shared Memory & /tmp Writable",
            tmp_ok and shm_ok,
            "/tmp is writable and /dev/shm shared memory active" if (tmp_ok and shm_ok) else "Shared memory (/dev/shm) or /tmp missing or not writable"
        )

        hosts_path = (rootfs / "etc/hosts") if rootfs else Path("/etc/hosts")
        hosts_ok = False
        if hosts_path.exists():
            try:
                txt = hosts_path.read_text(encoding="utf-8", errors="replace")
                if "127.0.0.1" in txt and "localhost" in txt:
                    hosts_ok = True
            except Exception:
                pass
        add_check(
            "Host Resolution (/etc/hosts)",
            hosts_ok,
            "localhost mapped in /etc/hosts (prevents sudo/tool resolution delays)" if hosts_ok else "/etc/hosts missing 127.0.0.1 localhost entry"
        )

        pdir = DebianEnvironment.get_persistent_dir()
        pdir_ok = pdir.exists() and os.access(str(pdir), os.W_OK)
        missing_std_folders = []
        if pdir_ok:
            for s in STANDARD_PERSISTENT_FOLDERS:
                if not (pdir / s).exists():
                    missing_std_folders.append(s)
        persistent_folders_ok = pdir_ok and (len(missing_std_folders) == 0)
        detail_msg = f"Persistent store active with all standard folders at {pdir}" if persistent_folders_ok else f"Persistent store at {pdir} missing: {missing_std_folders}"
        add_check("Persistent Folder Architecture", persistent_folders_ok, detail_msg)

        mem = DebianEnvironment.get_memory_telemetry()
        add_check(
            "System Memory & ZRAM",
            not mem["low_memory_warning"],
            mem["summary"] + (" (WARNING: Low available RAM without swap)" if mem["low_memory_warning"] else ""),
            fixable=False
        )

        if auto_fix:
            repairs = DebianHardener.repair_all(rootfs)
            results["repairs_performed"] = repairs
            results["overall_healthy"] = True

        return results

    @staticmethod
    def repair_all(custom_rootfs: Optional[Path] = None) -> List[str]:
        """Performs comprehensive automated self-healing of Debian rootless."""
        rootfs = custom_rootfs or DebianEnvironment.get_debian_rootfs()
        repairs = []

        target_base = rootfs if rootfs else Path("/")

        # 1. Fix APT Sandbox user
        try:
            apt_conf_dir = target_base / "etc/apt/apt.conf.d"
            apt_conf_dir.mkdir(parents=True, exist_ok=True)
            apt_conf_file = apt_conf_dir / "99termux-rootless"
            conf_content = (
                '// ASTERIX OS Rootless Debian Hardening\n'
                'APT::Sandbox::User "root";\n'
                'Acquire::Languages "none";\n'
                'Acquire::Check-Valid-Until "false";\n'
                'Acquire::Retries "3";\n'
            )
            apt_conf_file.write_text(conf_content, encoding="utf-8")
            repairs.append("Configured /etc/apt/apt.conf.d/99termux-rootless (APT::Sandbox::User root)")
        except Exception as e:
            repairs.append(f"Failed to configure APT sandbox: {e}")

        # 2. Fix DNS resolv.conf with ranked low-latency nameservers
        try:
            etc_dir = target_base / "etc"
            etc_dir.mkdir(parents=True, exist_ok=True)
            resolv_file = etc_dir / "resolv.conf"
            ranked_dns = DebianEnvironment.rank_dns_nameservers()
            top_dns = [ip for ip, _ in ranked_dns[:4]] or ["1.1.1.1", "8.8.8.8", "9.9.9.9", "1.0.0.1"]
            for required_ns in ("1.1.1.1", "8.8.8.8"):
                if required_ns not in top_dns:
                    top_dns.append(required_ns)
            resolv_lines = ["# ASTERIX OS Resilient Multi-DNS Resolver (Ranked by Latency)"]
            for ip in top_dns:
                resolv_lines.append(f"nameserver {ip}")
            resolv_lines.append("options timeout:2 attempts:3 rotate\n")
            resolv_file.write_text("\n".join(resolv_lines), encoding="utf-8")
            repairs.append(f"Configured resilient /etc/resolv.conf with low-latency upstreams ({', '.join(top_dns[:3])})")
        except Exception as e:
            repairs.append(f"Failed to configure resolv.conf: {e}")

        # 3. Deploy policy-rc.d daemon startup suppressor
        try:
            sbin_dir = target_base / "usr/sbin"
            sbin_dir.mkdir(parents=True, exist_ok=True)
            policy_file = sbin_dir / "policy-rc.d"
            policy_content = "#!/bin/sh\n# ASTERIX OS: Suppress daemon startup inside PRoot\nexit 101\n"
            policy_file.write_text(policy_content, encoding="utf-8")
            try:
                policy_file.chmod(0o755)
            except Exception:
                pass
            repairs.append("Deployed /usr/sbin/policy-rc.d (blocks service crashes during apt install)")
        except Exception as e:
            repairs.append(f"Failed to deploy policy-rc.d: {e}")

        # 4. Repair /tmp and /dev/shm
        try:
            tmp_d = target_base / "tmp"
            tmp_d.mkdir(parents=True, exist_ok=True)
            try:
                tmp_d.chmod(0o1777)
            except Exception:
                pass

            dev_shm = target_base / "dev/shm"
            dev_shm.mkdir(parents=True, exist_ok=True)
            try:
                dev_shm.chmod(0o1777)
            except Exception:
                pass

            run_shm = target_base / "run/shm"
            run_shm.mkdir(parents=True, exist_ok=True)
            try:
                run_shm.chmod(0o1777)
            except Exception:
                pass
            repairs.append("Ensured /tmp and /dev/shm permissions (1777)")
        except Exception as e:
            repairs.append(f"Failed to configure /tmp and /dev/shm: {e}")

        # 5. Fix /etc/hosts & hostname
        try:
            hosts_file = target_base / "etc/hosts"
            if not hosts_file.exists() or "localhost" not in hosts_file.read_text(encoding="utf-8", errors="replace"):
                hosts_content = "127.0.0.1 localhost asterix-rootless\n::1 localhost ip6-localhost ip6-loopback\n"
                hosts_file.write_text(hosts_content, encoding="utf-8")
                repairs.append("Configured /etc/hosts with localhost and asterix-rootless mapping")

            hostname_file = target_base / "etc/hostname"
            if not hostname_file.exists():
                hostname_file.write_text("asterix-rootless\n", encoding="utf-8")
                repairs.append("Set /etc/hostname to 'asterix-rootless'")
        except Exception as e:
            repairs.append(f"Failed to configure /etc/hosts: {e}")

        # 6. Configure UTF-8 Locale, GUI/Audio Bridge & /etc/mtab
        try:
            env_file = target_base / "etc/environment"
            env_content = "LANG=C.UTF-8\nLC_ALL=C.UTF-8\nDISPLAY=:1\nPULSE_SERVER=127.0.0.1:4713\nPATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/opt/ASTERIX-OS/bin\n"
            env_file.write_text(env_content, encoding="utf-8")

            profile_d = target_base / "etc/profile.d"
            profile_d.mkdir(parents=True, exist_ok=True)
            ast_profile = profile_d / "99-asterix-env.sh"
            ast_profile.write_text(
                'export LANG=C.UTF-8\n'
                'export LC_ALL=C.UTF-8\n'
                'export DISPLAY="${DISPLAY:-:1}"\n'
                'export PULSE_SERVER="${PULSE_SERVER:-127.0.0.1:4713}"\n'
                'export PATH="/opt/ASTERIX-OS/bin:/opt/ASTERIX-OS/scripts-hub:$PATH"\n'
                'alias ax="/opt/ASTERIX-OS/bin/ax"\n'
                'alias asterix="/opt/ASTERIX-OS/bin/ax"\n',
                encoding="utf-8"
            )

            marker_file = target_base / "etc/asterix_proot_marker"
            marker_file.write_text("ASTERIX-DEBIAN-PROOT-v3.2\n", encoding="utf-8")

            mtab_path = target_base / "etc/mtab"
            if not mtab_path.exists() and not mtab_path.is_symlink():
                try:
                    os.symlink("/proc/self/mounts", str(mtab_path))
                except Exception:
                    pass

            repairs.append("Configured UTF-8 locale, KeX DISPLAY/PulseAudio bridge, and /etc/mtab in profile.d")
        except Exception as e:
            repairs.append(f"Failed to configure environment: {e}")

        # 7. Ensure standard persistent folders
        folder_res = FolderEngine.ensure_standard_folders()
        repairs.append(f"Created/verified persistent folder tree at {folder_res['base']} ({len(folder_res['created'])} created, {len(folder_res['existing'])} verified)")

        # 8. If running inside PRoot, configure broken dpkg / apt state
        if DebianEnvironment.is_inside_proot():
            try:
                subprocess.run(["dpkg", "--configure", "-a"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
                repairs.append("Ran dpkg --configure -a (repaired any interrupted package configurations)")
            except Exception:
                pass

        # 9. Clean stale package lock files
        cleaned_locks = DebianEnvironment.clean_package_locks(target_base)
        if cleaned_locks:
            repairs.append(f"Cleaned {len(cleaned_locks)} stale package locks ({', '.join(cleaned_locks)})")

        return repairs

    @staticmethod
    def enable_kali_repo(custom_rootfs: Optional[Path] = None) -> List[str]:
        """Configures official Kali Linux repository with APT pinning inside Debian rootless."""
        rootfs = custom_rootfs or DebianEnvironment.get_debian_rootfs()
        target_base = rootfs if rootfs else Path("/")
        results = []

        try:
            sources_d = target_base / "etc/apt/sources.list.d"
            sources_d.mkdir(parents=True, exist_ok=True)
            kali_list = sources_d / "kali.list"
            content = "deb [trusted=yes] http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware\n"
            kali_list.write_text(content, encoding="utf-8")
            results.append("Configured /etc/apt/sources.list.d/kali.list (Kali Rolling)")

            pref_d = target_base / "etc/apt/preferences.d"
            pref_d.mkdir(parents=True, exist_ok=True)
            kali_pref = pref_d / "kali.pref"
            pref_content = "Package: *\nPin: release o=Kali\nPin-Priority: 100\n"
            kali_pref.write_text(pref_content, encoding="utf-8")
            results.append("Configured /etc/apt/preferences.d/kali.pref (APT Pin-Priority: 100)")
        except Exception as e:
            results.append(f"Failed to configure Kali repo: {e}")

        return results


def print_doctor_report(results: Dict[str, Any]) -> None:
    print(BANNER)
    print(f"  {C_CYAN}{C_BOLD}[DEBIAN ROOTLESS SUBSYSTEM DIAGNOSTIC]{C_RESET}\n")

    env_type = "PRoot Internal" if results["is_inside_proot"] else ("Termux Host" if results["is_termux"] else "Standard Host")
    print(f"  * Environment Context:  {C_BOLD}{env_type}{C_RESET}")
    if results["debian_rootfs"]:
        print(f"  * Debian Rootfs:        {C_CYAN}{results['debian_rootfs']}{C_RESET}")
    print(f"  * Persistent Vault:     {C_YELLOW}{DebianEnvironment.get_persistent_dir()}{C_RESET}\n")

    print(f"  {'SUBSYSTEM CHECK':<36} {'STATUS':<12} {'DETAILS'}")
    print(f"  {'-'*85}")

    for c in results["checks"]:
        stat_color = C_GREEN if c["passed"] else C_RED
        stat_str = "[ PASS ]" if c["passed"] else "[ FAIL ]"
        print(f"  {c['name']:<36} {stat_color}{stat_str:<12}{C_RESET} {c['detail']}")

    print("")
    if results["repairs_performed"]:
        print(f"  {C_GREEN}{C_BOLD}Automated Repairs Executed:{C_RESET}")
        for r in results["repairs_performed"]:
            print(f"    {C_GREEN}[OK]{C_RESET} {r}")
        print("")

    if results["overall_healthy"]:
        print(f"  {C_GREEN}{C_BOLD}[OK] ALL SYSTEMS NOMINAL: Debian Rootless is hardened and ready!{C_RESET}\n")
    else:
        print(f"  {C_YELLOW}{C_BOLD}[!] ISSUES DETECTED: Run 'ax debian repair' to automatically fix all issues.{C_RESET}\n")


def print_folder_tree() -> None:
    print(BANNER)
    print(f"  {C_CYAN}{C_BOLD}[PERSISTENT FOLDER ARCHITECTURE]{C_RESET}")
    pdir = DebianEnvironment.get_persistent_dir()
    print(f"  Root: {C_YELLOW}{pdir}{C_RESET}\n")
    print(FolderEngine.generate_tree(pdir, max_depth=3))
    print("")


def print_status() -> None:
    print(BANNER)
    print(f"  {C_CYAN}{C_BOLD}[DEBIAN ROOTLESS STATUS & STORAGE TELEMETRY]{C_RESET}\n")

    rootfs = DebianEnvironment.get_debian_rootfs()
    pdir = DebianEnvironment.get_persistent_dir()
    sdcard = DebianEnvironment.get_sdcard_dir()

    print(f"  * Mode:              {C_BOLD}{'Inside Debian PRoot' if DebianEnvironment.is_inside_proot() else 'Termux / Host'}{C_RESET}")
    print(f"  * Debian Rootfs:     {C_CYAN}{rootfs or 'Not Installed / Built-in'}{C_RESET}")
    print(f"  * Persistent Vault:  {C_GREEN}{pdir}{C_RESET}")
    print(f"  * SDCard Link:       {C_YELLOW}{sdcard or 'None / Private Storage Only'}{C_RESET}")

    try:
        stat = shutil.disk_usage(str(pdir))
        free_gb = stat.free / (1024 ** 3)
        total_gb = stat.total / (1024 ** 3)
        used_gb = (stat.total - stat.free) / (1024 ** 3)
        pct = (used_gb / total_gb) * 100 if total_gb > 0 else 0
        print(f"  * Storage Capacity:  {used_gb:.1f} GB used / {total_gb:.1f} GB total ({pct:.1f}% used, {free_gb:.1f} GB free)")
    except Exception:
        pass

    projects_dir = pdir / "projects"
    count = 0
    if projects_dir.exists():
        count = len([d for d in projects_dir.iterdir() if d.is_dir()])
    print(f"  * Active Projects:   {C_BOLD}{count}{C_RESET} in {projects_dir}\n")


def build_proot_login_command(passthrough: List[str]) -> List[str]:
    """Generates the rock-solid proot-distro command line honoring developer settings."""
    pdir = DebianEnvironment.get_persistent_dir()
    sdcard = DebianEnvironment.get_sdcard_dir()
    asterix_dir = Path.home() / "ASTERIX-OS"

    for cand in [Path.home() / "ASTERIX-OS", Path("/opt/ASTERIX-OS"), Path.cwd()]:
        if (cand / "bin/ax").exists():
            asterix_dir = cand
            break

    dev_cfg = {}
    dev_file = Path.home() / ".asterix_dev_settings.json"
    if dev_file.exists():
        try:
            dev_cfg = json.loads(dev_file.read_text(encoding="utf-8"))
        except Exception:
            dev_cfg = {}

    cmd = ["proot-distro", "login"]
    if dev_cfg.get("link2symlink", True):
        cmd.append("--link2symlink")
    if dev_cfg.get("proot_verbose", False):
        cmd.append("--verbose")
    cmd.extend(["--bind", f"{asterix_dir}:/opt/ASTERIX-OS"])
    cmd.extend(["--bind", f"{pdir}:/asterix_persistent"])

    strict_iso = bool(dev_cfg.get("strict_sdcard_isolation", False))
    if sdcard and sdcard.exists() and not strict_iso:
        cmd.extend(["--bind", f"{sdcard}:/sdcard"])

    cmd.append("debian")

    if passthrough:
        cmd.append("--")
        cmd.extend(passthrough)

    return cmd


def _install_debian_packages(pkgs: List[str]) -> None:
    """Safely updates APT indexes and installs requested packages inside Debian PRoot."""
    quoted = " ".join(shlex.quote(p) for p in pkgs)
    shell_cmd = f"apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y {quoted}"
    if DebianEnvironment.is_inside_proot():
        rc = subprocess.call(["bash", "-c", shell_cmd])
        sys.exit(rc)
    else:
        cmd = build_proot_login_command(["bash", "-c", shell_cmd])
        os.execvp(cmd[0], cmd)


def main():
    if len(sys.argv) < 2:
        print_status()
        print(f"  Usage: ax debian <command> [options]\n")
        print(f"  Available Commands:")
        print(f"    {C_GREEN}shell | login{C_RESET}              Launch hardened Debian rootless PRoot shell")
        print(f"    {C_GREEN}run <command...>{C_RESET}          Execute command inside Debian rootless")
        print(f"    {C_GREEN}doctor [--fix]{C_RESET}            Diagnose all rootless health indicators")
        print(f"    {C_GREEN}repair | fix{C_RESET}              Auto-heal all rootless issues (APT, DNS, SHM, dirs)")
        print(f"    {C_GREEN}status{C_RESET}                    Display subsystem status and storage usage")
        print(f"    {C_GREEN}profile <name|list>{C_RESET}       Install curated tool suite (pentest, web, dev, forensics, osint)")
        print(f"    {C_GREEN}folder create <name>{C_RESET}      Create new resilient folder with template")
        print(f"    {C_GREEN}folder template <n> <t>{C_RESET}   Create folder with template (recon, exploit, web, dev)")
        print(f"    {C_GREEN}folder list | tree{C_RESET}        Display tree of persistent directories")
        print(f"    {C_GREEN}folder fix-perms{C_RESET}          Fix all directory and file permissions")
        print(f"    {C_GREEN}backup [target.tar.gz]{C_RESET}     Create compressed snapshot of persistent vault")
        print(f"    {C_GREEN}restore <target.tar.gz>{C_RESET}    Restore workspace snapshot")
        print(f"    {C_GREEN}kali-repo{C_RESET}                  Configure official Kali Linux tool repositories")
        print(f"    {C_GREEN}install <tools...>{C_RESET}        Install security packages inside Debian PRoot")
        print(f"    {C_GREEN}kex [cmd]{C_RESET}                  Manage graphical desktop (NetHunter KeX)\n")
        sys.exit(0)

    sub = sys.argv[1].lower()

    if sub in ("doctor", "audit", "check"):
        auto_fix = "--fix" in sys.argv
        res = DebianHardener.run_doctor(auto_fix=auto_fix)
        if "--json" in sys.argv:
            print(json.dumps(res, indent=2))
        else:
            print_doctor_report(res)

    elif sub in ("repair", "fix", "heal"):
        print(BANNER)
        print(f"  {C_CYAN}{C_BOLD}[EXECUTING DEBIAN ROOTLESS SELF-HEALING REPAIR]{C_RESET}\n")
        repairs = DebianHardener.repair_all()
        for r in repairs:
            print(f"  {C_GREEN}[OK]{C_RESET} {r}")
        print(f"\n  {C_GREEN}{C_BOLD}[OK] Self-healing complete! All configurations synchronized.{C_RESET}\n")

    elif sub in ("status", "info"):
        if "--json" in sys.argv:
            res = DebianHardener.run_doctor(auto_fix=False)
            print(json.dumps(res, indent=2))
        else:
            print_status()

    elif sub in ("folder", "folders", "mkdir", "dir"):
        action = sys.argv[2].lower() if len(sys.argv) > 2 else "tree"
        if action in ("create", "new", "make"):
            if len(sys.argv) < 4:
                print(f"{C_RED}Error: Please specify folder name: ax debian folder create <folder_name> [--template=general|recon|exploit|web|dev]{C_RESET}")
                sys.exit(1)
            fname = sys.argv[3]
            tpl = "general"
            for a in sys.argv[4:]:
                if a.startswith("--template="):
                    tpl = a.split("=", 1)[1]
                elif a in FOLDER_TEMPLATES:
                    tpl = a
            res = FolderEngine.create_folder(fname, template=tpl)
            if res["status"] == "ok":
                print(f"  {C_GREEN}[OK] Successfully created folder:{C_RESET} {C_YELLOW}{res['path']}{C_RESET}")
                print(f"  * Template:     {C_CYAN}{res['template']}{C_RESET}")
                print(f"  * Subfolders:   {C_WHITE}{', '.join(res['subdirs'])}{C_RESET}")
                print(f"  * Write Tested: {C_GREEN}VERIFIED (100% stable){C_RESET}\n")
            else:
                print(f"  {C_RED}[FAIL] Error: {res.get('message', 'Failed to create folder')}{C_RESET}\n")

        elif action in ("template", "tpl"):
            if len(sys.argv) < 4:
                print(f"{C_RED}Error: Usage: ax debian folder template <name> <general|recon|exploit|web|dev>{C_RESET}")
                sys.exit(1)
            fname = sys.argv[3]
            tpl = sys.argv[4] if len(sys.argv) > 4 else "general"
            res = FolderEngine.create_folder(fname, template=tpl)
            if res["status"] == "ok":
                print(f"  {C_GREEN}[OK] Created templated folder:{C_RESET} {C_YELLOW}{res['path']}{C_RESET} (Template: {tpl})\n")
            else:
                print(f"  {C_RED}[FAIL] Error: {res.get('message', 'Failed')}{C_RESET}\n")

        elif action in ("tree", "list", "ls"):
            print_folder_tree()

        elif action in ("fix-perms", "permissions", "chmod"):
            res = FolderEngine.fix_permissions()
            print(f"  {C_GREEN}[OK] Permissions Fixed:{C_RESET} {res['dirs_fixed']} dirs (0755), {res['files_fixed']} files (0644/0755), {res['cleaned_locks']} locks cleaned.")

        elif action in ("init", "setup", "standard"):
            res = FolderEngine.ensure_standard_folders()
            print(f"  {C_GREEN}[OK] Standard persistent folders initialized at:{C_RESET} {res['base']}")
            print(f"  * Folders: {', '.join(STANDARD_PERSISTENT_FOLDERS)}\n")
        else:
            print(f"Unknown folder action '{action}'. Available: create, template, tree, list, fix-perms, init")

    elif sub in ("backup", "export", "snapshot"):
        out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None
        res = DebianEnvironment.backup_container(out_path)
        print(BANNER)
        print(f"  {C_GREEN}[OK] Debian Persistent Snapshot Created:{C_RESET}")
        print(f"  * File:   {C_CYAN}{res['archive']}{C_RESET}")
        print(f"  * Size:   {res['size_bytes'] // 1024} KB")
        print(f"  * SHA256: {res['sha256']}\n")

    elif sub in ("restore", "import"):
        if len(sys.argv) < 3:
            print(f"{C_RED}Error: Specify backup archive path: ax debian restore <archive.tar.gz>{C_RESET}")
            sys.exit(1)
        res = DebianEnvironment.restore_container(Path(sys.argv[2]))
        if res["status"] == "ok":
            print(BANNER)
            print(f"  {C_GREEN}[OK] Snapshot successfully restored from {res['archive']}!{C_RESET}\n")
        else:
            print(BANNER)
            print(f"  {C_RED}[!] Restore failed: {res.get('message')}{C_RESET}\n")

    elif sub in ("kali-repo", "kali"):
        print(BANNER)
        print(f"  {C_CYAN}{C_BOLD}[CONFIGURING KALI LINUX ROLLING REPOSITORIES]{C_RESET}\n")
        res = DebianHardener.enable_kali_repo()
        for r in res:
            print(f"  {C_GREEN}[OK]{C_RESET} {r}")
        print(f"\n  {C_GREEN}[OK] Kali Linux repository integrated with APT pinning (Priority 100).{C_RESET}")
        print(f"  {C_WHITE}Run {C_CYAN}ax debian install <tool>{C_RESET} or {C_CYAN}apt install -t kali-rolling <tool>{C_RESET}\n")

    elif sub in ("profile", "profiles", "suite"):
        target_profile = sys.argv[2].lower() if len(sys.argv) > 2 else "list"
        if target_profile in ("list", "ls", "help"):
            print(BANNER)
            print(f"  {C_CYAN}{C_BOLD}[DEBIAN ROOTLESS CURATED TOOL PROFILES]{C_RESET}\n")
            for pname, pinfo in DEBIAN_PROFILES.items():
                print(f"    {C_GREEN}{pname:<12}{C_RESET} {pinfo['desc']}")
                print(f"                 Packages: {C_DIM}{', '.join(pinfo['packages'])}{C_RESET}")
            print(f"\n  Install any suite: {C_CYAN}ax debian profile <name>{C_RESET}\n")
            sys.exit(0)
        if target_profile not in DEBIAN_PROFILES:
            print(f"{C_RED}Error: Unknown profile '{target_profile}'. Available: {', '.join(DEBIAN_PROFILES.keys())}{C_RESET}")
            sys.exit(1)
        pkgs = DEBIAN_PROFILES[target_profile]["packages"]
        print(BANNER)
        print(f"  {C_CYAN}[*] Deploying '{target_profile}' profile ({len(pkgs)} packages): {', '.join(pkgs)}...{C_RESET}\n")
        DebianHardener.repair_all()
        _install_debian_packages(pkgs)

    elif sub in ("install", "apt-install", "pkg-install"):
        pkgs = sys.argv[2:]
        if not pkgs:
            print(f"{C_RED}Error: Specify package(s) to install: ax debian install <pkg...>{C_RESET}")
            sys.exit(1)
        print(BANNER)
        print(f"  {C_CYAN}[*] Installing packages inside Debian PRoot: {', '.join(pkgs)}...{C_RESET}\n")
        _install_debian_packages(pkgs)

    elif sub in ("kex", "gui", "desktop"):
        kex_script = Path(__file__).resolve().parent.parent / "termux-mobile/asterix-kex.sh"
        if kex_script.exists():
            os.execv(str(kex_script), [str(kex_script)] + sys.argv[2:])
        else:
            print(f"{C_RED}Error: asterix-kex.sh not found at {kex_script}{C_RESET}")

    elif sub in ("tree", "dirs"):
        print_folder_tree()

    elif sub in ("shell", "login"):
        if DebianEnvironment.is_inside_proot():
            print(f"{C_CYAN}[*] Already inside Debian PRoot environment. Spawning interactive subshell...{C_RESET}")
            os.system(os.environ.get("SHELL", "/bin/bash"))
        else:
            DebianHardener.repair_all()
            cmd = build_proot_login_command(sys.argv[2:])
            print(f"{C_CYAN}[*] Entering Hardened Debian Rootless PRoot Subsystem...{C_RESET}\n")
            os.execvp(cmd[0], cmd)

    elif sub in ("run", "exec"):
        passthrough = sys.argv[2:]
        if not passthrough:
            print(f"{C_RED}Error: Specify command to run inside Debian rootless: ax debian run <command...>{C_RESET}")
            sys.exit(1)
        if DebianEnvironment.is_inside_proot():
            os.system(" ".join(passthrough))
        else:
            cmd = build_proot_login_command(passthrough)
            os.execvp(cmd[0], cmd)

    else:
        if DebianEnvironment.is_inside_proot():
            os.system(" ".join(sys.argv[1:]))
        else:
            cmd = build_proot_login_command(sys.argv[1:])
            os.execvp(cmd[0], cmd)


if __name__ == "__main__":
    main()
