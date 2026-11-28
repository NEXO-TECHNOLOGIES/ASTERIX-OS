#!/usr/bin/env bash
# =====================================================================
# ASTERIX One UI 10.5 x Liquid Glass 26 — Live-Boot & Desktop Theme Engine
# Configures:
#   1. GTK3 Rounded Liquid Glass OLED theme (~/.config/gtk-3.0/gtk.css)
#   2. Picom Dual-Kawase Background Blur + Rounded Corners (picom.conf)
#   3. Translucent Glassy Futuristic Terminals (xfce4-terminal, kitty, alacritty)
#   4. One UI Bottom Floating Dock (XFCE4 panel) + Cyber Glass Bash Prompt
# =====================================================================

set -e

GTK3_DIR="${HOME}/.config/gtk-3.0"
PICOM_DIR="${HOME}/.config/picom"
XFCE_TERM_DIR="${HOME}/.config/xfce4/terminal"
KITTY_DIR="${HOME}/.config/kitty"
ALACRITTY_DIR="${HOME}/.config/alacritty"

mkdir -p "$GTK3_DIR" "$PICOM_DIR" "$XFCE_TERM_DIR" "$KITTY_DIR" "$ALACRITTY_DIR"

echo "[*] Installing ASTERIX One UI 10.5 x Liquid Glass GTK3 stylesheet..."
cat << 'CSS' > "${GTK3_DIR}/gtk.css"
/* ASTERIX One UI 10.5 x Apple Liquid Glass 26 */
@define-color theme_bg_color #050811;
@define-color theme_fg_color #f5f8ff;
@define-color theme_base_color #0e1424;
@define-color theme_selected_bg_color #3b82f6;
@define-color theme_selected_fg_color #ffffff;

window, dialog, messagedialog {
    background-color: rgba(8, 13, 26, 0.90);
    color: #f5f8ff;
}

headerbar {
    background: linear-gradient(180deg, rgba(24, 34, 58, 0.88), rgba(12, 18, 34, 0.88));
    border-top: 1px solid rgba(255, 255, 255, 0.22);
    border-bottom: 1px solid rgba(0, 229, 255, 0.22);
    border-radius: 18px 18px 0 0;
    min-height: 46px;
    padding: 0 14px;
}

button {
    border-radius: 16px;
    padding: 7px 15px;
    background-color: rgba(255, 255, 255, 0.07);
    color: #f5f8ff;
    border: 1px solid rgba(255, 255, 255, 0.14);
}

button:hover {
    border-color: #00e5ff;
    background-color: rgba(0, 229, 255, 0.16);
}

entry, textview {
    border-radius: 16px;
    background-color: rgba(10, 16, 30, 0.82);
    color: #f5f8ff;
    border: 1px solid rgba(255, 255, 255, 0.14);
}

/* Floating One UI Bottom Glass Dock */
.xfce4-panel {
    background-color: rgba(14, 21, 38, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-radius: 26px;
}
CSS

echo "[*] Configuring Picom Dual-Kawase Liquid Glass compositor..."
cat << 'PICOM' > "${PICOM_DIR}/picom.conf"
# ASTERIX Liquid Glass 26 Compositor Config
backend = "glx";
vsync = true;
corner-radius = 18;
round-borders = 1;

shadow = true;
shadow-radius = 22;
shadow-opacity = 0.45;
shadow-offset-x = -10;
shadow-offset-y = -10;

blur: {
  method = "dual_kawase";
  strength = 7;
  background = true;
  background-frame = true;
  background-fixed = true;
}

opacity-rule = [
  "85:class_g = 'Xfce4-terminal'",
  "84:class_g = 'kitty'",
  "85:class_g = 'Alacritty'",
  "92:class_g = 'Thunar'",
  "90:class_g = 'Xfce4-panel'"
];
PICOM

echo "[*] Styling Glassy Futuristic Terminals (xfce4-terminal, kitty, alacritty)..."
cat << 'XFCE_TERM' > "${XFCE_TERM_DIR}/terminalrc"
[Configuration]
BackgroundMode=TERMINAL_BACKGROUND_TRANSPARENT
BackgroundDarkness=0.82
ColorBackground=#060a14
ColorForeground=#eaf6ff
ColorCursor=#00e5ff
ColorSelection=#1e3a8a
ColorPalette=#0b1020;#ff5f57;#10b981;#febc2e;#3b82f6;#a855f7;#00e5ff;#e2e8f0;#334155;#ff8078;#34d399;#fde047;#60a5fa;#c084fc;#67e8f9;#ffffff
FontName=Monospace 11
MiscMenubarDefault=FALSE
MiscBordersDefault=FALSE
MiscToolbarDefault=FALSE
ScrollingBar=TERMINAL_SCROLLBAR_NONE
TitleMode=TERMINAL_TITLE_HIDE
XFCE_TERM

cat << 'KITTY' > "${KITTY_DIR}/kitty.conf"
# ASTERIX Liquid Glass 26 Terminal
background #060a14
foreground #eaf6ff
cursor #00e5ff
background_opacity 0.82
background_blur 24
window_padding_width 14
hide_window_decorations yes
font_size 11.5
color4 #3b82f6
color5 #a855f7
color6 #00e5ff
KITTY

cat << 'ALACRITTY' > "${ALACRITTY_DIR}/alacritty.toml"
[window]
opacity = 0.84
blur = true
decorations = "none"
[window.padding]
x = 14
y = 12
[colors.primary]
background = "#060a14"
foreground = "#eaf6ff"
[colors.cursor]
cursor = "#00e5ff"
ALACRITTY

cat << 'PROMPT' > "${HOME}/.config/asterix-glass-prompt.sh"
# ASTERIX Glassy Futuristic Shell HUD Prompt
if [ -n "${BASH_VERSION:-}" ]; then
    _ax_ram_free() {
        awk '/MemAvailable:/ {printf "%.0fMB", $2/1024}' /proc/meminfo 2>/dev/null || echo "N/A"
    }
    export PS1="\[\033[38;5;51m\]+--[ \[\033[1m\]ASTERIX ONE-UI\[\033[0m\033[38;5;51m\] | \[\033[38;5;46m\]\u@\h\[\033[38;5;51m\] | \[\033[38;5;220m\]\w\[\033[38;5;51m\] ]--[\[\033[38;5;141m\]RAM:\$(_ax_ram_free)\[\033[38;5;51m\]]\n+-->> \[\033[0m\]"
fi
PROMPT

if [ -f "${HOME}/.bashrc" ] && ! grep -q "asterix-glass-prompt.sh" "${HOME}/.bashrc" 2>/dev/null; then
    echo '[ -f "${HOME}/.config/asterix-glass-prompt.sh" ] && . "${HOME}/.config/asterix-glass-prompt.sh"' >> "${HOME}/.bashrc"
fi

if command -v xfconf-query >/dev/null 2>&1; then
    echo "[*] Configuring XFCE4 panel to One UI floating bottom glass dock..."
    xfconf-query -c xfce4-panel -p /panels/panel-1/position -s "p=8;x=0;y=0" 2>/dev/null || true
    xfconf-query -c xfce4-panel -p /panels/panel-1/size -s 46 2>/dev/null || true
    xfconf-query -c xfce4-panel -p /panels/panel-1/length -s 86 2>/dev/null || true
fi

APP_DIR="${HOME}/.local/share/applications"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
mkdir -p "$APP_DIR"

if [ -f "${REPO_ROOT}/desktop-env/applications/asterix-ui.desktop" ]; then
    cp "${REPO_ROOT}/desktop-env/applications/asterix-ui.desktop" "${APP_DIR}/"
    chmod +x "${APP_DIR}/asterix-ui.desktop" 2>/dev/null || true
fi

echo "[OK] ASTERIX One UI 10.5 x Liquid Glass 26 theme & glassy terminals applied."
echo "     Launch dashboard anytime with: ax ui start"
