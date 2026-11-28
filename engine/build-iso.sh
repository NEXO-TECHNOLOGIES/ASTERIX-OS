#!/usr/bin/env bash
# =====================================================================
# ASTERIX OS - Live ISO Build Engine
# Automated Builder using Debian live-build & Custom Hooks
# =====================================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${CYAN}${BOLD}"
cat << "EOF"
    ___   _____ ______ ______ ____     ____  __  __
   /   | / ___//_  __// ____// __ \   / __ \/ / / /
  / /| | \__ \  / /  / __/  / /_/ /  / / / / / / / 
 / ___ |___/ / / /  / /___ / _, _/  / /_/ / /_/ /  
/_/  |_/____/ /_/  /_____//_/ |_|   \____/\____/   
          LIVE ISO BUILD ENGINE v1.0
EOF
echo -e "${NC}"

if [ "$(id -u)" -ne 0 ]; then
    echo -e "${RED}[!] ERROR: This build engine must be run as root (sudo ./build-iso.sh)${NC}"
    exit 1
fi

WORK_DIR="$(pwd)/asterix-live-build"
DISTRIBUTION="bookworm"
ARCH="amd64"
IMAGE_NAME="asterix-os-v1.0-${ARCH}.iso"

echo -e "${YELLOW}[*] Step 1: Installing Host Build Dependencies...${NC}"
apt-get update
apt-get install -y live-build debootstrap squashfs-tools xorriso isolinux syslinux-efi grub-pc-bin grub-efi-amd64-bin mtools git

echo -e "${YELLOW}[*] Step 2: Initializing Live Build Workspace in ${WORK_DIR}...${NC}"
rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}"
cd "${WORK_DIR}"

echo -e "${YELLOW}[*] Step 3: Configuring Live System Parameters...${NC}"
lb config \
    --distribution "${DISTRIBUTION}" \
    --architectures "${ARCH}" \
    --archive-areas "main contrib non-free non-free-firmware" \
    --bootloader syslinux,grub-efi \
    --binary-images iso-hybrid \
    --iso-application "ASTERIX Security OS" \
    --iso-preparer "ASTERIX OS Project" \
    --iso-publisher "ASTERIX Labs" \
    --iso-volume "ASTERIX_LIVE" \
    --linux-packages "linux-image" \
    --memtest none \
    --system live \
    --bootappend-live "boot=live components username=asterix user-fullname=\"ASTERIX Cyber Operator\" hostname=asterix quiet splash persistence findiso=\${iso_path}"

echo -e "${YELLOW}[*] Step 4: Injecting ASTERIX Package Manifest...${NC}"
mkdir -p config/package-lists
if [ -f "../../engine/packages.list" ]; then
    cp "../../engine/packages.list" config/package-lists/asterix.list.chroot
else
    cat << 'EOF' > config/package-lists/asterix.list.chroot
bash zsh tmux screen htop btop curl wget git sudo ca-certificates
wireshark tshark tcpdump netcat-traditional socat nmap
python3 python3-pip python3-rich dialog whiptail
fdisk parted e2fsprogs dosfstools cryptsetup rsync
network-manager network-manager-gnome wpasupplicant wireless-tools iw
firmware-linux firmware-linux-free firmware-linux-nonfree firmware-iwlwifi firmware-realtek firmware-atheros
plymouth plymouth-themes live-boot live-config live-config-systemd
EOF
fi

echo -e "${YELLOW}[*] Step 5: Injecting ASTERIX Custom Hooks, Rust Engine & UI Assets...${NC}"
mkdir -p config/includes.chroot/usr/local/bin
mkdir -p config/includes.chroot/etc/skel/.config
mkdir -p config/includes.chroot/etc/asterix

# Inject Live User Account & NetworkManager Auto-provisioning Hook
mkdir -p config/hooks/normal
cat << 'ACCOUNT_HOOK' > config/hooks/normal/0050-setup-accounts.hook.chroot
#!/bin/sh
set -e
echo ">>> [ASTERIX HOOK] Provisioning default user (asterix:asterix) and network services..."

# 1. Ensure 'asterix' user exists with bash shell
if ! id -u asterix >/dev/null 2>&1; then
    useradd -m -s /bin/bash -c "ASTERIX Cyber Operator" asterix || true
fi

# 2. Hardcode default credentials matching documentation (asterix:asterix, root:asterix)
echo "asterix:asterix" | chpasswd
echo "root:asterix" | chpasswd

# 3. Add asterix to essential hardware, network, audio, and capture groups
usermod -aG sudo,netdev,audio,video,dialout,plugdev,input,wireshark asterix 2>/dev/null || true

# 4. Sudoers configuration for live session
mkdir -p /etc/sudoers.d
echo "asterix ALL=(ALL:ALL) ALL" > /etc/sudoers.d/asterix
chmod 440 /etc/sudoers.d/asterix

# 5. Enable NetworkManager & DHCP for instant Wi-Fi/Ethernet connectivity
if command -v systemctl >/dev/null 2>&1; then
    systemctl enable NetworkManager 2>/dev/null || true
    systemctl enable systemd-resolved 2>/dev/null || true
fi

# 6. Default DNS Fallback (Cloudflare 1.1.1.1 & Quad9 9.9.9.9)
if [ ! -f /etc/resolv.conf ] || [ ! -s /etc/resolv.conf ]; then
    cat << 'DNS_EOF' > /etc/resolv.conf
nameserver 1.1.1.1
nameserver 9.9.9.9
nameserver 8.8.8.8
DNS_EOF
fi

echo "[[OK]] Accounts and networking hooks installed successfully."
ACCOUNT_HOOK
chmod +x config/hooks/normal/0050-setup-accounts.hook.chroot

# Compile Rust loader if source exists
if [ -d "../../ui-core/asterix-loader" ]; then
    echo -e "${CYAN}[*] Compiling Native Rust Loader & Control Center...${NC}"
    cd "../../ui-core/asterix-loader"
    if command -v cargo >/dev/null 2>&1; then
        cargo build --release
        cp target/release/asterix-loader "$WORK_DIR/config/includes.chroot/usr/local/bin/asterix-loader"
    elif command -v rustc >/dev/null 2>&1; then
        rustc -O -C lto=yes src/main.rs -o "$WORK_DIR/config/includes.chroot/usr/local/bin/asterix-loader"
    fi
    cd "$WORK_DIR"
    chmod +x config/includes.chroot/usr/local/bin/asterix-loader 2>/dev/null || true
fi

# Compile Native Rust Security & Systems Engines (core-utils-rust)
if [ -d "../../core-utils-rust" ]; then
    echo -e "${CYAN}[*] Compiling 5 Native Rust Security Engines (core-utils-rust)...${NC}"
    cd "../../core-utils-rust"
    if command -v cargo >/dev/null 2>&1; then
        cargo build --release
        for eng in asterix-bin-inspector asterix-net-sentinel asterix-crypto-core asterix-sys-mon asterix-guard-engine; do
            if [ -f "target/release/${eng}" ]; then
                cp "target/release/${eng}" "$WORK_DIR/config/includes.chroot/usr/local/bin/${eng}"
                chmod 755 "$WORK_DIR/config/includes.chroot/usr/local/bin/${eng}"
                echo -e "${GREEN}  [[OK]] ${eng} baked into live ISO${NC}"
            fi
        done
    fi
    cd "$WORK_DIR"
    cp -r ../../core-utils-rust config/includes.chroot/etc/asterix/
fi

# Install Master ax and asterix CLI
if [ -f "../../bin/ax" ]; then
    cp "../../bin/ax" config/includes.chroot/usr/local/bin/ax
    chmod 755 config/includes.chroot/usr/local/bin/ax
    ln -sf /usr/local/bin/ax config/includes.chroot/usr/local/bin/asterix
    mkdir -p config/includes.chroot/etc/asterix/bin
    cp "../../bin/ax" config/includes.chroot/etc/asterix/bin/ax
    chmod 755 config/includes.chroot/etc/asterix/bin/ax
else
    # Fallback wrapper
    cat << 'EOF' > config/includes.chroot/usr/local/bin/asterix
#!/bin/bash
if [ -x /usr/local/bin/asterix-loader ]; then
    /usr/local/bin/asterix-loader "$@"
elif [ -f /etc/asterix/loading_screen.sh ]; then
    /etc/asterix/loading_screen.sh
fi
EOF
    chmod +x config/includes.chroot/usr/local/bin/asterix
    ln -sf /usr/local/bin/asterix config/includes.chroot/usr/local/bin/ax
fi

# Copy visual assets and desktop configurations to /etc/asterix
if [ -d "../../ui-core" ]; then
    cp -r ../../ui-core/* config/includes.chroot/etc/asterix/
fi
if [ -d "../../desktop-env" ]; then
    cp -r ../../desktop-env config/includes.chroot/etc/asterix/
    mkdir -p config/includes.chroot/usr/share/applications
    cp ../../desktop-env/applications/*.desktop config/includes.chroot/usr/share/applications/
    mkdir -p config/includes.chroot/etc/xdg/autostart
    cat << 'EOF' > config/includes.chroot/etc/xdg/autostart/asterix-desktop.desktop
[Desktop Entry]
Type=Application
Name=ASTERIX Desktop Initializer
Exec=/etc/asterix/desktop-env/autostart/asterix-init-desktop.sh
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
EOF
fi
if [ -d "../../assets" ]; then
    mkdir -p config/includes.chroot/etc/asterix/assets
    cp -r ../../assets/* config/includes.chroot/etc/asterix/assets/
fi
if [ -d "../../web-dashboard" ]; then
    mkdir -p config/includes.chroot/etc/asterix/web-dashboard
    cp -r ../../web-dashboard/* config/includes.chroot/etc/asterix/web-dashboard/
fi
if [ -d "../../cloud-panel" ]; then
    mkdir -p config/includes.chroot/etc/asterix/cloud-panel
    cp -r ../../cloud-panel/* config/includes.chroot/etc/asterix/cloud-panel/
fi

# Make helper scripts executable and symlink globally
chmod +x config/includes.chroot/etc/asterix/*.sh 2>/dev/null || true
chmod +x config/includes.chroot/etc/asterix/ui-core/*.sh 2>/dev/null || true
chmod +x config/includes.chroot/etc/asterix/scripts-hub/*.sh 2>/dev/null || true
ln -sf /etc/asterix/ui-core/asterix-discord.sh config/includes.chroot/usr/local/bin/as-discord 2>/dev/null || true
ln -sf /etc/asterix/ui-core/asterix-web-portal.sh config/includes.chroot/usr/local/bin/as-portal 2>/dev/null || true
ln -sf /etc/asterix/ui-core/asterix-cloud.sh config/includes.chroot/usr/local/bin/as-cloud 2>/dev/null || true
ln -sf /etc/asterix/scripts-hub/net-recon.sh config/includes.chroot/usr/local/bin/as-netrecon 2>/dev/null || true
ln -sf /etc/asterix/scripts-hub/dev-bootstrap.sh config/includes.chroot/usr/local/bin/as-scaffold 2>/dev/null || true
ln -sf /etc/asterix/scripts-hub/secure-cleanup.sh config/includes.chroot/usr/local/bin/as-cleanup 2>/dev/null || true
ln -sf /etc/asterix/scripts-hub/backup-cloud.sh config/includes.chroot/usr/local/bin/as-backup 2>/dev/null || true

# Compile Native C Systems Utilities
if [ -d "../../core-utils-c" ]; then
    echo -e "${CYAN}[*] Compiling Native C Systems Utilities...${NC}"
    mkdir -p config/hooks/normal
    cat << 'HOOK' > config/hooks/normal/0100-build-c-utils.hook.chroot
#!/bin/sh
set -e
if [ -d /etc/asterix/core-utils-c ]; then
    cd /etc/asterix/core-utils-c
    if command -v gcc >/dev/null 2>&1; then
        ./build.sh
        echo "[[OK]] Native C utilities compiled and installed."
    fi
fi
HOOK
    chmod +x config/hooks/normal/0100-build-c-utils.hook.chroot
    cp -r ../../core-utils-c config/includes.chroot/etc/asterix/
fi

# Compile Native C++ Systems Utilities
if [ -d "../../core-utils-cpp" ]; then
    echo -e "${CYAN}[*] Compiling Native C++ Cyber Utilities...${NC}"
    cat << 'HOOK' > config/hooks/normal/0110-build-cpp-utils.hook.chroot
#!/bin/sh
set -e
if [ -d /etc/asterix/core-utils-cpp ]; then
    cd /etc/asterix/core-utils-cpp
    if command -v g++ >/dev/null 2>&1; then
        make all
        make install
        echo "[[OK]] Native C++ cyber utilities compiled and installed."
    fi
fi
HOOK
    chmod +x config/hooks/normal/0110-build-cpp-utils.hook.chroot
    cp -r ../../core-utils-cpp config/includes.chroot/etc/asterix/
fi

# Compile x86-64 Assembly Engine
if [ -d "../../boot-asm" ]; then
    echo -e "${CYAN}[*] Assembling x86-64 MBR & Raw Syscall Engine...${NC}"
    cat << 'HOOK' > config/hooks/normal/0120-build-asm-utils.hook.chroot
#!/bin/sh
set -e
if [ -d /etc/asterix/boot-asm ]; then
    cd /etc/asterix/boot-asm
    if command -v nasm >/dev/null 2>&1; then
        make all
        make install
        echo "[[OK]] Assembly tools assembled and installed."
    fi
fi
HOOK
    chmod +x config/hooks/normal/0120-build-asm-utils.hook.chroot
    cp -r ../../boot-asm config/includes.chroot/etc/asterix/
fi

# Compile Go Web Recon
if [ -d "../../core-utils-go" ]; then
    echo -e "${CYAN}[*] Building Go Cyber Engine...${NC}"
    cat << 'HOOK' > config/hooks/normal/0130-build-go-utils.hook.chroot
#!/bin/sh
set -e
if [ -d /etc/asterix/core-utils-go/asterix-webrecon ]; then
    cd /etc/asterix/core-utils-go/asterix-webrecon
    if command -v go >/dev/null 2>&1; then
        go build -ldflags="-s -w" -o /usr/local/bin/asterix-webrecon .
        chmod 755 /usr/local/bin/asterix-webrecon
        echo "[[OK]] Go Web Recon compiled and installed."
    fi
fi
HOOK
    chmod +x config/hooks/normal/0130-build-go-utils.hook.chroot
    cp -r ../../core-utils-go config/includes.chroot/etc/asterix/
fi

# Compile System Tracer
if [ -d "../../system-tracer" ]; then
    cp -r ../../system-tracer config/includes.chroot/etc/asterix/
fi

# Copy Scripts Hub
if [ -d "../../scripts-hub" ]; then
    mkdir -p config/includes.chroot/etc/asterix/scripts-hub
    cp -r ../../scripts-hub/* config/includes.chroot/etc/asterix/scripts-hub/
fi

# Inject GRUB & ISOLINUX Dual-Boot Architecture (UEFI & BIOS)
echo -e "${CYAN}[*] Injecting Multi-Profile GRUB & ISOLINUX Bootloader Engine...${NC}"
mkdir -p config/bootloaders/grub-pc
mkdir -p config/bootloaders/grub-efi
mkdir -p config/bootloaders/isolinux
mkdir -p config/includes.binary/boot/grub
mkdir -p config/includes.binary/isolinux

if [ -d "../../engine/grub-theme" ]; then
    cp -r ../../engine/grub-theme/* config/bootloaders/grub-pc/ 2>/dev/null || true
    cp -r ../../engine/grub-theme/* config/bootloaders/grub-efi/ 2>/dev/null || true
    cp -r ../../engine/grub-theme/* config/includes.binary/boot/grub/ 2>/dev/null || true
fi

if [ -d "../../engine/isolinux" ]; then
    cp -r ../../engine/isolinux/* config/bootloaders/isolinux/ 2>/dev/null || true
    cp -r ../../engine/isolinux/* config/includes.binary/isolinux/ 2>/dev/null || true
fi

# Metasploit installer hook
mkdir -p config/hooks/normal
cat << 'EOF' > config/hooks/normal/0900-install-metasploit.hook.chroot
#!/bin/sh
set -e
echo ">>> [ASTERIX HOOK] Installing Metasploit Framework..."
curl -fsSL https://raw.githubusercontent.com/rapid7/metasploit-omnibus/master/config/templates/metasploit-framework-wrappers/msfupdate.erb > /tmp/msfinstall
chmod 755 /tmp/msfinstall
/tmp/msfinstall || echo "[!] Notice: Metasploit setup can be finished post-boot."
rm -f /tmp/msfinstall

# Configure default user bashrc and nanorc
if [ -f "../../desktop-env/nanorc" ]; then
    cp "../../desktop-env/nanorc" config/includes.chroot/etc/skel/.nanorc
fi

if [ -f "../../ui-core/asterix-shell-env.sh" ]; then
    cp "../../ui-core/asterix-shell-env.sh" config/includes.chroot/etc/asterix/asterix-shell-env.sh
fi

cat << 'AUTORUN' >> /etc/skel/.bashrc

# Source ASTERIX Cyber Shell Environment
if [ -f /etc/asterix/asterix-shell-env.sh ]; then
    source /etc/asterix/asterix-shell-env.sh
fi

# Launch ASTERIX OS Native Rust Banner on interactive terminal session
if [ -x /usr/local/bin/asterix-loader ] && [ "$TERM" != "dumb" ]; then
    /usr/local/bin/asterix-loader --boot-only --fast
fi
AUTORUN
EOF
chmod +x config/hooks/normal/0900-install-metasploit.hook.chroot

# Plymouth Boot Animation Theme hook
cat << 'EOF' > config/hooks/normal/0950-install-plymouth.hook.chroot
#!/bin/sh
set -e
echo ">>> [ASTERIX HOOK] Configuring Plymouth Cybernetic Boot Animation..."
if [ -f /etc/asterix/desktop-env/plymouth/install-plymouth.sh ]; then
    bash /etc/asterix/desktop-env/plymouth/install-plymouth.sh || true
fi
EOF
chmod +x config/hooks/normal/0950-install-plymouth.hook.chroot

# ASTERIX One UI 10.5 x Liquid Glass 26 & 1GB Low-RAM ZRAM/ROM Hook
cat << 'EOF' > config/hooks/normal/0960-install-asterix-oneui.hook.chroot
#!/bin/sh
set -e
echo ">>> [ASTERIX HOOK] Applying ASTERIX One UI 10.5 x Liquid Glass 26 Live Desktop..."
if [ -f /etc/asterix/desktop-env/asterix-ui/apply-oneui-kex.sh ]; then
    HOME=/etc/skel bash /etc/asterix/desktop-env/asterix-ui/apply-oneui-kex.sh || true
fi
mkdir -p /etc/sysctl.d
cat << 'SYSCTL' > /etc/sysctl.d/99-asterix-lowram.conf
# ASTERIX Live-ROM & ZRAM 1GB-3GB Compression Optimization
vm.swappiness = 135
vm.page-cluster = 0
vm.vfs_cache_pressure = 75
vm.watermark_scale_factor = 200
SYSCTL
EOF
chmod +x config/hooks/normal/0960-install-asterix-oneui.hook.chroot

echo -e "${YELLOW}[*] Step 6: Building custom ASTERIX microkernel payload...${NC}"
mkdir -p config/includes.binary/boot
if [ -f "../../kernel/bin/asterix-microkernel.elf" ]; then
    cp "../../kernel/bin/asterix-microkernel.elf" "config/includes.binary/boot/asterix-microkernel.elf"
    echo -e "${GREEN}[OK] ASTERIX Freestanding Microkernel bundled into live ISO payload.${NC}"
elif [ -x "../../kernel/build-kernel.sh" ]; then
    (cd "../../" && bash kernel/build-kernel.sh) || true
    if [ -f "../../kernel/bin/asterix-microkernel.elf" ]; then
        cp "../../kernel/bin/asterix-microkernel.elf" "config/includes.binary/boot/asterix-microkernel.elf"
        echo -e "${GREEN}[OK] ASTERIX Freestanding Microkernel built and bundled into live ISO payload.${NC}"
    fi
fi

# Configure GRUB bootloader menu with both Live Environment & Sovereign Microkernel
mkdir -p config/bootloaders/grub-pc
mkdir -p config/bootloaders/grub-efi
cat << 'KERNEL_BOOT' > config/bootloaders/grub-pc/grub.cfg
set default="0"
set timeout=10

# ASTERIX OS multi-profile boot menu
menuentry "ASTERIX OS — Default Live Session (Cyber & Dev Suite)" {
    linux /live/vmlinuz boot=live components username=asterix hostname=asterix quiet splash persistence
    initrd /live/initrd.img
}

menuentry "ASTERIX Sovereign Microkernel (Freestanding Bare-Metal Core)" {
    multiboot /boot/asterix-microkernel.elf
    boot
}

menuentry "ASTERIX OS — Stealth Live Session (RAM-Only)" {
    linux /live/vmlinuz \
        boot=live components username=asterix hostname=asterix \
        quiet splash persistence loglevel=0 vt.global_cursor_default=0 asterix.stealth=1
    initrd /live/initrd.img
}

menuentry "ASTERIX OS — Forensic Live Session (No-Mount, No-Swap)" {
    linux /live/vmlinuz \
        boot=live components username=asterix hostname=asterix \
        noeject noswap noautomount quiet splash persistence
    initrd /live/initrd.img
}

menuentry "Windows 10 / 11 (Host Boot Manager)" {
    insmod chain
    search --no-floppy --set=root --file /EFI/Microsoft/Boot/bootmgfw.efi
    chainloader /EFI/Microsoft/Boot/bootmgfw.efi
}
KERNEL_BOOT
cp config/bootloaders/grub-pc/grub.cfg config/bootloaders/grub-efi/grub.cfg 2>/dev/null || true

echo -e "${YELLOW}[*] Step 7: Building ASTERIX ISO Image (this may take several minutes)...${NC}"
lb build

if [ -f "live-image-amd64.hybrid.iso" ]; then
    mv "live-image-amd64.hybrid.iso" "../${IMAGE_NAME}"
    echo -e "${GREEN}${BOLD}[[OK]] SUCCESS: Built ASTERIX OS ISO: ../${IMAGE_NAME}${NC}"
else
    echo -e "${RED}[!] Notice: Check build logs for artifact output.${NC}"
fi
