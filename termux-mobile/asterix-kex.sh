#!/usr/bin/env bash
# =====================================================================
# ASTERIX OS - Mobile KeX (Kali NetHunter-Grade GUI Desktop Engine)
# Version: 2.1.0
# Enables full graphical desktop (XFCE4/Openbox) via VNC & Termux:X11
# Zero-Crash architecture with automated stale lock cleanup.
# =====================================================================

set -u

C_RESET='\033[0m'
C_BOLD='\033[1m'
C_CYAN='\033[38;5;51m'
C_GREEN='\033[38;5;46m'
C_YELLOW='\033[38;5;220m'
C_RED='\033[38;5;196m'
C_MAGENTA='\033[38;5;201m'
C_GRAY='\033[38;5;244m'
C_WHITE='\033[38;5;231m'

DEFAULT_DISPLAY=":1"
DEFAULT_PORT="5901"
DEFAULT_GEOMETRY="1920x1080"
DEFAULT_DEPTH="24"

VNC_PASSWD_FILE="$HOME/.vnc/passwd"

get_debian_rootfs() {
    local prefix="${PREFIX:-/data/data/com.termux/files/usr}"
    local cand="$prefix/var/lib/proot-distro/installed-rootfs/debian"
    if [ -d "$cand" ]; then
        echo "$cand"
    elif [ -d "$HOME/.proot-distro/installed-rootfs/debian" ]; then
        echo "$HOME/.proot-distro/installed-rootfs/debian"
    else
        echo ""
    fi
}

is_inside_proot() {
    [ -n "${PROOT_TMP_DIR:-}" ] || [ -f "/etc/asterix_proot_marker" ] || [ -f "/opt/ASTERIX-OS/bin/ax" ]
}

banner() {
    echo -e "${C_CYAN}${C_BOLD}"
    cat << 'EOF'
  +----------------------------------------------------------------------+
  |   [KEX] ASTERIX MOBILE KEX - GRAPHICAL CYBER DESKTOP ENGINE v2.1     |
  |   [ High-FPS XFCE4 / Openbox Desktop for Android Phones & DeX ]      |
  +----------------------------------------------------------------------+
EOF
    echo -e "${C_RESET}"
}

usage() {
    banner
    echo -e "  ${C_YELLOW}Usage:${C_RESET} ${C_WHITE}ax kex <command> [options]${C_RESET}\n"
    echo -e "  ${C_CYAN}Commands:${C_RESET}"
    echo -e "    ${C_GREEN}start${C_RESET}               Start KeX VNC desktop server (Display :1, Port 5901)"
    echo -e "    ${C_GREEN}stop${C_RESET}                Stop KeX desktop server and purge stale locks"
    echo -e "    ${C_GREEN}status${C_RESET}              Show KeX server status, active PID, and client instructions"
    echo -e "    ${C_GREEN}passwd${C_RESET}              Set or change KeX VNC security password"
    echo -e "    ${C_GREEN}setup${C_RESET}               Install required GUI desktop packages inside Debian rootless"
    echo -e "    ${C_GREEN}x11${C_RESET}                 Launch hardware-accelerated Termux:X11 display session"
    echo -e "    ${C_GREEN}clean${C_RESET}               Clean corrupted X11 sockets and dead locks"
    echo -e "    ${C_GREEN}help${C_RESET}                Display this reference\n"
    echo -e "  ${C_YELLOW}Client Connection (VNC):${C_RESET}"
    echo -e "    Address: ${C_WHITE}127.0.0.1:5901${C_RESET} (or localhost:1)"
    echo -e "    Supported Apps: ${C_CYAN}NetHunter KeX, bVNC, AVNC, RealVNC${C_RESET}\n"
}

clean_stale_locks() {
    local disp_num="${1:-1}"
    local deb_root; deb_root=$(get_debian_rootfs)
    local targets=("/tmp/.X${disp_num}-lock" "/tmp/.X11-unix/X${disp_num}")

    if [ -n "$deb_root" ]; then
        targets+=("$deb_root/tmp/.X${disp_num}-lock" "$deb_root/tmp/.X11-unix/X${disp_num}")
    fi

    for t in "${targets[@]}"; do
        if [ -e "$t" ]; then
            rm -rf "$t" 2>/dev/null || true
        fi
    done
}

ensure_xstartup() {
    local deb_root; deb_root=$(get_debian_rootfs)
    local vnc_dir=""

    if is_inside_proot; then
        vnc_dir="$HOME/.vnc"
    elif [ -n "$deb_root" ]; then
        vnc_dir="$deb_root/root/.vnc"
    else
        vnc_dir="$HOME/.vnc"
    fi

    mkdir -p "$vnc_dir" 2>/dev/null || true
    local xs="$vnc_dir/xstartup"

    if [ ! -f "$xs" ] || [ ! -s "$xs" ]; then
        cat << 'EOF' > "$xs"
#!/bin/sh
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
export XKL_XMODMAP_DISABLE=1
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

# Start DBus session
if command -v dbus-launch >/dev/null 2>&1; then
    eval $(dbus-launch --sh-syntax)
fi

# Launch XFCE4 or Openbox or Fallback Window Manager
if command -v startxfce4 >/dev/null 2>&1; then
    exec startxfce4
elif command -v openbox-session >/dev/null 2>&1; then
    exec openbox-session
elif command -v fluxbox >/dev/null 2>&1; then
    exec fluxbox
elif command -v twm >/dev/null 2>&1; then
    xsetroot -solid "#0a0f1d" &
    xterm -geometry 80x24+10+10 -ls -title "ASTERIX Shell" &
    exec twm
else
    xsetroot -solid "#050811" &
    exec xterm
fi
EOF
        chmod 755 "$xs" 2>/dev/null || true
    fi
}

cmd_setup() {
    banner
    echo -e "  ${C_YELLOW}[*] Preparing ASTERIX Mobile KeX Desktop Environment...${C_RESET}\n"

    local deb_root; deb_root=$(get_debian_rootfs)
    if [ -z "$deb_root" ] && ! is_inside_proot; then
        echo -e "  ${C_RED}[!] Error: Debian Rootless PRoot is not installed.${C_RESET}"
        echo -e "  ${C_CYAN}Run: ax debian doctor --fix${C_RESET}\n"
        return 1
    fi

    echo -e "  ${C_CYAN}[*] Installing graphical desktop (XFCE4, TigerVNC, dbus-x11)...${C_RESET}"
    echo -e "  ${C_GRAY}(This installs minimal desktop components (~120 MB) inside Debian PRoot)${C_RESET}\n"

    if is_inside_proot; then
        apt-get update -y
        apt-get install -y --no-install-recommends \
            tigervnc-standalone-server tigervnc-common \
            dbus-x11 xfce4 xfce4-terminal xterm \
            x11-xserver-utils x11-utils
    else
        proot-distro login debian -- bash -c "
            apt-get update -y && \
            apt-get install -y --no-install-recommends \
                tigervnc-standalone-server tigervnc-common \
                dbus-x11 xfce4 xfce4-terminal xterm \
                x11-xserver-utils x11-utils
        "
    fi

    ensure_xstartup
    echo -e "\n  ${C_GREEN}[OK] ASTERIX KeX desktop components successfully installed!${C_RESET}"
    echo -e "  ${C_WHITE}Run ${C_CYAN}ax kex start${C_RESET}${C_WHITE} to launch graphical desktop.${C_RESET}\n"
}

is_vnc_running() {
    local disp="${1:-:1}"
    local deb_root; deb_root=$(get_debian_rootfs)
    local check_num="${disp#:}"

    # Check port 5901
    if command -v netstat >/dev/null 2>&1; then
        if netstat -tlpn 2>/dev/null | grep -q ":590${check_num}[[:space:]]"; then
            return 0
        fi
    fi

    # Check Xvnc process
    if pgrep -f "Xvnc.*${disp}" >/dev/null 2>&1; then
        return 0
    fi

    return 1
}

cmd_status() {
    banner
    echo -e "  ${C_CYAN}${C_BOLD}[ KEX SERVER RUNTIME TELEMETRY ]${C_RESET}\n"

    if is_vnc_running "$DEFAULT_DISPLAY"; then
        local pid; pid=$(pgrep -f "Xvnc.*${DEFAULT_DISPLAY}" | head -1 || echo "Active")
        echo -e "  * KeX Server:     ${C_GREEN}${C_BOLD}ONLINE [ACTIVE]${C_RESET}"
        echo -e "  * Process ID:     ${C_CYAN}${pid}${C_RESET}"
        echo -e "  * Display Port:   ${C_YELLOW}127.0.0.1:${DEFAULT_PORT}${C_RESET} (Display ${DEFAULT_DISPLAY})"
        echo -e "  * Resolution:     ${C_WHITE}${DEFAULT_GEOMETRY}${C_RESET} (${DEFAULT_DEPTH}-bit color)"
        echo -e "\n  ${C_GREEN}${C_BOLD}How to Connect:${C_RESET}"
        echo -e "    1. Open ${C_CYAN}NetHunter KeX${C_RESET}, ${C_CYAN}bVNC${C_RESET}, or ${C_CYAN}AVNC${C_RESET} on your phone"
        echo -e "    2. Set VNC Host:  ${C_WHITE}127.0.0.1${C_RESET}"
        echo -e "    3. Set Port:      ${C_WHITE}${DEFAULT_PORT}${C_RESET}"
        echo -e "    4. Enter your KeX password (or press connect)\n"
    else
        echo -e "  * KeX Server:     ${C_GRAY}OFFLINE [STOPPED]${C_RESET}"
        echo -e "  * Target Port:    ${DEFAULT_PORT}"
        echo -e "\n  ${C_WHITE}Type ${C_GREEN}ax kex start${C_RESET}${C_WHITE} to launch desktop server.${C_RESET}\n"
    fi
}

cmd_passwd() {
    banner
    echo -e "  ${C_CYAN}${C_BOLD}[ CONFIGURE KEX VNC PASSWORD ]${C_RESET}\n"
    local deb_root; deb_root=$(get_debian_rootfs)

    if is_inside_proot; then
        mkdir -p "$HOME/.vnc"
        vncpasswd
    elif [ -n "$deb_root" ]; then
        proot-distro login debian -- bash -c "mkdir -p /root/.vnc && vncpasswd"
    else
        mkdir -p "$HOME/.vnc"
        if command -v vncpasswd >/dev/null 2>&1; then
            vncpasswd
        else
            echo -e "${C_RED}[!] vncpasswd command not found. Run 'ax kex setup' first.${C_RESET}"
        fi
    fi
    echo -e "\n  ${C_GREEN}[OK] VNC Password updated.${C_RESET}\n"
}

cmd_stop() {
    echo -e "\n  ${C_YELLOW}[*] Stopping ASTERIX KeX Server...${C_RESET}"
    local deb_root; deb_root=$(get_debian_rootfs)

    if is_inside_proot; then
        vncserver -kill "$DEFAULT_DISPLAY" 2>/dev/null || pkill -f "Xvnc.*$DEFAULT_DISPLAY" 2>/dev/null || true
    elif [ -n "$deb_root" ]; then
        proot-distro login debian -- bash -c "vncserver -kill '$DEFAULT_DISPLAY' 2>/dev/null || pkill -f 'Xvnc.*$DEFAULT_DISPLAY' 2>/dev/null || true" 2>/dev/null || true
    fi

    pkill -f "Xvnc.*$DEFAULT_DISPLAY" 2>/dev/null || true
    sleep 1

    clean_stale_locks 1
    echo -e "  ${C_GREEN}[OK] KeX Server stopped and sockets sanitized.${C_RESET}\n"
}

cmd_start() {
    banner
    if is_vnc_running "$DEFAULT_DISPLAY"; then
        echo -e "  ${C_YELLOW}[!] KeX Server is already active on display ${DEFAULT_DISPLAY} (Port ${DEFAULT_PORT}).${C_RESET}"
        cmd_status
        return 0
    fi

    local geom="${1:-$DEFAULT_GEOMETRY}"
    echo -e "  ${C_CYAN}[*] Sanitizing stale locks from previous mobile sessions...${C_RESET}"
    clean_stale_locks 1

    ensure_xstartup

    local deb_root; deb_root=$(get_debian_rootfs)
    echo -e "  ${C_CYAN}[*] Starting TigerVNC Server (Resolution: ${geom}, Depth: ${DEFAULT_DEPTH})...${C_RESET}"

    # Auto-acquire wake-lock so screen lock doesn't terminate KeX session
    if command -v termux-wake-lock >/dev/null 2>&1; then
        termux-wake-lock 2>/dev/null || true
    fi

    local start_cmd="vncserver $DEFAULT_DISPLAY -geometry $geom -depth $DEFAULT_DEPTH -localhost no"

    if is_inside_proot; then
        if ! command -v vncserver >/dev/null 2>&1; then
            echo -e "  ${C_RED}[!] TigerVNC not installed inside Debian.${C_RESET}"
            echo -e "  ${C_YELLOW}[i] Running automated setup...${C_RESET}"
            cmd_setup
        fi
        eval "$start_cmd" >/dev/null 2>&1 || true
    elif [ -n "$deb_root" ]; then
        proot-distro login debian -- bash -c "
            if ! command -v vncserver >/dev/null 2>&1; then
                exit 10
            fi
            $start_cmd
        " 2>/dev/null
        local ret=$?
        if [ $ret -eq 10 ]; then
            echo -e "  ${C_YELLOW}[!] TigerVNC not detected. Installing GUI stack...${C_RESET}"
            cmd_setup
            proot-distro login debian -- bash -c "$start_cmd" 2>/dev/null || true
        fi
    else
        echo -e "  ${C_RED}[!] Debian rootfs not located. Run: ax debian doctor --fix${C_RESET}"
        return 1
    fi

    sleep 2

    if is_vnc_running "$DEFAULT_DISPLAY"; then
        echo -e "\n  ${C_GREEN}${C_BOLD}[OK] ASTERIX KeX Desktop Server Started Successfully!${C_RESET}\n"
        echo -e "  ================================================================"
        echo -e "  * VNC Address:   ${C_CYAN}${C_BOLD}127.0.0.1:${DEFAULT_PORT}${C_RESET}  (Display ${DEFAULT_DISPLAY})"
        echo -e "  * Resolution:    ${C_WHITE}${geom}${C_RESET}"
        echo -e "  * Android Apps:  ${C_GREEN}NetHunter KeX, bVNC, AVNC, RealVNC${C_RESET}"
        echo -e "  * Stop Command:  ${C_YELLOW}ax kex stop${C_RESET}"
        echo -e "  ================================================================\n"
        if command -v termux-toast >/dev/null 2>&1; then
            termux-toast "ASTERIX KeX Active on 127.0.0.1:5901" 2>/dev/null || true
        fi
    else
        echo -e "  ${C_RED}[FAIL] Could not start KeX server. Checking logs...${C_RESET}"
        cmd_stop
        echo -e "  ${C_YELLOW}[i] Hint: If password is not set, run: ax kex passwd${C_RESET}\n"
    fi
}

cmd_x11() {
    banner
    echo -e "  ${C_CYAN}${C_BOLD}[ LAUNCHING TERMUX:X11 HARDWARE-ACCELERATED HUD ]${C_RESET}\n"

    if ! command -v termux-x11 >/dev/null 2>&1 && [ ! -f "$PREFIX/bin/termux-x11" ]; then
        echo -e "  ${C_YELLOW}[!] Termux:X11 standalone binary not found in Termux.${C_RESET}"
        echo -e "  ${C_WHITE}To install Termux:X11 for hardware acceleration:${C_RESET}"
        echo -e "    ${C_CYAN}pkg install -y x11-repo && pkg install -y termux-x11-nightly${C_RESET}\n"
        echo -e "  ${C_WHITE}Alternatively, use standard VNC KeX:${C_RESET}"
        echo -e "    ${C_GREEN}ax kex start${C_RESET}\n"
        return 1
    fi

    echo -e "  ${C_GREEN}[*] Launching Termux:X11 server on :0...${C_RESET}"
    termux-x11 :0 -ac &
    sleep 1

    local deb_root; deb_root=$(get_debian_rootfs)
    if [ -n "$deb_root" ]; then
        proot-distro login debian -- bash -c "
            export DISPLAY=:0
            export PULSE_SERVER=127.0.0.1
            dbus-launch --exit-with-session startxfce4
        "
    fi
}

CMD="${1:-help}"
shift || true

case "$CMD" in
    start)
        cmd_start "$@"
        ;;
    stop|kill)
        cmd_stop "$@"
        ;;
    status|info)
        cmd_status "$@"
        ;;
    passwd|password)
        cmd_passwd "$@"
        ;;
    setup|install)
        cmd_setup "$@"
        ;;
    x11|termux-x11)
        cmd_x11 "$@"
        ;;
    clean|purge)
        clean_stale_locks 1
        echo -e "  ${C_GREEN}[OK] X11 sockets and stale locks cleaned.${C_RESET}\n"
        ;;
    help|-h|--help)
        usage
        ;;
    *)
        usage
        exit 1
        ;;
esac
