#!/usr/bin/env bash
# ASTERIX mobile command helper
# Easier commands for the Termux demo OS

set -u

ASTERIX_ROOT="${ASTERIX_ROOT:-$HOME/ASTERIX-OS}"
MOBILE_DIR="${ASTERIX_ROOT}/termux-mobile"
TARGET_SCRIPT="${MOBILE_DIR}/target-tracker.sh"
AI_SCRIPT="${MOBILE_DIR}/asterix-ai-startup.sh"
BOOT_SCRIPT="${MOBILE_DIR}/asterix-termux-init.sh"
WEB_SCRIPT="${MOBILE_DIR}/web-structure.sh"
TOOLBOX_SCRIPT="${MOBILE_DIR}/termux-toolbox.sh"
DEBIAN_SCRIPT="${MOBILE_DIR}/debian-rootless.sh"
KEX_SCRIPT="${MOBILE_DIR}/asterix-kex.sh"
NH_SCRIPT="${MOBILE_DIR}/asterix-nh.sh"
SERVICE_SCRIPT="${MOBILE_DIR}/asterix-service.sh"

usage() {
    cat <<'USAGE'
ASTERIX Mobile Helper

Usage:
  asterix-mobile start [--theme=neon]
  asterix-mobile hud
  asterix-mobile scan <target>
  asterix-mobile inspect <binary>
  asterix-mobile crypto <hash|file>
  asterix-mobile wake [on|off]
  asterix-mobile phantom
  asterix-mobile debian [shell|run|doctor|repair|status]
  asterix-mobile kex [start|stop|status|passwd|x11|clean]
  asterix-mobile nh [-r|-c <cmd>|kex|service]
  asterix-mobile service [start|stop|restart|status] <name>
  asterix-mobile keys [setup|reset]
  asterix-mobile wifi [info|scan]
  asterix-mobile torch [on|off]
  asterix-mobile root [cmd...]
  asterix-mobile caps
  asterix-mobile ui [start|tui|theme|mode|sandbox]
  asterix-mobile kali-repo
  asterix-mobile install <tools...>
  asterix-mobile folder [create|tree|list|fix-perms]
  asterix-mobile ai
  asterix-mobile web-structure <url> [--tree|--source|--endpoints|--dump <dir>]
  asterix-mobile curl-tree <url>
  asterix-mobile webdump <url> <dir>
  asterix-mobile toolbox [battery|dns|clean|doctor]
  asterix-mobile tracker <ip-or-host> [--geo|--save|--json|--history]
  asterix-mobile sweep <ip-range>
  asterix-mobile theme <matrix|neon|pulse|glitch|stealth>
  asterix-mobile help

Examples:
  asterix-mobile hud
  asterix-mobile scan 192.168.1.1
  asterix-mobile inspect sample.elf
  asterix-mobile wake on
  asterix-mobile phantom
  asterix-mobile debian shell
  asterix-mobile kex start
  asterix-mobile nh -r
  asterix-mobile service start sshd
  asterix-mobile ui tui
  asterix-mobile caps
  asterix-mobile keys
  asterix-mobile kali-repo
  asterix-mobile install nmap metasploit-framework
  asterix-mobile folder create my_recon --template=recon
  asterix-mobile start --theme=neon
USAGE
}

ensure_scripts() {
    [ -f "$TARGET_SCRIPT" ] && chmod +x "$TARGET_SCRIPT" 2>/dev/null || true
    [ -f "$AI_SCRIPT" ] && chmod +x "$AI_SCRIPT" 2>/dev/null || true
    [ -f "$BOOT_SCRIPT" ] && chmod +x "$BOOT_SCRIPT" 2>/dev/null || true
    [ -f "$WEB_SCRIPT" ] && chmod +x "$WEB_SCRIPT" 2>/dev/null || true
    [ -f "$TOOLBOX_SCRIPT" ] && chmod +x "$TOOLBOX_SCRIPT" 2>/dev/null || true
    [ -f "$DEBIAN_SCRIPT" ] && chmod +x "$DEBIAN_SCRIPT" 2>/dev/null || true
    [ -f "$KEX_SCRIPT" ] && chmod +x "$KEX_SCRIPT" 2>/dev/null || true
    [ -f "$NH_SCRIPT" ] && chmod +x "$NH_SCRIPT" 2>/dev/null || true
    [ -f "$SERVICE_SCRIPT" ] && chmod +x "$SERVICE_SCRIPT" 2>/dev/null || true
}

cmd="${1:-help}"
shift || true

ensure_scripts

case "$cmd" in
    start)
        if [ -f "$BOOT_SCRIPT" ]; then
            "$BOOT_SCRIPT" "$@"
        else
            echo "Boot script not found: $BOOT_SCRIPT"
            exit 1
        fi
        ;;
    hud|status|telemetry)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" battery "$@"
            "$TOOLBOX_SCRIPT" net "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    scan|netscan|portscan)
        target="${1:-127.0.0.1}"
        shift || true
        if [ "$(id -u 2>/dev/null || echo 1000)" -ne 0 ] && [ -n "${PREFIX:-}" ]; then
            echo "[INFO] Rootless Termux mode: using unprivileged TCP connect probe (SYN/OS raw sockets require root)."
        fi
        if command -v asterix-net-sentinel >/dev/null 2>&1; then
            asterix-net-sentinel "$target" --ports top20 -t 20 "$@"
        elif [ -x "${ASTERIX_ROOT}/bin/asterix-net-sentinel" ]; then
            "${ASTERIX_ROOT}/bin/asterix-net-sentinel" "$target" --ports top20 -t 20 "$@"
        elif [ -f "${ASTERIX_ROOT}/scripts-hub/ax-net-probe.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-net-probe.py" "$target" "$@"
        else
            echo "Port scanner: ping sweep for $target..."
            ping -c 3 "$target"
        fi
        ;;
    inspect|disasm|bin)
        target="${1:-}"
        if [ -z "$target" ]; then
            echo "Usage: asterix-mobile inspect <binary_file>"
            exit 1
        fi
        shift || true
        if command -v asterix-bin-inspector >/dev/null 2>&1; then
            asterix-bin-inspector "$target" "$@"
        elif [ -x "${ASTERIX_ROOT}/bin/asterix-bin-inspector" ]; then
            "${ASTERIX_ROOT}/bin/asterix-bin-inspector" "$target" "$@"
        elif [ -f "${ASTERIX_ROOT}/scripts-hub/ax-bin-inspector.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-bin-inspector.py" "$target" "$@"
        else
            echo "Binary inspector fallback (strings):"
            strings "$target" 2>/dev/null | head -n 30
        fi
        ;;
    crypto|hash|hasher)
        if command -v asterix-crypto-core >/dev/null 2>&1; then
            asterix-crypto-core "$@"
        elif [ -x "${ASTERIX_ROOT}/bin/asterix-crypto-core" ]; then
            "${ASTERIX_ROOT}/bin/asterix-crypto-core" "$@"
        else
            sha256sum "$@" 2>/dev/null || echo "Crypto engine not available."
        fi
        ;;
    wake|wake-lock|wakelock)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" wake "$@"
        fi
        ;;
    phantom|phantom-fix)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" phantom "$@"
        fi
        ;;
    debian|proot|rootless)
        if [ -f "$DEBIAN_SCRIPT" ]; then
            "$DEBIAN_SCRIPT" "$@"
        elif [ -f "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" "$@"
        else
            echo "Debian rootless script not found: $DEBIAN_SCRIPT"
            exit 1
        fi
        ;;
    kex|vnc|gui|desktop)
        if [ -f "$KEX_SCRIPT" ]; then
            "$KEX_SCRIPT" "$@"
        else
            echo "KeX desktop engine not found: $KEX_SCRIPT"
            exit 1
        fi
        ;;
    nh|nethunter)
        if [ -f "$NH_SCRIPT" ]; then
            "$NH_SCRIPT" "$@"
        else
            echo "NetHunter CLI wrapper not found: $NH_SCRIPT"
            exit 1
        fi
        ;;
    service|services|daemon|daemons)
        if [ -f "$SERVICE_SCRIPT" ]; then
            "$SERVICE_SCRIPT" "$@"
        else
            echo "Service manager not found: $SERVICE_SCRIPT"
            exit 1
        fi
        ;;
    keys|keyboard|extra-keys)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" keys "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    wifi|wlan)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" wifi "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    torch|flashlight)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" torch "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    root|su|tsu)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" root "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    ui|oneui|asterix-ui)
        if [ -f "${ASTERIX_ROOT}/desktop-env/asterix-ui/asterix_ui_server.py" ] && command -v python3 >/dev/null 2>&1; then
            if [ "${1:-}" = "theme" ]; then
                bash "${ASTERIX_ROOT}/desktop-env/asterix-ui/apply-oneui-kex.sh"
            else
                python3 "${ASTERIX_ROOT}/desktop-env/asterix-ui/asterix_ui_server.py" "$@"
            fi
        else
            echo "ASTERIX One UI engine or python3 not available."
            exit 1
        fi
        ;;
    caps|capabilities|perms)
        echo "ASTERIX Mobile Capability Audit:"
        if [ "$(id -u 2>/dev/null || echo 1000)" -eq 0 ]; then
            echo "  [ROOT] Running with UID 0 (raw sockets, SYN scan, su mounts available)."
        else
            echo "  [ROOTLESS] Running as unprivileged Android app UID ($(id -u 2>/dev/null || echo 'user'))."
            echo "    - Supported: TCP connect scans, web/API audits, SSH/HTTP/Tor, KeX GUI, Debian PRoot, One UI."
            echo "    - Restricted by Android kernel/SELinux: Wi-Fi monitor injection, raw SYN/OS scans (requires su/tsu)."
        fi
        ;;
    membox|zram|lowram)
        if [ -f "${ASTERIX_ROOT}/scripts-hub/ax-membox.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-membox.py" "$@"
        else
            echo "MemBox engine or python3 not available."
            exit 1
        fi
        ;;
    kali-repo|kali)
        if [ -f "$DEBIAN_SCRIPT" ]; then
            "$DEBIAN_SCRIPT" kali-repo "$@"
        elif [ -f "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" kali-repo "$@"
        else
            echo "Debian rootless script not found: $DEBIAN_SCRIPT"
            exit 1
        fi
        ;;
    install|pkg-install)
        if [ -f "$DEBIAN_SCRIPT" ]; then
            "$DEBIAN_SCRIPT" install "$@"
        elif [ -f "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" install "$@"
        else
            echo "Debian rootless script not found: $DEBIAN_SCRIPT"
            exit 1
        fi
        ;;
    folder|folders)
        if [ -f "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" ] && command -v python3 >/dev/null 2>&1; then
            python3 "${ASTERIX_ROOT}/scripts-hub/ax-debian-manager.py" folder "$@"
        elif [ -f "$DEBIAN_SCRIPT" ]; then
            "$DEBIAN_SCRIPT" folder "$@"
        else
            echo "Folder manager engine not found."
            exit 1
        fi
        ;;
    ai)
        if [ -f "$AI_SCRIPT" ]; then
            "$AI_SCRIPT"
        else
            echo "AI startup script not found: $AI_SCRIPT"
            exit 1
        fi
        ;;
    web-structure|webstructure|web-source)
        if [ -f "$WEB_SCRIPT" ]; then
            "$WEB_SCRIPT" "$@"
        else
            echo "Web structure script not found: $WEB_SCRIPT"
            exit 1
        fi
        ;;
    curl-tree)
        if [ -f "$WEB_SCRIPT" ]; then
            "$WEB_SCRIPT" --tree "$@"
        else
            echo "Web structure script not found: $WEB_SCRIPT"
            exit 1
        fi
        ;;
    webdump)
        if [ -f "$WEB_SCRIPT" ]; then
            url="${1:-}"
            dir="${2:-./site_dump}"
            if [ -z "$url" ]; then
                echo "Usage: asterix-mobile webdump <url> [output_dir]"
                exit 1
            fi
            "$WEB_SCRIPT" "$url" --dump "$dir"
        else
            echo "Web structure script not found: $WEB_SCRIPT"
            exit 1
        fi
        ;;
    toolbox|sys|mobile-sys)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    battery|hw|hardware)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" battery "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    clean|purge|optimize)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" clean "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    doctor|heal|repair)
        if [ -f "$TOOLBOX_SCRIPT" ]; then
            "$TOOLBOX_SCRIPT" doctor "$@"
        else
            echo "Toolbox script not found: $TOOLBOX_SCRIPT"
            exit 1
        fi
        ;;
    tracker)
        if [ -f "$TARGET_SCRIPT" ]; then
            "$TARGET_SCRIPT" "$@"
        else
            echo "Tracker script not found: $TARGET_SCRIPT"
            exit 1
        fi
        ;;
    sweep)
        if [ -f "$TARGET_SCRIPT" ]; then
            "$TARGET_SCRIPT" "$@" --sweep
        else
            echo "Tracker script not found: $TARGET_SCRIPT"
            exit 1
        fi
        ;;
    theme)
        theme_name="${1:-matrix}"
        shift || true
        if [ -f "$BOOT_SCRIPT" ]; then
            "$BOOT_SCRIPT" --theme="$theme_name" "$@"
        else
            echo "Boot script not found: $BOOT_SCRIPT"
            exit 1
        fi
        ;;
    help|-h|--help)
        usage
        ;;
    *)
        usage
        exit 1
        ;;
esac
