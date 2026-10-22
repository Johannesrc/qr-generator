#!/usr/bin/env python3
import argparse
import os
import qrcode
from PIL import Image, ImageDraw

def crear_qr_personalizado(
    url: str,
    archivo_salida: str = "qr_pan_aleman.png",
    ruta_logo: str = None,
    color_qr: str = "#1a1a1a",
    color_fondo: str = "#ffffff",
    proporcion_logo: float = 0.22
):
    # 1. Configurar matriz QR con máxima corrección de errores (H = ~30%)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=16,  # Alta resolución por módulo
        border=4,     # Margen estándar (Quiet Zone) requerido por los lectores
    )
    qr.add_data(url)
    qr.make(fit=True)

    # 2. Generar imagen base en modo RGBA
    img_qr = qr.make_image(fill_color=color_qr, back_color=color_fondo).convert("RGBA")
    ancho_qr, alto_qr = img_qr.size

    # 3. Procesar e incrustar foto/logo si se proporciona
    if ruta_logo and os.path.exists(ruta_logo):
        logo = Image.open(ruta_logo).convert("RGBA")

        # Calcular tamaño máximo seguro del logo (22% del ancho del QR por defecto)
        tam_max_logo = int(ancho_qr * proporcion_logo)
        logo.thumbnail((tam_max_logo, tam_max_logo), Image.Resampling.LANCZOS)
        ancho_logo, alto_logo = logo.size

        # Crear un fondo limpio (padding) detrás del logo para no confundir al escáner
        padding = 12
        tam_fondo = (ancho_logo + padding * 2, alto_logo + padding * 2)
        fondo_logo = Image.new("RGBA", tam_fondo, (0, 0, 0, 0))

        # Dibujar rectángulo con esquinas redondeadas del color de fondo del QR
        draw = ImageDraw.Draw(fondo_logo)
        draw.rounded_rectangle(
            [(0, 0), tam_fondo],
            radius=16,
            fill=color_fondo
        )

        # Pegar el logo sobre su marco protector
        fondo_logo.paste(logo, (padding, padding), mask=logo)

        # Calcular coordenadas centrales en el QR
        pos_x = (ancho_qr - tam_fondo[0]) // 2
        pos_y = (alto_qr - tam_fondo[1]) // 2

        # Superponer el bloque del logo en el centro del QR
        img_qr.paste(fondo_logo, (pos_x, pos_y), mask=fondo_logo)
    elif ruta_logo:
        print(f"[!] Advertencia: No se encontró la imagen '{ruta_logo}'. Se generará sin foto.")

    # 4. Guardar archivo final
    img_qr.save(archivo_salida, format="PNG", optimize=True)
    print(f"[+] QR generado exitosamente: {os.path.abspath(archivo_salida)} ({ancho_qr}x{alto_qr} px)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generador de QR personalizado con opción de foto central.")
    parser.add_argument("-u", "--url", default="https://pan-aleman-artesanal.netlify.app/", help="URL o texto a codificar")
    parser.add_argument("-l", "--logo", default=None, help="Ruta de la foto o logo (PNG/JPG)")
    parser.add_argument("-o", "--output", default="qr_pan_aleman.png", help="Nombre del archivo de salida")
    parser.add_argument("-c", "--color", default="#1a1a1a", help="Color del QR en formato HEX o nombre (ej. '#3b2314')")
    parser.add_argument("-b", "--bg", default="#ffffff", help="Color de fondo en formato HEX (ej. '#fdfbf7')")

    args = parser.parse_args()

    crear_qr_personalizado(
        url=args.url,
        archivo_salida=args.output,
        ruta_logo=args.logo,
        color_qr=args.color,
        color_fondo=args.bg
    )
