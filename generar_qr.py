#!/usr/bin/env python3
"""Generador de códigos QR personalizado con soporte para logotipos centrales."""

import argparse
import os
import sys
from typing import Optional
from PIL import Image, ImageDraw
import qrcode
from qrcode.constants import (
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
    ERROR_CORRECT_H,
)

MAPA_CORRECCION = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H,
}


def generar_imagen_qr(
    contenido: str,
    ruta_logo: Optional[str] = None,
    color_qr: str = "#1a1a1a",
    color_fondo: str = "#ffffff",
    proporcion_logo: float = 0.22,
    nivel_correccion: str = "H",
    box_size: int = 16,
    border: int = 4,
) -> Image.Image:
    """Genera y retorna un objeto PIL.Image del código QR en modo RGBA.

    :param contenido: Texto, URL o datos a codificar.
    :param ruta_logo: Ruta a una imagen de logotipo (opcional).
    :param color_qr: Color de los módulos del QR (formato HEX o nombre de color).
    :param color_fondo: Color de fondo (formato HEX o nombre de color).
    :param proporcion_logo: Tamaño del logo relativo al ancho total del QR (0.10 a 0.35).
    :param nivel_correccion: Nivel de corrección de errores ('L', 'M', 'Q', 'H').
    :param box_size: Tamaño en píxeles de cada módulo/cuadrado.
    :param border: Ancho del margen perimetral (Quiet Zone) en módulos.
    :return: Imagen PIL en modo RGBA.
    """
    if not contenido or not contenido.strip():
        raise ValueError("El contenido del código QR no puede estar vacío.")

    correccion = MAPA_CORRECCION.get(nivel_correccion.upper(), ERROR_CORRECT_H)

    # 1. Configurar matriz QR
    qr = qrcode.QRCode(
        version=None,
        error_correction=correccion,
        box_size=box_size,
        border=border,
    )
    qr.add_data(contenido)
    qr.make(fit=True)

    # 2. Generar imagen base en modo RGBA
    img_qr = qr.make_image(fill_color=color_qr, back_color=color_fondo).convert("RGBA")
    ancho_qr, alto_qr = img_qr.size

    # 3. Procesar e incrustar logotipo si se proporciona y existe
    if ruta_logo and os.path.exists(ruta_logo):
        try:
            with Image.open(ruta_logo) as img_logo_src:
                logo = img_logo_src.convert("RGBA")

            # Calcular tamaño máximo seguro del logo
            tam_max_logo = max(16, int(ancho_qr * proporcion_logo))
            logo.thumbnail((tam_max_logo, tam_max_logo), Image.Resampling.LANCZOS)
            ancho_logo, alto_logo = logo.size

            # Crear fondo con esquinas redondeadas para proteger el logo
            padding = max(4, int(ancho_qr * 0.015))
            tam_fondo = (ancho_logo + padding * 2, alto_logo + padding * 2)
            fondo_logo = Image.new("RGBA", tam_fondo, (0, 0, 0, 0))

            draw = ImageDraw.Draw(fondo_logo)
            radio_borde = max(4, padding + 4)
            draw.rounded_rectangle(
                [(0, 0), tam_fondo],
                radius=radio_borde,
                fill=color_fondo,
            )

            # Pegar el logo sobre su marco protector
            fondo_logo.paste(logo, (padding, padding), mask=logo)

            # Centrar en el QR
            pos_x = (ancho_qr - tam_fondo[0]) // 2
            pos_y = (alto_qr - tam_fondo[1]) // 2

            # Superponer el bloque del logo en el centro
            img_qr.paste(fondo_logo, (pos_x, pos_y), mask=fondo_logo)
        except Exception as error_logo:
            print(f"[!] Advertencia: No se pudo procesar el logotipo '{ruta_logo}': {error_logo}")
    elif ruta_logo:
        print(f"[!] Advertencia: No se encontró la imagen '{ruta_logo}'. Se generará sin foto.")

    return img_qr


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

    directorio = os.path.dirname(os.path.abspath(archivo_salida))
    if directorio and not os.path.exists(directorio):
        os.makedirs(directorio, exist_ok=True)

    formato = "PNG"
    if archivo_salida.lower().endswith((".jpg", ".jpeg")):
        # JPEG no soporta canal alfa
        img_qr = img_qr.convert("RGB")
        formato = "JPEG"

    img_qr.save(archivo_salida, format=formato, optimize=True)
    ancho, alto = img_qr.size
    ruta_abs = os.path.abspath(archivo_salida)
    print(f"[+] QR generado exitosamente: {ruta_abs} ({ancho}x{alto} px)")
    return ruta_abs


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
        help="Ruta de la foto o logotipo central (PNG/JPG)",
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
        help="Color de fondo en formato HEX o nombre (ej. '#ffffff')",
    )
    parser.add_argument(
        "-e",
        "--error-correction",
        default="H",
        choices=["L", "M", "Q", "H"],
        help="Nivel de corrección de errores (L: ~7%%, M: ~15%%, Q: ~25%%, H: ~30%%)",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Iniciar la interfaz gráfica de usuario (GUI) en PySide",
    )

    args = parser.parse_args()

    if args.gui or args.contenido is None:
        if args.contenido is None and not args.gui and len(sys.argv) > 1:
            parser.error("Debes especificar el contenido con -u/--url o iniciar la interfaz con --gui.")
        # Iniciar GUI
        from gui import iniciar_gui
        sys.exit(iniciar_gui())

    guardar_qr(
        contenido=args.contenido,
        archivo_salida=args.output,
        ruta_logo=args.logo,
        color_qr=args.color,
        color_fondo=args.bg,
        nivel_correccion=args.error_correction,
    )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # Sin argumentos: lanzar interfaz gráfica por defecto
        from gui import iniciar_gui
        sys.exit(iniciar_gui())
    else:
        ejecutar_cli()
