#!/usr/bin/env bash
set -euo pipefail

APP_ID="com.johannes.generadorqr"
BIN_NAME="generador-qr"

BIN_FILE="${HOME}/.local/bin/${BIN_NAME}"
DESKTOP_FILE="${HOME}/.local/share/applications/${APP_ID}.desktop"
HICOLOR_DIR="${HOME}/.local/share/icons/hicolor"
RESOLUCIONES=("512x512" "256x256" "128x128" "64x64" "48x48")

echo "==============================================================="
echo " Desinstalador de Escritorio: Generador de Códigos QR (${APP_ID})"
echo "==============================================================="

if [ -f "${BIN_FILE}" ]; then
    rm -f "${BIN_FILE}"
    echo "[-] Eliminado binario: ${BIN_FILE}"
fi

if [ -f "${DESKTOP_FILE}" ]; then
    rm -f "${DESKTOP_FILE}"
    echo "[-] Eliminado lanzador: ${DESKTOP_FILE}"
fi

for res in "${RESOLUCIONES[@]}"; do
    icon_file="${HICOLOR_DIR}/${res}/apps/${APP_ID}.png"
    if [ -f "${icon_file}" ]; then
        rm -f "${icon_file}"
        echo "[-] Eliminado icono (${res}): ${icon_file}"
    fi
done

# Refrescar cachés del escritorio
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${HOME}/.local/share/applications" >/dev/null 2>&1 || true
fi
if command -v xdg-desktop-menu >/dev/null 2>&1; then
    xdg-desktop-menu forceupdate >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1 && [ -d "${HICOLOR_DIR}" ]; then
    gtk-update-icon-cache -f -t "${HICOLOR_DIR}" >/dev/null 2>&1 || true
fi

echo "[+] Desinstalación completada limpiamente."
