# Generador Universal de Códigos QR

Aplicación en Python con interfaz gráfica en **PySide6** y modo CLI para la generación de códigos QR de alta resolución con vista previa en tiempo real, personalización completa de colores, nivel de corrección de errores optimizado e incrustación protegida de logotipos o imágenes centrales.

## Características

- **Interfaz Gráfica Intuitiva (PySide6)**: Formulario completo con paleta de colores interactiva, validación en tiempo real de contraste y formato, selector de logotipo (incluyendo soporte nativo para `.svg` vectorial y corrección de orientación EXIF) y visor con debounce.
- **Generador General y Universal**: Sin textos ni enlaces predeterminados de negocios específicos. Admite cualquier URL, texto plano, credenciales de red, vCard, etc.
- **Visor en Tiempo Real**: Visualización inmediata del código QR a medida que se ingresa el texto, se cambian los colores o se ajusta el logotipo, con escalado nítido adaptado a pantallas HiDPI.
- **Acciones Rápidas**: Botón para exportar/guardar en archivo (`PNG`, `JPEG`, `WebP` o `BMP`) y botón para copiar la imagen directamente al portapapeles del sistema.
- **Protección Inteligente de Logotipo Central**: Fondo protector automático con esquinas redondeadas simétricas, composición alfa sin sangrado de módulos y límite dinámico de tamaño según el nivel de corrección Reed-Solomon (`L`, `M`, `Q`, `H`).
- **Modo CLI Completo**: Ejecución por línea de comandos para automatización y scripts con soporte para todos los parámetros técnicos.

## Requisitos

- [uv](https://docs.astral.sh/uv/) (administrador de paquetes y entornos virtuales de Python)
- Python 3.13 o superior

## Instalación

El proyecto gestiona sus dependencias mediante `uv`. Para sincronizar el entorno local e instalar los paquetes requeridos (incluido PySide6 y Pillow):

```bash
uv sync
```

### Instalación como Aplicación de Escritorio (Ubuntu / GNOME)

Puedes instalar la aplicación a nivel de usuario (sin `sudo`) para que aparezca en el menú de aplicaciones de GNOME, en el Dock y como comando `generador-qr` en `~/.local/bin`:

```bash
# Instalar binario, iconos hicolor (48x48 a 512x512) y lanzador .desktop
./install.sh

# Desinstalar limpiamente del sistema de usuario
./uninstall.sh
```

## Ejecución

### 1. Interfaz Gráfica (Modo Recomendado)

Para iniciar la aplicación gráfica con el formulario y visor en tiempo real:

```bash
# Mediante el script automático
./run.sh

# O directamente con uv
uv run python generar_qr.py --gui
```

### 2. Modo Línea de Comandos (CLI)

Puedes generar códigos QR directamente desde la terminal pasando el contenido deseado:

```bash
# Ejemplo básico
./run.sh -u "https://mi-sitio-web.com" -o "mi_codigo.png"

# Con logotipo central (PNG/JPG/SVG), tamaño personalizado y colores
./run.sh -u "https://mi-sitio-web.com" -l "ruta/al/logo.svg" -s 0.24 -c "#0f4c81" -b "#ffffff" -o "qr_corporativo.png"

# Ver todas las opciones disponibles
./run.sh --help
```

## Opciones de Línea de Comandos

| Parámetro | Argumento | Valor por defecto | Descripción |
|---|---|---|---|
| `-u`, `--url` | `<TEXTO/URL>` | *Ninguno* (requerido en CLI) | Texto, enlace o contenido a codificar |
| `-l`, `--logo` | `<RUTA>` | `None` | Ruta de la imagen o logotipo central (`PNG`, `JPG`, `WEBP`, `BMP`, `SVG`) |
| `-s`, `--logo-size` | `<PROPORCIÓN>` | `0.22` | Proporción del logotipo respecto a la matriz del QR (`0.05` a `0.30`) |
| `-o`, `--output` | `<ARCHIVO>` | `codigo_qr.png` | Nombre y ruta del archivo de imagen resultante (`PNG`, `JPG`, `WEBP`, `BMP`) |
| `-c`, `--color` | `<COLOR>` | `#1a1a1a` | Color de los módulos del QR (HEX o nombre) |
| `-b`, `--bg` | `<COLOR>` | `#ffffff` | Color de fondo del QR (HEX, nombre o `transparent`) |
| `-e`, `--error-correction` | `[L, M, Q, H]` | `H` | Nivel de corrección de errores (`L`: ~7%, `M`: ~15%, `Q`: ~25%, `H`: ~30%) |
| `--box-size` | `<PÍXELES>` | `16` | Resolución en píxeles por cada módulo del QR (`1` a `64`) |
| `--border` | `<MÓDULOS>` | `4` | Ancho del margen perimetral (*Quiet Zone*) en módulos (`0` a `20`) |
| `--gui` | *Flag* | *False* | Fuerza el inicio de la interfaz gráfica interactiva |
