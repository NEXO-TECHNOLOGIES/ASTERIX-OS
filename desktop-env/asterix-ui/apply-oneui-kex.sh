#!/usr/bin/env bash
# =====================================================================
# ASTERIX One UI — GTK3 & XFCE4 / KeX Desktop Theme Configurator
# Adapts Samsung One UI layout principles (bottom floating dock,
# OLED dark slate cards, rounded corners, high-legibility spacing)
# for Linux Desktop and Termux KeX / X11 environments.
# =====================================================================

set -e

GTK3_DIR="${HOME}/.config/gtk-3.0"
mkdir -p "$GTK3_DIR"

echo "[*] Installing ASTERIX One UI Dark GTK3 stylesheet..."
cat << 'CSS' > "${GTK3_DIR}/gtk.css"
/* ASTERIX One UI Dark — Rounded Squircle & OLED Cyber Palette */
@define-color theme_bg_color #0b0e14;
@define-color theme_fg_color #f3f6fc;
@define-color theme_base_color #111622;
@define-color theme_selected_bg_color #3b82f6;
@define-color theme_selected_fg_color #ffffff;

window, dialog, messagedialog {
    background-color: #0b0e14;
    color: #f3f6fc;
}

headerbar {
    background: linear-gradient(180deg, #151b28, #0f141e);
    border-bottom: 1px solid rgba(0, 229, 255, 0.18);
    border-radius: 16px 16px 0 0;
    min-height: 44px;
    padding: 0 12px;
}

button {
    border-radius: 14px;
    padding: 6px 14px;
    background-color: #182032;
    color: #f3f6fc;
    border: 1px solid rgba(255, 255, 255, 0.08);
}

button:hover {
    border-color: #00e5ff;
    background-color: #1e2940;
}

entry, textview {
    border-radius: 14px;
    background-color: #111622;
    color: #f3f6fc;
    border: 1px solid rgba(255, 255, 255, 0.10);
}

/* Floating One UI Bottom Dock Styling for XFCE4 Panel */
.xfce4-panel {
    background-color: rgba(17, 22, 34, 0.92);
    border: 1px solid rgba(0, 229, 255, 0.22);
    border-radius: 22px;
}
CSS

if command -v xfconf-query >/dev/null 2>&1; then
    echo "[*] Configuring XFCE4 panel to One UI floating bottom dock..."
    xfconf-query -c xfce4-panel -p /panels/panel-1/position -s "p=8;x=0;y=0" 2>/dev/null || true
    xfconf-query -c xfce4-panel -p /panels/panel-1/size -s 44 2>/dev/null || true
    xfconf-query -c xfce4-panel -p /panels/panel-1/length -s 86 2>/dev/null || true
    xfconf-query -c xfwm4 -p /general/theme -s "Default-xhdpi" 2>/dev/null || true
fi

APP_DIR="${HOME}/.local/share/applications"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
mkdir -p "$APP_DIR"

if [ -f "${REPO_ROOT}/desktop-env/applications/asterix-ui.desktop" ]; then
    cp "${REPO_ROOT}/desktop-env/applications/asterix-ui.desktop" "${APP_DIR}/"
    chmod +x "${APP_DIR}/asterix-ui.desktop" 2>/dev/null || true
fi

echo "[OK] ASTERIX One UI desktop theme applied."
echo "     Launch dashboard anytime with: ax ui start"
