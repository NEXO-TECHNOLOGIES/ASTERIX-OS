#!/usr/bin/env bash
# =====================================================================
# ASTERIX OS - NetHunter Compatibility & Fast PRoot CLI (`nh` / `ax-nh`)
# Version: 2.1.0
# Provides seamless Kali NetHunter-style mobile commands:
#   nh           -> Interactive rootless Debian shell
#   nh -r        -> Interactive root shell
#   nh -c "cmd"  -> Non-interactive command execution
#   nh kex       -> KeX desktop manager
#   nh service   -> Mobile service manager
# =====================================================================

set -u

C_RESET='\033[0m'
C_BOLD='\033[1m'
C_CYAN='\033[38;5;51m'
C_GREEN='\033[38;5;46m'
C_YELLOW='\033[38;5;220m'
C_RED='\033[38;5;196m'
C_MAGENTA='\033[38;5;201m'
C_WHITE='\033[38;5;231m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASTERIX_ROOT="$(dirname "$SCRIPT_DIR")"
PERSIST="${HOME}/asterix_persistent"
[ -d "$HOME/.asterix_storage" ] && PERSIST="${HOME}/.asterix_storage"

usage() {
    cat << 'EOF'
  +----------------------------------------------------------------------+
  |   [NH] ASTERIX NETHUNTER-COMPATIBLE FAST MOBILE CLI                  |
  +----------------------------------------------------------------------+

  Usage:
    nh                 Enter Debian Rootless environment
    nh -r              Enter Debian Rootless as ROOT user
    nh -c "<cmd>"      Run command inside Debian Rootless and exit
    nh kex [start|stop|status|passwd]   KeX graphical desktop manager
    nh service [start|stop|status] <svc> Mobile services manager
    nh install <pkg>   Install package via APT inside Debian
    nh update          Update Debian package lists & upgrade
    nh doctor          Run rootless integrity diagnostics
    nh repair          Auto-heal APT sandbox, DNS, /dev/shm
    nh help            Show this help guide

  Examples:
    nh
    nh -r
    nh -c "nmap -sV 192.168.1.1"
    nh kex start
    nh service start ssh
EOF
}

# If no args, enter interactive shell
if [ $# -eq 0 ]; then
    exec proot-distro login --link2symlink \
        --bind "${ASTERIX_ROOT}:/opt/ASTERIX-OS" \
        --bind "${PERSIST}:/asterix_persistent" \
        $([ -d "/sdcard" ] && [ -w "/sdcard" ] && echo "--bind /sdcard:/sdcard") \
        debian
fi

FIRST="$1"
shift || true

case "$FIRST" in
    -r|--root|root)
        exec proot-distro login --user root --link2symlink \
            --bind "${ASTERIX_ROOT}:/opt/ASTERIX-OS" \
            --bind "${PERSIST}:/asterix_persistent" \
            $([ -d "/sdcard" ] && [ -w "/sdcard" ] && echo "--bind /sdcard:/sdcard") \
            debian
        ;;
    -c)
        CMD_STR="$*"
        if [ -z "$CMD_STR" ]; then
            echo -e "${C_RED}Error: -c requires a command string${C_RESET}"
            exit 1
        fi
        exec proot-distro login --link2symlink \
            --bind "${ASTERIX_ROOT}:/opt/ASTERIX-OS" \
            --bind "${PERSIST}:/asterix_persistent" \
            $([ -d "/sdcard" ] && [ -w "/sdcard" ] && echo "--bind /sdcard:/sdcard") \
            debian -- bash -c "$CMD_STR"
        ;;
    kex)
        KEX_SCRIPT="${SCRIPT_DIR}/asterix-kex.sh"
        if [ -f "$KEX_SCRIPT" ]; then
            exec bash "$KEX_SCRIPT" "$@"
        else
            echo "KeX script not found: $KEX_SCRIPT"
            exit 1
        fi
        ;;
    service|services|svc)
        SVC_SCRIPT="${SCRIPT_DIR}/asterix-service.sh"
        if [ -f "$SVC_SCRIPT" ]; then
            exec bash "$SVC_SCRIPT" "$@"
        else
            echo "Service script not found: $SVC_SCRIPT"
            exit 1
        fi
        ;;
    install|apt-get|apt)
        exec proot-distro login debian -- apt-get install -y "$@"
        ;;
    update)
        exec proot-distro login debian -- bash -c "apt-get update && apt-get upgrade -y"
        ;;
    doctor|check)
        DEB_SCRIPT="${SCRIPT_DIR}/debian-rootless.sh"
        exec bash "$DEB_SCRIPT" doctor "$@"
        ;;
    repair|fix)
        DEB_SCRIPT="${SCRIPT_DIR}/debian-rootless.sh"
        exec bash "$DEB_SCRIPT" fix "$@"
        ;;
    help|-h|--help)
        usage
        ;;
    *)
        # Passthrough command
        exec proot-distro login --link2symlink \
            --bind "${ASTERIX_ROOT}:/opt/ASTERIX-OS" \
            --bind "${PERSIST}:/asterix_persistent" \
            $([ -d "/sdcard" ] && [ -w "/sdcard" ] && echo "--bind /sdcard:/sdcard") \
            debian -- "$FIRST" "$@"
        ;;
esac
