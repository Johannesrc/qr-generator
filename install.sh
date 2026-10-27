#!/usr/bin/env bash
set -euo pipefail

APP_ID="com.johannes.generadorqr"
BIN_NAME="generador-qr"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BIN_DIR="${HOME}/.local/bin"
APPS_DIR="${HOME}/.local/share/applications"
HICOLOR_DIR="${HOME}/.local/share/icons/hicolor"
RESOLUCIONES=("512x512" "256x256" "128x128" "64x64" "48x48")

echo "============================================================"
echo " Instalador de Escritorio: Generador de Códigos QR (${APP_ID})"
echo "============================================================"

# ------------------------------------------------------------------------------
# Paso 1: Compilación / Preparación optimizada del entorno y binario
# ------------------------------------------------------------------------------
echo "[1/4] Preparando y compilando el proyecto en modo optimizado (release)..."

# Cargar entornos de herramientas de usuario si existen
if [ -f "${HOME}/.cargo/env" ]; then
    # shellcheck disable=SC1091
    source "${HOME}/.cargo/env"
fi
export PATH="${HOME}/.local/bin:${HOME}/.cargo/bin:${PATH}"

if [ ! -x "${PROJECT_DIR}/.venv/bin/python" ]; then
    if command -v uv >/dev/null 2>&1; then
        (cd "${PROJECT_DIR}" && uv sync --frozen 2>/dev/null || uv sync)
    elif command -v docker >/dev/null 2>&1; then
        echo "  -> Entorno local no encontrado; sincronizando mediante contenedor Docker..."
        docker run --rm \
            -u "$(id -u):$(id -g)" \
            -v "${PROJECT_DIR}:/workspace" \
            -w /workspace \
            ghcr.io/astral-sh/uv:python3.13-bookworm-slim \
            uv sync
    else
        echo "[!] Error: No se encontró 'uv' ni un entorno '.venv' válido." >&2
        exit 1
    fi
fi

# Precompilar bytecode optimizado (.opt-1.pyc y .opt-2.pyc)
"${PROJECT_DIR}/.venv/bin/python" -O -m compileall -q -f "${PROJECT_DIR}/generar_qr.py" "${PROJECT_DIR}/gui.py"

mkdir -p "${PROJECT_DIR}/build"
cat > "${PROJECT_DIR}/build/${BIN_NAME}" <<EOF
#!/usr/bin/env bash
set -euo pipefail
exec "${PROJECT_DIR}/.venv/bin/python" -O "${PROJECT_DIR}/generar_qr.py" "\$@"
EOF
chmod 755 "${PROJECT_DIR}/build/${BIN_NAME}"

# ------------------------------------------------------------------------------
# Paso 2: Instalación del binario en ~/.local/bin
# ------------------------------------------------------------------------------
echo "[2/4] Instalando ejecutable en ${BIN_DIR}/${BIN_NAME}..."
mkdir -p "${BIN_DIR}"
install -m 755 "${PROJECT_DIR}/build/${BIN_NAME}" "${BIN_DIR}/${BIN_NAME}"

# ------------------------------------------------------------------------------
# Paso 3: Conversión e instalación de iconos PNG RGBA en hicolor
# ------------------------------------------------------------------------------
echo "[3/4] Generando e instalando iconos PNG RGBA en ${HICOLOR_DIR}..."

LOGO_SRC=""
if [ -f "${PROJECT_DIR}/assets/logo.webp" ]; then
    LOGO_SRC="${PROJECT_DIR}/assets/logo.webp"
elif [ -f "${PROJECT_DIR}/assets/icon.png" ]; then
    LOGO_SRC="${PROJECT_DIR}/assets/icon.png"
else
    echo "[!] Error: No se encontró 'assets/logo.webp' ni 'assets/icon.png'." >&2
    exit 1
fi

for res in "${RESOLUCIONES[@]}"; do
    mkdir -p "${HICOLOR_DIR}/${res}/apps"
done

if [ -x "${PROJECT_DIR}/.venv/bin/python" ]; then
    "${PROJECT_DIR}/.venv/bin/python" - "${LOGO_SRC}" "${HICOLOR_DIR}" "${APP_ID}" <<'PYEOF'
import os
import sys
from PIL import Image

logo_src, hicolor_dir, app_id = sys.argv[1], sys.argv[2], sys.argv[3]
sizes = [512, 256, 128, 64, 48]

with Image.open(logo_src) as img:
    img_rgba = img.convert("RGBA")
    for s in sizes:
        out_dir = os.path.join(hicolor_dir, f"{s}x{s}", "apps")
        out_path = os.path.join(out_dir, f"{app_id}.png")
        resized = img_rgba.resize((s, s), Image.Resampling.LANCZOS)
        resized.save(out_path, format="PNG", optimize=True)
        os.chmod(out_path, 0o644)
PYEOF
elif command -v python3 >/dev/null 2>&1 && python3 -c "import gi; gi.require_version('GdkPixbuf', '2.0'); from gi.repository import GdkPixbuf" >/dev/null 2>&1; then
    python3 - "${LOGO_SRC}" "${HICOLOR_DIR}" "${APP_ID}" <<'PYEOF'
import os
import sys
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

logo_src, hicolor_dir, app_id = sys.argv[1], sys.argv[2], sys.argv[3]
for s in (512, 256, 128, 64, 48):
    out_path = os.path.join(hicolor_dir, f"{s}x{s}", "apps", f"{app_id}.png")
    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(logo_src, s, s, True)
    pixbuf.savev(out_path, "png", [], [])
    os.chmod(out_path, 0o644)
PYEOF
elif command -v ffmpeg >/dev/null 2>&1; then
    for res in "${RESOLUCIONES[@]}"; do
        dim="${res%x*}"
        out_path="${HICOLOR_DIR}/${res}/apps/${APP_ID}.png"
        ffmpeg -y -loglevel error -i "${LOGO_SRC}" -vf "scale=${dim}:${dim},format=rgba" "${out_path}"
        chmod 644 "${out_path}"
    done
else
    echo "[!] Error: No se encontró Pillow, GdkPixbuf ni ffmpeg para convertir los iconos." >&2
    exit 1
fi

# ------------------------------------------------------------------------------
# Paso 4: Lanzador .desktop e invalidación de caché de GNOME Shell
# ------------------------------------------------------------------------------
echo "[4/4] Configurando lanzador .desktop y actualizando cachés de GNOME..."
mkdir -p "${APPS_DIR}"

DESKTOP_TEMPLATE="${PROJECT_DIR}/assets/${APP_ID}.desktop"
DESKTOP_DEST="${APPS_DIR}/${APP_ID}.desktop"
ICON_ABS_512="${HICOLOR_DIR}/512x512/apps/${APP_ID}.png"
BIN_ABS="${BIN_DIR}/${BIN_NAME}"

# Si ya existe el lanzador, eliminarlo primero y refrescar para invalidar caché en GNOME Shell
if [ -f "${DESKTOP_DEST}" ]; then
    rm -f "${DESKTOP_DEST}"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "${APPS_DIR}" >/dev/null 2>&1 || true
    fi
    sleep 0.5
fi

# Asegurar que exista index.theme en hicolor del usuario para gtk-update-icon-cache
if [ ! -f "${HICOLOR_DIR}/index.theme" ] && [ -f "/usr/share/icons/hicolor/index.theme" ]; then
    cp "/usr/share/icons/hicolor/index.theme" "${HICOLOR_DIR}/index.theme"
fi

# Generar .desktop con rutas absolutas para TryExec, Exec e Icon
sed \
    -e "s|^TryExec=.*|TryExec=${BIN_ABS}|" \
    -e "s|^Exec=.*|Exec=${BIN_ABS} --gui|" \
    -e "s|^Icon=.*|Icon=${ICON_ABS_512}|" \
    "${DESKTOP_TEMPLATE}" > "${DESKTOP_DEST}"
chmod 755 "${DESKTOP_DEST}"

# Actualizar bases de datos y cachés del entorno de escritorio
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${APPS_DIR}" >/dev/null 2>&1 || true
fi
if command -v xdg-desktop-menu >/dev/null 2>&1; then
    xdg-desktop-menu forceupdate >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${HICOLOR_DIR}" >/dev/null 2>&1 || true
fi

echo ""
echo "[+] Instalación completada exitosamente:"
echo "    - Binario:   ${BIN_ABS}"
echo "    - Lanzador:  ${DESKTOP_DEST}"
echo "    - Icono 512: ${ICON_ABS_512}"
