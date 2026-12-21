#!/usr/bin/env bash
set -euo pipefail

SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]:-$0}" 2>/dev/null || printf '%s' "${BASH_SOURCE[0]:-$0}")"

# Grant executable permission to this script for future runs if missing
if [[ -f "$SCRIPT_PATH" && ! -x "$SCRIPT_PATH" ]]; then
    chmod +x "$SCRIPT_PATH" 2>/dev/null || true
fi

if [[ "$(uname -s)" != "Linux" ]]; then
    echo "This script is intended for Linux only."
    exit 1
fi

# Elevate privileges automatically if not running as root
if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
    if command -v pkexec >/dev/null 2>&1; then
        exec pkexec env DISPLAY="${DISPLAY:-}" XAUTHORITY="${XAUTHORITY:-}" bash "$SCRIPT_PATH" "$@"
    elif command -v sudo >/dev/null 2>&1; then
        exec sudo bash "$SCRIPT_PATH" "$@"
    else
        echo "[ERROR] Root privileges are required (install pkexec or sudo)."
        exit 1
    fi
fi

RULES_FILE="/etc/udev/rules.d/51-android.rules"

# Add plugdev group only if it exists on the system (common on Debian/Ubuntu, optional on Fedora/Arch)
GROUP_PART=""
if getent group plugdev >/dev/null 2>&1; then
    GROUP_PART=', GROUP="plugdev"'
fi

RULE_GOOGLE="SUBSYSTEM==\"usb\", ATTR{idVendor}==\"18d1\", MODE=\"0666\", TAG+=\"uaccess\"${GROUP_PART}"
RULE_XIAOMI="SUBSYSTEM==\"usb\", ATTR{idVendor}==\"2717\", MODE=\"0666\", TAG+=\"uaccess\"${GROUP_PART}"

echo "Configuring udev rules for ADB and Fastboot (Google 18d1 / Xiaomi 2717)..."

touch "$RULES_FILE"

if ! grep -qi 'idVendor}=="18d1"' "$RULES_FILE"; then
    echo "$RULE_GOOGLE" >> "$RULES_FILE"
    echo "[OK] Added rule for idVendor=18d1 (Google / Fastboot)"
else
    echo "[INFO] Rule for idVendor=18d1 already exists"
fi

if ! grep -qi 'idVendor}=="2717"' "$RULES_FILE"; then
    echo "$RULE_XIAOMI" >> "$RULES_FILE"
    echo "[OK] Added rule for idVendor=2717 (Xiaomi)"
else
    echo "[INFO] Rule for idVendor=2717 already exists"
fi

chmod a+r "$RULES_FILE"
udevadm control --reload-rules
udevadm trigger

echo "Done! If your device is already connected via USB, please reconnect the cable."
