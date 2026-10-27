"""Pruebas unitarias y de integración para el Generador Universal de Códigos QR."""

import os
import subprocess
import tempfile
import unittest
from PIL import Image

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

import generar_qr
from generar_qr import (
    LIMITE_LOGO_POR_NIVEL,
    calcular_ratio_contraste,
    cargar_imagen_logo,
    generar_imagen_qr,
    guardar_imagen_qr,
    guardar_qr,
    normalizar_color_rgba,
)
from gui import APP_ID, BYTES_LOGO_APP, VentanaPrincipal, cargar_icono_aplicacion


class TestGeneradorQR(unittest.TestCase):
    """Pruebas exhaustivas de generación, seguridad, formatos y rendimiento."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_dir = self.temp_dir.name

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_normalizar_color_rgba(self):
        self.assertEqual(normalizar_color_rgba("#1a1a1a"), (26, 26, 26, 255))
        self.assertEqual(normalizar_color_rgba("#fff"), (255, 255, 255, 255))
        self.assertEqual(normalizar_color_rgba("transparent"), (255, 255, 255, 0))
        self.assertEqual(normalizar_color_rgba((10, 20, 30)), (10, 20, 30, 255))

        with self.assertRaises(ValueError):
            normalizar_color_rgba("")
        with self.assertRaises(ValueError):
            normalizar_color_rgba("#111222333")
        with self.assertRaises(ValueError):
            normalizar_color_rgba("color_inexistente")

    def test_calcular_ratio_contraste(self):
        negro = (0, 0, 0, 255)
        blanco = (255, 255, 255, 255)
        transparente = (0, 0, 0, 0)
        self.assertAlmostEqual(calcular_ratio_contraste(negro, blanco), 21.0, places=1)
        self.assertAlmostEqual(calcular_ratio_contraste(blanco, blanco), 1.0, places=2)
        self.assertAlmostEqual(calcular_ratio_contraste(negro, transparente), 21.0, places=1)

    def test_validacion_entradas_y_capacidad_qr(self):
        with self.assertRaises(ValueError):
            generar_imagen_qr("")
        with self.assertRaises(ValueError):
            generar_imagen_qr("   \n\t  ")
        with self.assertRaises(ValueError):
            generar_imagen_qr("https://example.com", box_size=0)
        with self.assertRaises(ValueError):
            generar_imagen_qr("https://example.com", border=-1)
        with self.assertRaises(ValueError):
            generar_imagen_qr("https://example.com", nivel_correccion="Z")

        # Desbordamiento de capacidad máxima en nivel H (>1273 bytes) y límite absoluto (>7089)
        with self.assertRaises(ValueError) as ctx_h:
            generar_imagen_qr("A" * 2000, nivel_correccion="H")
        self.assertIn("capacidad máxima", str(ctx_h.exception))

        with self.assertRaises(ValueError) as ctx_max:
            generar_imagen_qr("1" * 8000, nivel_correccion="L")
        self.assertIn("capacidad máxima", str(ctx_max.exception))

    def test_composicion_alfa_logo_sin_sangrado_y_fondo_transparente(self):
        ruta_logo = os.path.join(self.base_dir, "logo_semi.png")
        # Crear logo semitransparente negro (alpha=128)
        Image.new("RGBA", (60, 60), (0, 0, 0, 128)).save(ruta_logo)

        # 1. Sobre fondo blanco opaco con módulos rojos: el centro debe ser 100% opaco (alpha=255)
        # y gris puro (sin sangrado rojo de los módulos del QR)
        img_opaca = generar_imagen_qr(
            "https://example.com/test-alpha",
            ruta_logo=ruta_logo,
            color_qr="#ff0000",
            color_fondo="#ffffff",
        )
        cx, cy = img_opaca.width // 2, img_opaca.height // 2
        r, g, b, a = img_opaca.getpixel((cx, cy))
        self.assertEqual(a, 255)
        self.assertEqual(r, g)
        self.assertEqual(g, b)

        # 2. Sobre fondo 'transparent' con logo opaco azul: el padding alrededor del logo
        # debe quedar completamente transparente (0, 0, 0, 0) borrando los módulos debajo
        ruta_logo_azul = os.path.join(self.base_dir, "logo_azul.png")
        Image.new("RGBA", (40, 40), (0, 0, 255, 255)).save(ruta_logo_azul)
        img_trans = generar_imagen_qr(
            "https://example.com/test-transparent",
            ruta_logo=ruta_logo_azul,
            color_qr="#1a1a1a",
            color_fondo="transparent",
        )
        cx_t, cy_t = img_trans.width // 2, img_trans.height // 2
        self.assertEqual(img_trans.getpixel((cx_t, cy_t)), (0, 0, 255, 255))
        # Esquina del borde (Quiet Zone) debe ser transparente
        self.assertEqual(img_trans.getpixel((0, 0))[3], 0)

    def test_tamano_logo_independiente_del_quiet_zone(self):
        ruta_logo = os.path.join(self.base_dir, "logo.png")
        Image.new("RGBA", (100, 100), (255, 0, 0, 255)).save(ruta_logo)

        img_b1 = generar_imagen_qr("https://example.com", ruta_logo=ruta_logo, border=1)
        img_b10 = generar_imagen_qr("https://example.com", ruta_logo=ruta_logo, border=10)

        # Contar píxeles rojos del logo en ambas imágenes: debe ser idéntico sin importar el border
        rojos_b1 = img_b1.tobytes().count(b"\xff\x00\x00\xff")
        rojos_b10 = img_b10.tobytes().count(b"\xff\x00\x00\xff")
        self.assertGreater(rojos_b1, 0)
        self.assertEqual(rojos_b1, rojos_b10)

    def test_soporte_svg_exif_y_proteccion_oom(self):
        # 1. SVG vectorial
        ruta_svg = os.path.join(self.base_dir, "logo.svg")
        with open(ruta_svg, "w", encoding="utf-8") as f:
            f.write(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                '<rect width="100" height="100" fill="#00ff00"/></svg>'
            )
        img_svg = generar_imagen_qr(
            "https://example.com",
            ruta_logo=ruta_svg,
            estricto_logo=True,
        )
        cx, cy = img_svg.width // 2, img_svg.height // 2
        self.assertEqual(img_svg.getpixel((cx, cy)), (0, 255, 0, 255))

        # 2. Orientación EXIF (rotación 90° CW -> tag 6: una imagen 40x20 pasa a 20x40)
        ruta_jpg = os.path.join(self.base_dir, "exif.jpg")
        img_exif = Image.new("RGB", (40, 20), (10, 20, 30))
        exif = img_exif.getexif()
        exif[0x0112] = 6  # Orientation: Rotate 90 CW
        img_exif.save(ruta_jpg, exif=exif)
        logo_cargado = cargar_imagen_logo(ruta_jpg, 40)
        self.assertLess(logo_cargado.width, logo_cargado.height)

        # 3. Directorio pasado como logo falla limpiamente en modo estricto
        with self.assertRaises(ValueError):
            generar_imagen_qr("https://example.com", ruta_logo=self.base_dir, estricto_logo=True)

    def test_exportacion_formatos_y_jpeg_transparente(self):
        img_trans = generar_imagen_qr(
            "https://example.com",
            color_qr="#1a1a1a",
            color_fondo="transparent",
        )
        ruta_jpg = os.path.join(self.base_dir, "salida.jpg")
        guardar_imagen_qr(img_trans, ruta_jpg)

        with Image.open(ruta_jpg) as jpg_cargado:
            self.assertEqual(jpg_cargado.mode, "RGB")
            # El fondo transparente debe haberse aplanado a blanco (~255,255,255), no negro
            r, g, b = jpg_cargado.getpixel((0, 0))
            self.assertGreater(r, 250)
            self.assertGreater(g, 250)
            self.assertGreater(b, 250)

        for ext, fmt in [(".png", "PNG"), (".webp", "WEBP"), (".bmp", "BMP")]:
            ruta = os.path.join(self.base_dir, f"salida{ext}")
            guardar_qr("https://example.com", archivo_salida=ruta)
            with Image.open(ruta) as im:
                self.assertEqual(im.format, fmt)

    def test_run_sh_respeta_directorio_relativo_del_usuario(self):
        script_run = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "run.sh")
        )
        logo_rel = "mi_logo_local.png"
        salida_rel = "mi_qr_local.png"
        Image.new("RGBA", (32, 32), (0, 128, 255, 255)).save(
            os.path.join(self.base_dir, logo_rel)
        )

        res = subprocess.run(
            [
                script_run,
                "-u",
                "https://example.com",
                "-l",
                logo_rel,
                "-o",
                salida_rel,
                "-e",
                "q",
                "-s",
                "0.20",
                "--box-size",
                "10",
                "--border",
                "2",
            ],
            cwd=self.base_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.base_dir, salida_rel)))

    def test_gui_interaccion_y_redimensionado(self):
        ventana = VentanaPrincipal()
        ventana.show()

        # Estado inicial vacío
        self.assertFalse(ventana.btn_guardar.isEnabled())
        self.assertEqual(ventana.lbl_canvas_qr.minimumSize().width(), 1)

        # Ingresar texto y generar vista previa
        ventana.txt_contenido.setPlainText("  https://example.com\n")
        ventana._generar_preview_en_vivo()
        self.assertTrue(ventana.btn_guardar.isEnabled())
        self.assertIsNotNone(ventana._imagen_pil_actual)

        # Cambiar nivel de corrección a 'L' ajusta el máximo del slider de logo a 15%
        idx_l = ventana.combo_correccion.findData("L")
        ventana.combo_correccion.setCurrentIndex(idx_l)
        self.assertEqual(ventana.slider_logo.maximum(), int(LIMITE_LOGO_POR_NIVEL["L"] * 100))
        self.assertLessEqual(ventana.slider_logo.value(), 15)

        # Redimensionar ventana grande y pequeña no bloquea minimumSize del QLabel
        ventana.resize(1600, 1100)
        ventana._redimensionar_preview()
        self.assertEqual(ventana.lbl_canvas_qr.minimumSize().width(), 1)

        # Restablecer valores vuelve al estado inicial
        ventana._restablecer_valores()
        ventana._generar_preview_en_vivo()
        self.assertFalse(ventana.btn_guardar.isEnabled())
        self.assertEqual(ventana.slider_logo.value(), 22)
        self.assertEqual(ventana.objectName(), APP_ID)
        self.assertFalse(ventana.windowIcon().isNull())
        self.assertGreater(len(BYTES_LOGO_APP), 0)
        self.assertFalse(cargar_icono_aplicacion().isNull())
        ventana.close()


if __name__ == "__main__":
    unittest.main()
