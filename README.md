# Generador Universal de Códigos QR

Aplicación en Python con interfaz gráfica en **PySide6** y modo CLI para la generación de códigos QR de alta resolución con vista previa en tiempo real, personalización completa de colores, nivel de corrección de errores optimizado e incrustación protegida de logotipos o imágenes centrales.

## Características

- **Interfaz Gráfica Intuitiva (PySide6)**: Formulario completo con paleta de colores interactiva, selector de logotipo con control de tamaño y visor en tiempo real con debounce.
- **Generador General y Universal**: Sin textos ni enlaces predeterminados de negocios específicos. Admite cualquier URL, texto plano, credenciales de red, vCard, etc.
- **Visor en Tiempo Real**: Visualización inmediata del código QR a medida que se ingresa el texto, se cambian los colores o se ajusta el logotipo.
- **Acciones Rápidas**: Botón para exportar/guardar en archivo (PNG o JPEG) y botón para copiar la imagen directamente al portapapeles del sistema.
- **Protección de Logotipo Central**: Fondo protector automático con esquinas redondeadas en el centro para evitar interferencias con los patrones de lectura del escáner.
- **Modo CLI**: Ejecución por línea de comandos para automatización y scripts.

## Requisitos

- [uv](https://docs.astral.sh/uv/) (administrador de paquetes y entornos virtuales de Python)
- Python 3.13 o superior

## Instalación

El proyecto gestiona sus dependencias mediante `uv`. Para sincronizar el entorno local e instalar los paquetes requeridos (incluido PySide6):

```bash
uv sync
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

# Con logotipo central y colores personalizados
./run.sh -u "https://mi-sitio-web.com" -l "ruta/al/logo.png" -c "#0f4c81" -b "#ffffff" -o "qr_corporativo.png"

# Ver todas las opciones disponibles
./run.sh --help
```

## Opciones de Línea de Comandos

| Parámetro | Argumento | Valor por defecto | Descripción |
|---|---|---|---|
| `-u`, `--url` | `<TEXTO/URL>` | *Ninguno* (requerido en CLI) | Texto, enlace o contenido a codificar |
| `-l`, `--logo` | `<RUTA>` | `None` | Ruta de la imagen o logotipo central (PNG, JPG, etc.) |
| `-o`, `--output` | `<ARCHIVO>` | `codigo_qr.png` | Nombre y ruta del archivo de imagen resultante |
| `-c`, `--color` | `<COLOR>` | `#1a1a1a` | Color de los módulos del QR (HEX o nombre) |
| `-b`, `--bg` | `<COLOR>` | `#ffffff` | Color de fondo del QR (HEX o nombre) |
| `-e`, `--error-correction` | `[L, M, Q, H]` | `H` | Nivel de corrección de errores (L: ~7%, M: ~15%, Q: ~25%, H: ~30%) |
| `--gui` | *Flag* | *False* | Fuerza el inicio de la interfaz gráfica interactiva |
