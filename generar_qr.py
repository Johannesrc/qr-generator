#!/usr/bin/env python3
"""Generador de códigos QR personalizado con soporte para logotipos centrales."""

import argparse
import os
import sys
from typing import Optional, Tuple, Union
from PIL import Image, ImageColor, ImageDraw, ImageOps
import qrcode
from qrcode.constants import (
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
    ERROR_CORRECT_H,
)
from qrcode.exceptions import DataOverflowError

MAPA_CORRECCION = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H,
}

# Proporción lineal máxima segura del logo respecto a la matriz de datos
# para no exceder la capacidad de recuperación Reed-Solomon de cada nivel.
LIMITE_LOGO_POR_NIVEL = {
    "L": 0.15,
    "M": 0.20,
    "Q": 0.26,
    "H": 0.30,
}

# Límite absoluto de caracteres/bytes en un QR Versión 40 (7089 dígitos numéricos)
MAX_LONGITUD_CONTENIDO = 7089

# Límite de píxeles para el logotipo (previene ataques de descompresión / OOM: ~36 MP)
MAX_PIXELES_LOGO = 36_000_000
TAMANO_CACHE_LOGO = 1024

# Caché en memoria del último logotipo cargado: (clave_archivo, imagen_rgba)
_CACHE_LOGO: Tuple[Optional[Tuple[str, float, int]], Optional[Image.Image]] = (None, None)


def normalizar_color_rgba(
    color: Union[str, Tuple[int, ...]]
) -> Tuple[int, int, int, int]:
    """Valida y convierte un color (HEX, nombre CSS o tupla) a una tupla RGBA (0-255).

    Soporta 'transparent', '#RGB', '#RGBA', '#RRGGBB', '#RRGGBBAA' y nombres estándar.
    """
    if isinstance(color, tuple):
        if len(color) == 3:
            return (int(color[0]), int(color[1]), int(color[2]), 255)
        if len(color) == 4:
            return (int(color[0]), int(color[1]), int(color[2]), int(color[3]))
        raise ValueError(f"Tupla de color inválida: {color}")

    if not isinstance(color, str) or not color.strip():
        raise ValueError("El especificador de color no puede estar vacío.")

    texto = color.strip()
    if texto.lower() == "transparent":
        return (255, 255, 255, 0)

    try:
        rgba = ImageColor.getcolor(texto, "RGBA")
        return (int(rgba[0]), int(rgba[1]), int(rgba[2]), int(rgba[3]))
    except ValueError as exc:
        raise ValueError(
            f"Color inválido '{color}'. Usa formato HEX (ej. '#1a1a1a') o un nombre de color válido."
        ) from exc


def calcular_ratio_contraste(
    color1: Tuple[int, int, int, int],
    color2: Tuple[int, int, int, int],
) -> float:
    """Calcula la relación de contraste WCAG entre dos colores RGBA."""
    def _luminancia(rgba: Tuple[int, int, int, int]) -> float:
        canales = []
        for c in rgba[:3]:
            v = c / 255.0
            canales.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
        return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]

    # Si el fondo es transparente, asumir fondo blanco estándar para el cálculo
    c1 = (255, 255, 255, 255) if color1[3] == 0 else color1
    c2 = (255, 255, 255, 255) if color2[3] == 0 else color2

    l1 = _luminancia(c1)
    l2 = _luminancia(c2)
    mayor, menor = max(l1, l2), min(l1, l2)
    return (mayor + 0.05) / (menor + 0.05)


def _cargar_svg_como_pil(ruta_svg: str, tam_objetivo: int) -> Image.Image:
    """Renderiza un archivo SVG a un objeto PIL.Image RGBA a la resolución indicada."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter
        from PySide6.QtSvg import QSvgRenderer
    except ImportError as exc:
        raise ValueError("Se requiere PySide6 (QtSvg) para procesar logotipos en formato SVG.") from exc

    renderer = QSvgRenderer(ruta_svg)
    if not renderer.isValid():
        raise ValueError(f"El archivo SVG '{ruta_svg}' no es válido o está corrupto.")

    tam_defecto = renderer.defaultSize()
    ancho_orig = max(1, tam_defecto.width())
    alto_orig = max(1, tam_defecto.height())

    escala = min(tam_objetivo / ancho_orig, tam_objetivo / alto_orig)
    ancho_final = max(1, int(round(ancho_orig * escala)))
    alto_final = max(1, int(round(alto_orig * escala)))

    qimage = QImage(ancho_final, alto_final, QImage.Format.Format_RGBA8888)
    qimage.fill(Qt.GlobalColor.transparent)

    painter = QPainter(qimage)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    renderer.render(painter)
    painter.end()

    raw_bytes = bytes(qimage.constBits())[: ancho_final * alto_final * 4]
    return Image.frombytes("RGBA", (ancho_final, alto_final), raw_bytes)


def cargar_imagen_logo(ruta_logo: str, tam_max_logo: int) -> Image.Image:
    """Carga, valida, corrige orientación EXIF y redimensiona el logotipo con caché en memoria."""
    global _CACHE_LOGO

    if not os.path.exists(ruta_logo):
        raise FileNotFoundError(f"No se encontró el archivo de logotipo '{ruta_logo}'.")
    if not os.path.isfile(ruta_logo):
        raise ValueError(f"La ruta de logotipo '{ruta_logo}' no es un archivo válido.")

    ruta_abs = os.path.abspath(ruta_logo)

    if ruta_abs.lower().endswith(".svg"):
        return _cargar_svg_como_pil(ruta_abs, tam_max_logo)

    stat = os.stat(ruta_abs)
    clave_actual = (ruta_abs, stat.st_mtime, stat.st_size)

    clave_cache, img_cache = _CACHE_LOGO
    if clave_cache == clave_actual and img_cache is not None:
        logo = img_cache.copy()
    else:
        with Image.open(ruta_abs) as img_src:
            ancho_src, alto_src = img_src.size
            if ancho_src * alto_src > MAX_PIXELES_LOGO:
                raise ValueError(
                    f"La imagen del logotipo es demasiado grande ({ancho_src}x{alto_src} px). "
                    f"El límite máximo es de {MAX_PIXELES_LOGO:,} píxeles."
                )

            img_orientada = ImageOps.exif_transpose(img_src)
            if max(img_orientada.size) > TAMANO_CACHE_LOGO:
                img_orientada.thumbnail(
                    (TAMANO_CACHE_LOGO, TAMANO_CACHE_LOGO),
                    Image.Resampling.LANCZOS,
                )
            logo_base = img_orientada.convert("RGBA")

        _CACHE_LOGO = (clave_actual, logo_base)
        logo = logo_base.copy()

    logo.thumbnail((tam_max_logo, tam_max_logo), Image.Resampling.LANCZOS)
    return logo


def generar_imagen_qr(
    contenido: str,
    ruta_logo: Optional[str] = None,
    color_qr: str = "#1a1a1a",
    color_fondo: str = "#ffffff",
    proporcion_logo: float = 0.22,
    nivel_correccion: str = "H",
    box_size: int = 16,
    border: int = 4,
    estricto_logo: bool = False,
) -> Image.Image:
    """Genera y retorna un objeto PIL.Image del código QR en modo RGBA.

    :param contenido: Texto, URL o datos a codificar.
    :param ruta_logo: Ruta a una imagen de logotipo (opcional).
    :param color_qr: Color de los módulos del QR (formato HEX o nombre de color).
    :param color_fondo: Color de fondo (formato HEX, 'transparent' o nombre de color).
    :param proporcion_logo: Tamaño del logo relativo al ancho de la matriz del QR (0.05 a 0.30).
    :param nivel_correccion: Nivel de corrección de errores ('L', 'M', 'Q', 'H').
    :param box_size: Tamaño en píxeles de cada módulo/cuadrado (1 a 64).
    :param border: Ancho del margen perimetral (Quiet Zone) en módulos (0 a 20).
    :param estricto_logo: Si es True, lanza excepción cuando falla la carga del logotipo.
    :return: Imagen PIL en modo RGBA.
    """
    if not contenido or not contenido.strip():
        raise ValueError("El contenido del código QR no puede estar vacío.")

    if len(contenido) > MAX_LONGITUD_CONTENIDO:
        raise ValueError(
            f"El contenido ({len(contenido)} caracteres) excede la capacidad máxima de un código QR."
        )

    if box_size < 1 or box_size > 64:
        raise ValueError("El tamaño por módulo (box_size) debe estar entre 1 y 64 píxeles.")

    if border < 0 or border > 20:
        raise ValueError("El margen (border) debe estar entre 0 y 20 módulos.")

    nivel_norm = (nivel_correccion or "H").strip().upper()
    if nivel_norm not in MAPA_CORRECCION:
        raise ValueError(
            f"Nivel de corrección inválido '{nivel_correccion}'. Valores permitidos: L, M, Q, H."
        )
    correccion = MAPA_CORRECCION[nivel_norm]

    rgba_qr = normalizar_color_rgba(color_qr)
    rgba_fondo = normalizar_color_rgba(color_fondo)

    # 1. Configurar y construir matriz QR
    qr = qrcode.QRCode(
        version=None,
        error_correction=correccion,
        box_size=box_size,
        border=border,
    )
    qr.add_data(contenido)
    try:
        qr.make(fit=True)
    except (DataOverflowError, ValueError) as exc:
        raise ValueError(
            "El contenido excede la capacidad máxima de un código QR para el nivel de "
            f"corrección '{nivel_norm}'. Reduce el texto o elige un nivel menor (ej. M o L)."
        ) from exc

    # 2. Renderizar imagen base en modo RGBA mediante buffer directo 1x + escalado NEAREST en C
    matriz = qr.get_matrix()
    num_modulos_total = len(matriz)
    num_modulos_datos = qr.modules_count
    ancho_qr = num_modulos_total * box_size
    alto_qr = ancho_qr

    lut = (bytes(rgba_fondo), bytes(rgba_qr))
    raw_1x = b"".join(lut[celda] for fila in matriz for celda in fila)
    img_qr = Image.frombytes("RGBA", (num_modulos_total, num_modulos_total), raw_1x).resize(
        (ancho_qr, alto_qr),
        Image.Resampling.NEAREST,
    )

    # 3. Procesar e incrustar logotipo si se proporciona
    if ruta_logo and proporcion_logo > 0:
        try:
            # Limitar proporción según el nivel de corrección y sobre el ancho real de la matriz (sin border)
            limite_nivel = LIMITE_LOGO_POR_NIVEL.get(nivel_norm, 0.30)
            proporcion_segura = max(0.05, min(float(proporcion_logo), limite_nivel))
            ancho_matriz_px = num_modulos_datos * box_size

            # Evitar que el bloque del logo invada los patrones buscadores de las esquinas
            max_px_entre_buscadores = max(box_size * 3, (num_modulos_datos - 10) * box_size)
            tam_max_logo = max(8, min(int(ancho_matriz_px * proporcion_segura), max_px_entre_buscadores))

            logo = cargar_imagen_logo(ruta_logo, tam_max_logo)
            ancho_logo, alto_logo = logo.size

            # Crear marco protector con esquinas redondeadas simétricas
            padding = max(2, int(round(ancho_matriz_px * 0.015)))
            tam_fondo = (ancho_logo + padding * 2, alto_logo + padding * 2)

            mascara_marco = Image.new("L", tam_fondo, 0)
            draw_mascara = ImageDraw.Draw(mascara_marco)
            radio_borde = max(4, padding + 4)
            draw_mascara.rounded_rectangle(
                [(0, 0), (tam_fondo[0] - 1, tam_fondo[1] - 1)],
                radius=radio_borde,
                fill=255,
            )

            # Componer el logo sobre el color de fondo usando Porter-Duff alpha_composite
            bloque_logo = Image.new("RGBA", tam_fondo, rgba_fondo)
            bloque_logo.alpha_composite(logo, dest=(padding, padding))

            # Centrar en el QR y reemplazar módulos dentro de la máscara redondeada
            pos_x = (ancho_qr - tam_fondo[0]) // 2
            pos_y = (alto_qr - tam_fondo[1]) // 2
            img_qr.paste(bloque_logo, (pos_x, pos_y), mask=mascara_marco)

        except Exception as error_logo:
            if estricto_logo:
                raise
            print(
                f"[!] Advertencia: No se pudo procesar el logotipo '{ruta_logo}': {error_logo}",
                file=sys.stderr,
            )

    return img_qr


def guardar_imagen_qr(
    img_qr: Image.Image,
    archivo_salida: str = "codigo_qr.png",
) -> str:
    """Guarda un objeto PIL.Image de código QR en disco manejando formatos y canal alfa."""
    if not archivo_salida or not archivo_salida.strip():
        raise ValueError("La ruta del archivo de salida no puede estar vacía.")

    ruta_abs = os.path.abspath(archivo_salida)
    directorio = os.path.dirname(ruta_abs)
    if directorio and not os.path.exists(directorio):
        os.makedirs(directorio, exist_ok=True)

    ext = os.path.splitext(ruta_abs)[1].lower()
    mapa_formatos = {
        ".png": "PNG",
        ".jpg": "JPEG",
        ".jpeg": "JPEG",
        ".webp": "WEBP",
        ".bmp": "BMP",
    }
    formato = mapa_formatos.get(ext, "PNG")

    img_exportar = img_qr
    if formato in ("JPEG", "BMP") and img_exportar.mode == "RGBA":
        # JPEG y BMP estándar no soportan transparencia; aplanar sobre fondo blanco seguro
        extremos_alfa = img_exportar.getchannel("A").getextrema()
        if extremos_alfa[0] < 255:
            lienzo_opaco = Image.new("RGBA", img_exportar.size, (255, 255, 255, 255))
            lienzo_opaco.alpha_composite(img_exportar)
            img_exportar = lienzo_opaco
        img_exportar = img_exportar.convert("RGB")

    kwargs_guardado = {"optimize": True} if formato in ("PNG", "JPEG") else {}
    if formato == "JPEG":
        kwargs_guardado["quality"] = 95

    img_exportar.save(ruta_abs, format=formato, **kwargs_guardado)
    ancho, alto = img_exportar.size
    print(f"[+] QR generado exitosamente: {ruta_abs} ({ancho}x{alto} px)")
    return ruta_abs


def guardar_qr(
    contenido: str,
    archivo_salida: str = "codigo_qr.png",
    ruta_logo: Optional[str] = None,
    color_qr: str = "#1a1a1a",
    color_fondo: str = "#ffffff",
    proporcion_logo: float = 0.22,
    nivel_correccion: str = "H",
    box_size: int = 16,
    border: int = 4,
) -> str:
    """Genera y guarda el código QR en el archivo indicado."""
    img_qr = generar_imagen_qr(
        contenido=contenido,
        ruta_logo=ruta_logo,
        color_qr=color_qr,
        color_fondo=color_fondo,
        proporcion_logo=proporcion_logo,
        nivel_correccion=nivel_correccion,
        box_size=box_size,
        border=border,
    )
    return guardar_imagen_qr(img_qr, archivo_salida=archivo_salida)


def crear_qr_personalizado(
    url: str,
    archivo_salida: str = "codigo_qr.png",
    ruta_logo: Optional[str] = None,
    color_qr: str = "#1a1a1a",
    color_fondo: str = "#ffffff",
    proporcion_logo: float = 0.22,
) -> str:
    """Función de compatibilidad con versiones anteriores."""
    return guardar_qr(
        contenido=url,
        archivo_salida=archivo_salida,
        ruta_logo=ruta_logo,
        color_qr=color_qr,
        color_fondo=color_fondo,
        proporcion_logo=proporcion_logo,
    )


def ejecutar_cli():
    """Ejecuta el generador en modo línea de comandos."""
    parser = argparse.ArgumentParser(
        description="Generador universal de códigos QR con soporte para logotipo central e interfaz gráfica."
    )
    parser.add_argument(
        "-u",
        "--url",
        dest="contenido",
        help="Texto, URL o datos a codificar",
        default=None,
    )
    parser.add_argument(
        "-l",
        "--logo",
        default=None,
        help="Ruta de la foto o logotipo central (PNG/JPG/WEBP/BMP/SVG)",
    )
    parser.add_argument(
        "-s",
        "--logo-size",
        type=float,
        default=0.22,
        help="Proporción del logotipo respecto al QR entre 0.05 y 0.30 (por defecto: 0.22)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="codigo_qr.png",
        help="Nombre y ruta del archivo de salida (por defecto: codigo_qr.png)",
    )
    parser.add_argument(
        "-c",
        "--color",
        default="#1a1a1a",
        help="Color del QR en formato HEX o nombre (ej. '#000000', '#1a1a1a')",
    )
    parser.add_argument(
        "-b",
        "--bg",
        default="#ffffff",
        help="Color de fondo en formato HEX, nombre o 'transparent' (ej. '#ffffff')",
    )
    parser.add_argument(
        "-e",
        "--error-correction",
        default="H",
        type=str.upper,
        choices=["L", "M", "Q", "H"],
        help="Nivel de corrección de errores (L: ~7%%, M: ~15%%, Q: ~25%%, H: ~30%%)",
    )
    parser.add_argument(
        "--box-size",
        type=int,
        default=16,
        help="Resolución en píxeles por cada módulo del QR (por defecto: 16)",
    )
    parser.add_argument(
        "--border",
        type=int,
        default=4,
        help="Ancho del margen perimetral (Quiet Zone) en módulos (por defecto: 4)",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Iniciar la interfaz gráfica de usuario (GUI) en PySide6",
    )

    args = parser.parse_args()

    if args.gui or args.contenido is None:
        if args.contenido is None and not args.gui and len(sys.argv) > 1:
            parser.error(
                "Debes especificar el contenido con -u/--url o iniciar la interfaz con --gui."
            )
        from gui import iniciar_gui
        sys.exit(iniciar_gui())

    try:
        guardar_qr(
            contenido=args.contenido,
            archivo_salida=args.output,
            ruta_logo=args.logo,
            color_qr=args.color,
            color_fondo=args.bg,
            proporcion_logo=args.logo_size,
            nivel_correccion=args.error_correction,
            box_size=args.box_size,
            border=args.border,
        )
    except (ValueError, OSError) as error:
        print(f"[!] Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        from gui import iniciar_gui
        sys.exit(iniciar_gui())
    else:
        ejecutar_cli()
