# Generador QR Personalizado

Script en Python para la generación de códigos QR de alta resolución con nivel de corrección de errores optimizado e incrustación opcional de logotipo o imagen central protegida.

## Requisitos

- [uv](https://docs.astral.sh/uv/) (administrador de paquetes y entornos virtuales de Python)
- Python 3.13 o superior

## Instalación

El proyecto gestiona sus dependencias mediante `uv`. Para sincronizar el entorno local:

```bash
uv sync
```

## Ejecución

### 1. Usando el script automatizado (`run.sh`)

El script `run.sh` se encarga de verificar el entorno virtual, activarlo, ejecutar el generador y desactivarlo al terminar:

```bash
# Ejecución por defecto
./run.sh

# Ver opciones disponibles
./run.sh --help

# Con parámetros personalizados
./run.sh -u "https://pan-aleman-artesanal.netlify.app/" -l "logo.png" -o "mi_qr.png"
```

### 2. Usando `uv` directamente

```bash
uv run python generar_qr.py [OPCIONES]
```

## Opciones de línea de comandos

| Parámetro | Argumento | Valor por defecto | Descripción |
|---|---|---|---|
| `-u`, `--url` | `<URL>` | `https://pan-aleman-artesanal.netlify.app/` | Texto o enlace a codificar |
| `-l`, `--logo` | `<RUTA>` | `None` | Ruta de la imagen o logo central (PNG/JPG) |
| `-o`, `--output` | `<ARCHIVO>` | `qr_pan_aleman.png` | Nombre y ruta del archivo de imagen resultante |
| `-c`, `--color` | `<COLOR>` | `#1a1a1a` | Color del QR en formato hexadecimal o nombre |
| `-b`, `--bg` | `<COLOR>` | `#ffffff` | Color de fondo del QR en formato hexadecimal o nombre |
