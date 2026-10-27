#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Verificar y preparar el entorno virtual si no existe o está incompleto
if [ ! -x "$SCRIPT_DIR/.venv/bin/python" ]; then
    echo "[*] Entorno virtual no encontrado. Creando y sincronizando con uv..."
    (cd "$SCRIPT_DIR" && uv sync)
fi

# Ejecutar el generador conservando el directorio de trabajo actual del usuario
exec "$SCRIPT_DIR/.venv/bin/python" "$SCRIPT_DIR/generar_qr.py" "$@"
