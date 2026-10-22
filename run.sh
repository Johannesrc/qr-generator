#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Verificar y preparar el entorno virtual si no existe
if [ ! -d ".venv" ]; then
    echo "[*] Entorno virtual no encontrado. Creando y sincronizando con uv..."
    uv sync
fi

# Montar (activar) entorno virtual
# shellcheck disable=SC1091
source .venv/bin/activate

# Desmontar (desactivar) al finalizar o en caso de interrupción
cleanup() {
    deactivate 2>/dev/null || true
}
trap cleanup EXIT

# Ejecutar el generador con los parámetros pasados
python generar_qr.py "$@"
