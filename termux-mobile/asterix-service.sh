#!/usr/bin/env bash
# =====================================================================
# ASTERIX OS - Mobile Service & Daemon Manager (`ax service`)
# Version: 2.1.0
# Manages background cyber services on phone: SSH, HTTP, VNC, Tor, DB
# NetHunter-grade service control with status, ports, and IP detection.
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

PID_DIR="$HOME/.asterix_services"
mkdir -p "$PID_DIR" 2>/dev/null || true

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEX_SCRIPT="${SCRIPT_DIR}/asterix-kex.sh"

get_ip() {
    local ip; ip=$(ip route get 1.1.1.1 2>/dev/null | awk '/src/{print $7}' | head -1 || echo "127.0.0.1")
    echo "$ip"
}

banner() {
    echo -e "${C_CYAN}${C_BOLD}"
    cat << 'EOF'
  +----------------------------------------------------------------------+
  |   [SVC] ASTERIX MOBILE BACKGROUND SERVICES ENGINE v2.1               |
  |   [ SSH Server * HTTP Drop * KeX VNC * Tor Proxy * Database ]        |
  +----------------------------------------------------------------------+
EOF
    echo -e "${C_RESET}"
}

usage() {
    banner
    echo -e "  ${C_YELLOW}Usage:${C_RESET} ${C_WHITE}ax service <action> [service_name]${C_RESET}\n"
    echo -e "  ${C_CYAN}Actions:${C_RESET}"
    echo -e "    ${C_GREEN}start <service>${C_RESET}       Start background service"
    echo -e "    ${C_GREEN}stop <service>${C_RESET}        Stop background service"
    echo -e "    ${C_GREEN}restart <service>${C_RESET}     Restart background service"
    echo -e "    ${C_GREEN}status [service]${C_RESET}      Show runtime status and listening ports"
    echo -e "    ${C_GREEN}list${C_RESET}                  List all available mobile services"
    echo -e "    ${C_GREEN}help${C_RESET}                  Show this manual\n"
    echo -e "  ${C_CYAN}Available Services:${C_RESET}"
    echo -e "    ${C_WHITE}ssh | sshd${C_RESET}            OpenSSH Remote Access Server (Port 8022 / 2222)"
    echo -e "    ${C_WHITE}web | http${C_RESET}            Lightweight HTTP File Server (Port 8080)"
    echo -e "    ${C_WHITE}vnc | kex${C_RESET}             KeX GUI VNC Desktop Server (Port 5901)"
    echo -e "    ${C_WHITE}tor${C_RESET}                   Tor SOCKS5 Privacy Proxy (Port 9050)"
    echo -e "    ${C_WHITE}postgres | pgsql${C_RESET}      PostgreSQL Database for Metasploit\n"
}

is_port_listening() {
    local port="$1"
    if command -v netstat >/dev/null 2>&1; then
        netstat -tlpn 2>/dev/null | grep -q ":${port}[[:space:]]"
        return $?
    elif command -v ss >/dev/null 2>&1; then
        ss -tlpn 2>/dev/null | grep -q ":${port}[[:space:]]"
        return $?
    fi
    return 1
}

is_pid_alive() {
    local pid_file="$1"
    if [ -f "$pid_file" ]; then
        local pid; pid=$(cat "$pid_file" 2>/dev/null || echo "")
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

start_ssh() {
    echo -e "  ${C_CYAN}[*] Starting OpenSSH Server...${C_RESET}"
    if command -v sshd >/dev/null 2>&1; then
        # Termux native sshd
        sshd 2>/dev/null || true
        sleep 1
        local ip; ip=$(get_ip)
        echo -e "  ${C_GREEN}[OK] OpenSSH Server running on port 8022.${C_RESET}"
        echo -e "  ${C_WHITE}Connect from PC: ${C_CYAN}ssh $(whoami)@${ip} -p 8022${C_RESET}\n"
    else
        echo -e "  ${C_YELLOW}[!] sshd not found in Termux. Run: pkg install openssh${C_RESET}"
    fi
}

stop_ssh() {
    echo -e "  ${C_YELLOW}[*] Stopping OpenSSH Server...${C_RESET}"
    pkill -f sshd 2>/dev/null || true
    echo -e "  ${C_GREEN}[OK] OpenSSH Server stopped.${C_RESET}\n"
}

start_web() {
    local port="8080"
    local pid_file="$PID_DIR/web.pid"
    if is_pid_alive "$pid_file"; then
        echo -e "  ${C_YELLOW}[!] Web Server is already running on port ${port}.${C_RESET}"
        return 0
    fi

    local root_dir="${HOME}/asterix_persistent"
    [ -d "$root_dir" ] || root_dir="$HOME"

    echo -e "  ${C_CYAN}[*] Starting HTTP File Server on port ${port} (Root: ${root_dir})...${C_RESET}"
    if command -v python3 >/dev/null 2>&1; then
        (cd "$root_dir" && python3 -m http.server "$port" >/dev/null 2>&1 & echo $! > "$pid_file")
        sleep 1
        local ip; ip=$(get_ip)
        echo -e "  ${C_GREEN}[OK] HTTP File Server active at: ${C_CYAN}http://${ip}:${port}/${C_RESET}\n"
    else
        echo -e "  ${C_RED}[!] Python 3 not found.${C_RESET}"
    fi
}

stop_web() {
    echo -e "  ${C_YELLOW}[*] Stopping HTTP File Server...${C_RESET}"
    local pid_file="$PID_DIR/web.pid"
    if [ -f "$pid_file" ]; then
        local pid; pid=$(cat "$pid_file" 2>/dev/null || echo "")
        [ -n "$pid" ] && kill "$pid" 2>/dev/null || true
        rm -f "$pid_file"
    fi
    pkill -f "http.server 8080" 2>/dev/null || true
    echo -e "  ${C_GREEN}[OK] HTTP File Server stopped.${C_RESET}\n"
}

start_tor() {
    local pid_file="$PID_DIR/tor.pid"
    if is_port_listening 9050 || is_pid_alive "$pid_file"; then
        echo -e "  ${C_YELLOW}[!] Tor proxy is already listening on 127.0.0.1:9050.${C_RESET}"
        return 0
    fi

    echo -e "  ${C_CYAN}[*] Starting Tor SOCKS5 Proxy...${C_RESET}"
    if command -v tor >/dev/null 2>&1; then
        tor --RunAsDaemon 1 >/dev/null 2>&1 || tor &
        sleep 2
        echo -e "  ${C_GREEN}[OK] Tor active on SOCKS5 proxy 127.0.0.1:9050.${C_RESET}\n"
    else
        echo -e "  ${C_YELLOW}[!] Tor not installed. Run: pkg install tor${C_RESET}"
    fi
}

stop_tor() {
    echo -e "  ${C_YELLOW}[*] Stopping Tor Proxy...${C_RESET}"
    pkill -f "tor" 2>/dev/null || true
    rm -f "$PID_DIR/tor.pid"
    echo -e "  ${C_GREEN}[OK] Tor stopped.${C_RESET}\n"
}

start_vnc() {
    if [ -f "$KEX_SCRIPT" ]; then
        bash "$KEX_SCRIPT" start
    else
        echo -e "${C_RED}[!] KeX script not found: $KEX_SCRIPT${C_RESET}"
    fi
}

stop_vnc() {
    if [ -f "$KEX_SCRIPT" ]; then
        bash "$KEX_SCRIPT" stop
    else
        pkill -f Xvnc 2>/dev/null || true
    fi
}

start_postgres() {
    echo -e "  ${C_CYAN}[*] Starting PostgreSQL Database (Debian Rootless)...${C_RESET}"
    local deb_root="${PREFIX:-/data/data/com.termux/files/usr}/var/lib/proot-distro/installed-rootfs/debian"
    if [ -d "$deb_root" ]; then
        proot-distro login debian -- bash -c "service postgresql start 2>/dev/null || /etc/init.d/postgresql start 2>/dev/null || su - postgres -c '/usr/lib/postgresql/*/bin/pg_ctl -D /var/lib/postgresql/data start' 2>/dev/null" || true
        echo -e "  ${C_GREEN}[OK] PostgreSQL startup triggered.${C_RESET}\n"
    else
        echo -e "  ${C_YELLOW}[!] Debian PRoot not installed. Run: ax debian doctor --fix${C_RESET}"
    fi
}

stop_postgres() {
    echo -e "  ${C_YELLOW}[*] Stopping PostgreSQL Database...${C_RESET}"
    local deb_root="${PREFIX:-/data/data/com.termux/files/usr}/var/lib/proot-distro/installed-rootfs/debian"
    if [ -d "$deb_root" ]; then
        proot-distro login debian -- bash -c "service postgresql stop 2>/dev/null || /etc/init.d/postgresql stop 2>/dev/null" || true
    fi
    echo -e "  ${C_GREEN}[OK] PostgreSQL stopped.${C_RESET}\n"
}

cmd_status() {
    banner
    local ip; ip=$(get_ip)
    echo -e "  ${C_CYAN}${C_BOLD}[ MOBILE SERVICES RUNTIME STATUS ]${C_RESET}"
    echo -e "  * Phone Host IP:    ${C_GREEN}${ip}${C_RESET}\n"

    printf "  %-18s %-10s %-16s %s\n" "SERVICE" "STATUS" "PORT" "DETAILS"
    echo -e "  ----------------------------------------------------------------------"

    # SSH
    local ssh_stat="STOPPED" ssh_col="$C_GRAY"
    if pgrep -f sshd >/dev/null 2>&1; then
        ssh_stat="RUNNING"
        ssh_col="$C_GREEN"
    fi
    printf "  %-18s %b%-10s%b %-16s %s\n" "OpenSSH Server" "$ssh_col" "$ssh_stat" "$C_RESET" "8022 / 22" "ssh $(whoami)@${ip} -p 8022"

    # Web
    local web_stat="STOPPED" web_col="$C_GRAY"
    if is_pid_alive "$PID_DIR/web.pid" || pgrep -f "http.server 8080" >/dev/null 2>&1; then
        web_stat="RUNNING"
        web_col="$C_GREEN"
    fi
    printf "  %-18s %b%-10s%b %-16s %s\n" "HTTP Drop Server" "$web_col" "$web_stat" "$C_RESET" "8080" "http://${ip}:8080/"

    # KeX
    local kex_stat="STOPPED" kex_col="$C_GRAY"
    if pgrep -f "Xvnc.*:1" >/dev/null 2>&1; then
        kex_stat="RUNNING"
        kex_col="$C_GREEN"
    fi
    printf "  %-18s %b%-10s%b %-16s %s\n" "KeX VNC Desktop" "$kex_col" "$kex_stat" "$C_RESET" "5901 (:1)" "NetHunter KeX / bVNC"

    # Tor
    local tor_stat="STOPPED" tor_col="$C_GRAY"
    if pgrep -f "tor" >/dev/null 2>&1 || is_port_listening 9050; then
        tor_stat="RUNNING"
        tor_col="$C_GREEN"
    fi
    printf "  %-18s %b%-10s%b %-16s %s\n" "Tor SOCKS5" "$tor_col" "$tor_stat" "$C_RESET" "9050" "SOCKS5 Proxy 127.0.0.1:9050"

    # PostgreSQL
    local pg_stat="STOPPED" pg_col="$C_GRAY"
    if pgrep -f "postgres" >/dev/null 2>&1 || is_port_listening 5432; then
        pg_stat="RUNNING"
        pg_col="$C_GREEN"
    fi
    printf "  %-18s %b%-10s%b %-16s %s\n" "PostgreSQL" "$pg_col" "$pg_stat" "$C_RESET" "5432" "Metasploit Database"

    echo ""
}

ACTION="${1:-status}"
shift || true
SVC="${1:-}"

case "$ACTION" in
    start)
        case "${SVC,,}" in
            ssh|sshd) start_ssh ;;
            web|http) start_web ;;
            vnc|kex) start_vnc ;;
            tor) start_tor ;;
            postgres|pgsql) start_postgres ;;
            all)
                start_ssh
                start_web
                start_vnc
                ;;
            *)
                echo -e "${C_RED}Error: Unknown service '${SVC}'. Use: ssh, web, vnc, tor, postgres${C_RESET}"
                exit 1
                ;;
        esac
        ;;
    stop|kill)
        case "${SVC,,}" in
            ssh|sshd) stop_ssh ;;
            web|http) stop_web ;;
            vnc|kex) stop_vnc ;;
            tor) stop_tor ;;
            postgres|pgsql) stop_postgres ;;
            all)
                stop_ssh
                stop_web
                stop_vnc
                stop_tor
                stop_postgres
                ;;
            *)
                echo -e "${C_RED}Error: Unknown service '${SVC}'. Use: ssh, web, vnc, tor, postgres${C_RESET}"
                exit 1
                ;;
        esac
        ;;
    restart)
        case "${SVC,,}" in
            ssh|sshd) stop_ssh; sleep 1; start_ssh ;;
            web|http) stop_web; sleep 1; start_web ;;
            vnc|kex) stop_vnc; sleep 1; start_vnc ;;
            tor) stop_tor; sleep 1; start_tor ;;
            postgres|pgsql) stop_postgres; sleep 1; start_postgres ;;
            *)
                echo -e "${C_RED}Error: Unknown service '${SVC}'.${C_RESET}"
                exit 1
                ;;
        esac
        ;;
    status|info)
        cmd_status
        ;;
    list|ls)
        banner
        echo -e "  Available Services: ssh, web, vnc, tor, postgres\n"
        ;;
    help|-h|--help)
        usage
        ;;
    *)
        usage
        exit 1
        ;;
esac
