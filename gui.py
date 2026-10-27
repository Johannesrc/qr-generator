"""Interfaz gráfica (GUI) en PySide6 para el Generador Universal de Códigos QR."""

import os
import sys
from typing import Optional
from PIL import Image

from PySide6.QtCore import Qt, QTimer, QSize, QSignalBlocker
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QIcon,
    QImage,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from generar_qr import (
    LIMITE_LOGO_POR_NIVEL,
    calcular_ratio_contraste,
    generar_imagen_qr,
    guardar_imagen_qr,
    normalizar_color_rgba,
)

APP_ID = "com.johannes.generadorqr"
APP_NOMBRE = "Generador de Códigos QR"


def _leer_bytes_logo_incrustado() -> bytes:
    """Lee en memoria los bytes del icono oficial desde assets/ (equivalente a include_bytes!)."""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    rutas_candidatas = [
        os.path.join(base_dir, "assets", "logo.webp"),
        os.path.join(base_dir, "assets", "icon.png"),
        os.path.expanduser(f"~/.local/share/icons/hicolor/512x512/apps/{APP_ID}.png"),
    ]
    for ruta in rutas_candidatas:
        if os.path.isfile(ruta):
            try:
                with open(ruta, "rb") as f:
                    return f.read()
            except OSError:
                continue
    return b""


BYTES_LOGO_APP: bytes = _leer_bytes_logo_incrustado()


def cargar_icono_aplicacion() -> QIcon:
    """Construye el QIcon de la aplicación a partir de los bytes incrustados y del tema del sistema."""
    icono = QIcon.fromTheme(APP_ID)
    if BYTES_LOGO_APP:
        pixmap_base = QPixmap()
        if pixmap_base.loadFromData(BYTES_LOGO_APP):
            icono = QIcon()
            for tam in (512, 256, 128, 64, 48, 32, 16):
                icono.addPixmap(
                    pixmap_base.scaled(
                        tam,
                        tam,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
    return icono


ESTILO_APP = """
QMainWindow {
    background-color: #1e1e24;
}

QWidget {
    color: #e0e0e6;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 13px;
}

QGroupBox {
    font-weight: 600;
    font-size: 13px;
    border: 1px solid #32323e;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 14px;
    padding-bottom: 8px;
    padding-left: 8px;
    padding-right: 8px;
    background-color: #262630;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 4px;
    color: #4da6ff;
}

QLineEdit, QPlainTextEdit, QSpinBox, QComboBox {
    background-color: #1a1a20;
    border: 1px solid #3d3d4c;
    border-radius: 6px;
    padding: 6px 10px;
    color: #ffffff;
    selection-background-color: #0066cc;
}

QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1px solid #4da6ff;
    background-color: #16161b;
}

QPushButton {
    background-color: #2d2d3a;
    border: 1px solid #444455;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 500;
    color: #ffffff;
}

QPushButton:hover {
    background-color: #3b3b4d;
    border-color: #55556d;
}

QPushButton:pressed {
    background-color: #242430;
}

QPushButton#btnGuardar {
    background-color: #0066cc;
    border: 1px solid #1a75ff;
    font-weight: 600;
    font-size: 14px;
    padding: 10px 18px;
}

QPushButton#btnGuardar:hover {
    background-color: #0073e6;
}

QPushButton#btnGuardar:pressed {
    background-color: #0052a3;
}

QPushButton#btnGuardar:disabled {
    background-color: #334455;
    border-color: #445566;
    color: #8899aa;
}

QPushButton#btnCopiar {
    background-color: #285536;
    border: 1px solid #336d45;
    font-weight: 600;
    padding: 9px 16px;
}

QPushButton#btnCopiar:hover {
    background-color: #2e633e;
}

QPushButton#btnCopiar:disabled {
    background-color: #2a382e;
    border-color: #35463a;
    color: #708575;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #3d3d4c;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #0066cc;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #ffffff;
    border: 1px solid #0066cc;
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: #e6f0ff;
}

QStatusBar {
    background-color: #17171c;
    color: #a0a0b0;
    border-top: 1px solid #282832;
}

QScrollArea {
    border: none;
    background-color: transparent;
}
"""


class VentanaPrincipal(QMainWindow):
    """Ventana principal del Generador de Códigos QR."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Generador Universal de Códigos QR")
        self.setObjectName(APP_ID)
        icono_ventana = cargar_icono_aplicacion()
        if not icono_ventana.isNull():
            self.setWindowIcon(icono_ventana)
        self.resize(1020, 720)
        self.setMinimumSize(850, 580)

        # Estado interno
        self._color_qr = "#1a1a1a"
        self._color_fondo = "#ffffff"
        self._imagen_pil_actual: Optional[Image.Image] = None
        self._pixmap_actual: Optional[QPixmap] = None

        # Temporizador para actualización en tiempo real con debounce
        self._timer_debounce = QTimer(self)
        self._timer_debounce.setInterval(120)
        self._timer_debounce.setSingleShot(True)
        self._timer_debounce.timeout.connect(self._generar_preview_en_vivo)

        self._construir_ui()
        self._generar_preview_en_vivo()

    def _construir_ui(self):
        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        layout_principal = QHBoxLayout(widget_central)
        layout_principal.setContentsMargins(14, 14, 14, 14)
        layout_principal.setSpacing(14)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.splitterMoved.connect(lambda *_: self._redimensionar_preview())

        # ---------------- Panel Izquierdo: Formulario de Controles ----------------
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        panel_formulario = QWidget()
        layout_formulario = QVBoxLayout(panel_formulario)
        layout_formulario.setContentsMargins(4, 4, 10, 4)
        layout_formulario.setSpacing(12)

        # 1. Grupo: Contenido
        grupo_contenido = QGroupBox("1. Contenido a codificar")
        layout_contenido = QVBoxLayout(grupo_contenido)

        self.txt_contenido = QPlainTextEdit()
        self.txt_contenido.setPlaceholderText(
            "Escribe aquí la URL, texto, credenciales Wi-Fi, vCard o cualquier dato..."
        )
        self.txt_contenido.setMinimumHeight(80)
        self.txt_contenido.setMaximumHeight(120)
        self.txt_contenido.textChanged.connect(self._solicitar_actualizacion)
        layout_contenido.addWidget(self.txt_contenido)

        layout_formulario.addWidget(grupo_contenido)

        # 2. Grupo: Logotipo central
        grupo_logo = QGroupBox("2. Logotipo central (opcional)")
        layout_logo = QVBoxLayout(grupo_logo)

        layout_archivo_logo = QHBoxLayout()
        self.input_ruta_logo = QLineEdit()
        self.input_ruta_logo.setPlaceholderText("Seleccionar imagen de logotipo...")
        self.input_ruta_logo.textChanged.connect(self._solicitar_actualizacion)

        btn_examinar_logo = QPushButton("Examinar...")
        btn_examinar_logo.clicked.connect(self._seleccionar_logo)

        btn_limpiar_logo = QPushButton("✕")
        btn_limpiar_logo.setToolTip("Quitar logotipo")
        btn_limpiar_logo.setFixedWidth(32)
        btn_limpiar_logo.clicked.connect(self._limpiar_logo)

        layout_archivo_logo.addWidget(self.input_ruta_logo)
        layout_archivo_logo.addWidget(btn_examinar_logo)
        layout_archivo_logo.addWidget(btn_limpiar_logo)
        layout_logo.addLayout(layout_archivo_logo)

        layout_slider_logo = QHBoxLayout()
        lbl_tam_logo = QLabel("Tamaño:")
        self.slider_logo = QSlider(Qt.Orientation.Horizontal)
        self.slider_logo.setRange(10, int(LIMITE_LOGO_POR_NIVEL["H"] * 100))
        self.slider_logo.setValue(22)
        self.slider_logo.valueChanged.connect(self._on_slider_logo_cambio)

        self.lbl_valor_slider = QLabel("22%")
        self.lbl_valor_slider.setFixedWidth(40)

        layout_slider_logo.addWidget(lbl_tam_logo)
        layout_slider_logo.addWidget(self.slider_logo)
        layout_slider_logo.addWidget(self.lbl_valor_slider)
        layout_logo.addLayout(layout_slider_logo)

        layout_formulario.addWidget(grupo_logo)

        # 3. Grupo: Colores
        grupo_colores = QGroupBox("3. Colores del QR")
        layout_colores = QGridLayout(grupo_colores)
        layout_colores.setHorizontalSpacing(10)
        layout_colores.setVerticalSpacing(8)

        # Color QR
        lbl_color_qr = QLabel("Color del QR:")
        self.btn_color_qr = QPushButton()
        self.btn_color_qr.setFixedSize(36, 26)
        self.btn_color_qr.clicked.connect(self._elegir_color_qr)

        self.input_hex_qr = QLineEdit(self._color_qr)
        self.input_hex_qr.setFixedWidth(95)
        self.input_hex_qr.textChanged.connect(self._on_hex_qr_cambio)

        layout_colores.addWidget(lbl_color_qr, 0, 0)
        layout_colores.addWidget(self.btn_color_qr, 0, 1)
        layout_colores.addWidget(self.input_hex_qr, 0, 2)

        # Color Fondo
        lbl_color_fondo = QLabel("Color de fondo:")
        self.btn_color_fondo = QPushButton()
        self.btn_color_fondo.setFixedSize(36, 26)
        self.btn_color_fondo.clicked.connect(self._elegir_color_fondo)

        self.input_hex_fondo = QLineEdit(self._color_fondo)
        self.input_hex_fondo.setFixedWidth(95)
        self.input_hex_fondo.textChanged.connect(self._on_hex_fondo_cambio)

        layout_colores.addWidget(lbl_color_fondo, 1, 0)
        layout_colores.addWidget(self.btn_color_fondo, 1, 1)
        layout_colores.addWidget(self.input_hex_fondo, 1, 2)

        self._actualizar_botones_color()
        layout_formulario.addWidget(grupo_colores)

        # 4. Grupo: Parámetros técnicos avanzados
        grupo_tecnico = QGroupBox("4. Parámetros de generación")
        layout_tecnico = QGridLayout(grupo_tecnico)
        layout_tecnico.setHorizontalSpacing(10)
        layout_tecnico.setVerticalSpacing(8)

        lbl_correccion = QLabel("Corrección de error:")
        self.combo_correccion = QComboBox()
        self.combo_correccion.addItem("H - Alta (~30%, óptima para logos)", "H")
        self.combo_correccion.addItem("Q - Media-Alta (~25%)", "Q")
        self.combo_correccion.addItem("M - Media (~15%)", "M")
        self.combo_correccion.addItem("L - Baja (~7%)", "L")
        self.combo_correccion.currentIndexChanged.connect(self._on_correccion_cambio)

        lbl_quiet_zone = QLabel("Margen (Quiet Zone):")
        self.spin_quiet_zone = QSpinBox()
        self.spin_quiet_zone.setRange(1, 10)
        self.spin_quiet_zone.setValue(4)
        self.spin_quiet_zone.valueChanged.connect(self._solicitar_actualizacion)

        lbl_resolucion = QLabel("Resolución por módulo:")
        self.spin_resolucion = QSpinBox()
        self.spin_resolucion.setRange(4, 32)
        self.spin_resolucion.setValue(16)
        self.spin_resolucion.setSuffix(" px")
        self.spin_resolucion.valueChanged.connect(self._solicitar_actualizacion)

        layout_tecnico.addWidget(lbl_correccion, 0, 0)
        layout_tecnico.addWidget(self.combo_correccion, 0, 1)
        layout_tecnico.addWidget(lbl_quiet_zone, 1, 0)
        layout_tecnico.addWidget(self.spin_quiet_zone, 1, 1)
        layout_tecnico.addWidget(lbl_resolucion, 2, 0)
        layout_tecnico.addWidget(self.spin_resolucion, 2, 1)

        layout_formulario.addWidget(grupo_tecnico)

        # Botones de Acción
        self.btn_guardar = QPushButton("💾 Generar y Guardar QR...")
        self.btn_guardar.setObjectName("btnGuardar")
        self.btn_guardar.clicked.connect(self._guardar_archivo_qr)

        self.btn_copiar = QPushButton("📋 Copiar al Portapapeles")
        self.btn_copiar.setObjectName("btnCopiar")
        self.btn_copiar.clicked.connect(self._copiar_al_portapapeles)

        self.btn_restablecer = QPushButton("🔄 Restablecer valores por defecto")
        self.btn_restablecer.clicked.connect(self._restablecer_valores)

        layout_formulario.addWidget(self.btn_guardar)
        layout_formulario.addWidget(self.btn_copiar)
        layout_formulario.addWidget(self.btn_restablecer)
        layout_formulario.addStretch()

        scroll_area.setWidget(panel_formulario)
        self.splitter.addWidget(scroll_area)

        # ---------------- Panel Derecho: Visor en Tiempo Real ----------------
        panel_visor = QWidget()
        layout_visor = QVBoxLayout(panel_visor)
        layout_visor.setContentsMargins(10, 8, 10, 8)
        layout_visor.setSpacing(10)

        # Encabezado del visor
        layout_cabecera_visor = QHBoxLayout()
        lbl_titulo_visor = QLabel("Vista previa en tiempo real")
        font_titulo = QFont()
        font_titulo.setBold(True)
        font_titulo.setPointSize(13)
        lbl_titulo_visor.setFont(font_titulo)
        lbl_titulo_visor.setStyleSheet("color: #4da6ff;")

        self.lbl_info_tamano = QLabel("0 x 0 px")
        self.lbl_info_tamano.setStyleSheet("color: #8c8c9e; font-size: 11px;")

        layout_cabecera_visor.addWidget(lbl_titulo_visor)
        layout_cabecera_visor.addStretch()
        layout_cabecera_visor.addWidget(self.lbl_info_tamano)
        layout_visor.addLayout(layout_cabecera_visor)

        # Marco del visor
        self.marco_preview = QFrame()
        self.marco_preview.setStyleSheet(
            "background-color: #16161b; border: 2px dashed #2f2f3d; border-radius: 12px;"
        )
        layout_marco = QVBoxLayout(self.marco_preview)
        layout_marco.setContentsMargins(16, 16, 16, 16)

        self.lbl_canvas_qr = QLabel()
        self.lbl_canvas_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_canvas_qr.setMinimumSize(1, 1)
        self.lbl_canvas_qr.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        layout_marco.addWidget(self.lbl_canvas_qr)

        layout_visor.addWidget(self.marco_preview, 1)

        self.splitter.addWidget(panel_visor)
        self.splitter.setStretchFactor(0, 4)
        self.splitter.setStretchFactor(1, 5)

        layout_principal.addWidget(self.splitter)

        # Barra de estado
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Listo para crear tu código QR")

    # ---------------- Métodos de interacción y slots ----------------

    def _solicitar_actualizacion(self):
        """Inicia el debounce para recalcular el QR."""
        self._timer_debounce.start()

    def _on_slider_logo_cambio(self, valor: int):
        self.lbl_valor_slider.setText(f"{valor}%")
        self._solicitar_actualizacion()

    def _on_correccion_cambio(self):
        nivel = self.combo_correccion.currentData() or "H"
        max_porcentaje = int(LIMITE_LOGO_POR_NIVEL.get(nivel, 0.30) * 100)
        with QSignalBlocker(self.slider_logo):
            if self.slider_logo.value() > max_porcentaje:
                self.slider_logo.setValue(max_porcentaje)
                self.lbl_valor_slider.setText(f"{max_porcentaje}%")
            self.slider_logo.setMaximum(max_porcentaje)
        self._solicitar_actualizacion()

    def _actualizar_botones_color(self):
        r1, g1, b1, a1 = normalizar_color_rgba(self._color_qr)
        r2, g2, b2, a2 = normalizar_color_rgba(self._color_fondo)
        self.btn_color_qr.setStyleSheet(
            f"background-color: rgba({r1}, {g1}, {b1}, {a1}); border: 1px solid #777; border-radius: 4px;"
        )
        self.btn_color_fondo.setStyleSheet(
            f"background-color: rgba({r2}, {g2}, {b2}, {a2}); border: 1px solid #777; border-radius: 4px;"
        )

    def _elegir_color_qr(self):
        r, g, b, a = normalizar_color_rgba(self._color_qr)
        color = QColorDialog.getColor(QColor(r, g, b, a), self, "Seleccionar color del QR")
        if color.isValid():
            self._color_qr = color.name()
            with QSignalBlocker(self.input_hex_qr):
                self.input_hex_qr.setText(self._color_qr)
            self.input_hex_qr.setStyleSheet("")
            self._actualizar_botones_color()
            self._solicitar_actualizacion()

    def _elegir_color_fondo(self):
        r, g, b, a = normalizar_color_rgba(self._color_fondo)
        color = QColorDialog.getColor(QColor(r, g, b, a), self, "Seleccionar color de fondo")
        if color.isValid():
            self._color_fondo = color.name()
            with QSignalBlocker(self.input_hex_fondo):
                self.input_hex_fondo.setText(self._color_fondo)
            self.input_hex_fondo.setStyleSheet("")
            self._actualizar_botones_color()
            self._solicitar_actualizacion()

    def _on_hex_qr_cambio(self, texto: str):
        try:
            normalizar_color_rgba(texto)
            self._color_qr = texto.strip()
            self.input_hex_qr.setStyleSheet("")
            self._actualizar_botones_color()
            self._solicitar_actualizacion()
        except ValueError:
            self.input_hex_qr.setStyleSheet("border: 1px solid #e05252;")
            self.status_bar.showMessage("Color del QR inválido (usa HEX como #1a1a1a)", 3000)

    def _on_hex_fondo_cambio(self, texto: str):
        try:
            normalizar_color_rgba(texto)
            self._color_fondo = texto.strip()
            self.input_hex_fondo.setStyleSheet("")
            self._actualizar_botones_color()
            self._solicitar_actualizacion()
        except ValueError:
            self.input_hex_fondo.setStyleSheet("border: 1px solid #e05252;")
            self.status_bar.showMessage(
                "Color de fondo inválido (usa HEX como #ffffff o 'transparent')", 3000
            )

    def _seleccionar_logo(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de logotipo",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.webp *.bmp *.svg);;Todos los archivos (*.*)",
        )
        if ruta:
            with QSignalBlocker(self.input_ruta_logo):
                self.input_ruta_logo.setText(ruta)
            self._solicitar_actualizacion()

    def _limpiar_logo(self):
        with QSignalBlocker(self.input_ruta_logo):
            self.input_ruta_logo.clear()
        self.input_ruta_logo.setStyleSheet("")
        self._solicitar_actualizacion()

    def _restablecer_valores(self):
        bloqueadores = [
            QSignalBlocker(self.txt_contenido),
            QSignalBlocker(self.input_ruta_logo),
            QSignalBlocker(self.slider_logo),
            QSignalBlocker(self.input_hex_qr),
            QSignalBlocker(self.input_hex_fondo),
            QSignalBlocker(self.combo_correccion),
            QSignalBlocker(self.spin_quiet_zone),
            QSignalBlocker(self.spin_resolucion),
        ]
        try:
            self.txt_contenido.clear()
            self.input_ruta_logo.clear()
            self.input_ruta_logo.setStyleSheet("")
            self.combo_correccion.setCurrentIndex(0)
            self.slider_logo.setMaximum(int(LIMITE_LOGO_POR_NIVEL["H"] * 100))
            self.slider_logo.setValue(22)
            self.lbl_valor_slider.setText("22%")
            self._color_qr = "#1a1a1a"
            self._color_fondo = "#ffffff"
            self.input_hex_qr.setText(self._color_qr)
            self.input_hex_qr.setStyleSheet("")
            self.input_hex_fondo.setText(self._color_fondo)
            self.input_hex_fondo.setStyleSheet("")
            self.spin_quiet_zone.setValue(4)
            self.spin_resolucion.setValue(16)
        finally:
            del bloqueadores

        self._actualizar_botones_color()
        self._solicitar_actualizacion()
        self.status_bar.showMessage("Valores restablecidos por defecto", 3000)

    def _generar_preview_en_vivo(self):
        """Genera el QR en memoria y actualiza el visor en tiempo real."""
        contenido = self.txt_contenido.toPlainText()

        if not contenido or not contenido.strip():
            self._imagen_pil_actual = None
            self._pixmap_actual = None
            self.btn_guardar.setEnabled(False)
            self.btn_copiar.setEnabled(False)
            self.lbl_info_tamano.setText("0 x 0 px")
            self.lbl_canvas_qr.setPixmap(QPixmap())
            self.lbl_canvas_qr.setText("🔍 Escribe un texto o enlace para visualizar el código QR")
            self.lbl_canvas_qr.setStyleSheet("color: #707085; font-size: 14px; font-weight: 500;")
            return

        ruta_logo = self.input_ruta_logo.text().strip() or None
        proporcion_logo = self.slider_logo.value() / 100.0
        nivel_correccion = self.combo_correccion.currentData() or "H"
        border = self.spin_quiet_zone.value()
        box_size = self.spin_resolucion.value()

        advertencia_logo: Optional[str] = None

        try:
            try:
                pil_img = generar_imagen_qr(
                    contenido=contenido,
                    ruta_logo=ruta_logo,
                    color_qr=self._color_qr,
                    color_fondo=self._color_fondo,
                    proporcion_logo=proporcion_logo,
                    nivel_correccion=nivel_correccion,
                    box_size=box_size,
                    border=border,
                    estricto_logo=True,
                )
                self.input_ruta_logo.setStyleSheet("")
            except Exception as err_logo:
                if ruta_logo:
                    advertencia_logo = str(err_logo)
                    self.input_ruta_logo.setStyleSheet("border: 1px solid #e0a040;")
                    pil_img = generar_imagen_qr(
                        contenido=contenido,
                        ruta_logo=None,
                        color_qr=self._color_qr,
                        color_fondo=self._color_fondo,
                        proporcion_logo=proporcion_logo,
                        nivel_correccion=nivel_correccion,
                        box_size=box_size,
                        border=border,
                    )
                else:
                    raise

            self._imagen_pil_actual = pil_img
            ancho, alto = pil_img.size

            # Convertir PIL.Image RGBA a QPixmap
            raw_bytes = pil_img.tobytes("raw", "RGBA")
            qimage = QImage(
                raw_bytes,
                ancho,
                alto,
                ancho * 4,
                QImage.Format.Format_RGBA8888,
            )
            self._pixmap_actual = QPixmap.fromImage(qimage)

            self._redimensionar_preview()
            self.lbl_info_tamano.setText(f"{ancho} x {alto} px (Alta definición)")
            self.lbl_canvas_qr.setText("")
            self.btn_guardar.setEnabled(True)
            self.btn_copiar.setEnabled(True)

            if advertencia_logo:
                self.status_bar.showMessage(
                    f"⚠️ Logotipo no aplicado: {advertencia_logo}", 5000
                )
            else:
                rgba_qr = normalizar_color_rgba(self._color_qr)
                rgba_fondo = normalizar_color_rgba(self._color_fondo)
                contraste = calcular_ratio_contraste(rgba_qr, rgba_fondo)
                if contraste < 3.0:
                    self.status_bar.showMessage(
                        f"⚠️ Bajo contraste ({contraste:.1f}:1). Algunos lectores podrían no escanear el QR.",
                        5000,
                    )
                else:
                    self.status_bar.showMessage("QR actualizado en tiempo real", 2000)

        except Exception as error:
            self._imagen_pil_actual = None
            self._pixmap_actual = None
            self.btn_guardar.setEnabled(False)
            self.btn_copiar.setEnabled(False)
            self.lbl_canvas_qr.setPixmap(QPixmap())
            self.lbl_canvas_qr.setText(f"⚠️ Error al generar: {error}")
            self.lbl_canvas_qr.setStyleSheet("color: #ff6666; font-size: 13px;")
            self.status_bar.showMessage(f"Error: {error}", 5000)

    def _redimensionar_preview(self):
        """Ajusta la imagen mostrada al tamaño disponible en el visor manteniendo proporción y nitidez."""
        if not self._pixmap_actual:
            return

        tamano_disponible = self.marco_preview.size() - QSize(36, 36)
        limite_logico = max(120, min(tamano_disponible.width(), tamano_disponible.height()))
        dpr = max(1.0, self.devicePixelRatioF())
        limite_fisico = int(round(limite_logico * dpr))

        # Si ampliamos una imagen pequeña, usar vecino más cercano (FastTransformation) para mantener bordes nítidos
        modo_transformacion = (
            Qt.TransformationMode.FastTransformation
            if limite_fisico >= self._pixmap_actual.width()
            else Qt.TransformationMode.SmoothTransformation
        )

        pixmap_escalado = self._pixmap_actual.scaled(
            limite_fisico,
            limite_fisico,
            Qt.AspectRatioMode.KeepAspectRatio,
            modo_transformacion,
        )
        pixmap_escalado.setDevicePixelRatio(dpr)
        self.lbl_canvas_qr.setPixmap(pixmap_escalado)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._redimensionar_preview()

    def _guardar_archivo_qr(self):
        """Muestra el diálogo para guardar el archivo del QR generado."""
        if self._timer_debounce.isActive():
            self._timer_debounce.stop()
            self._generar_preview_en_vivo()

        if not self._imagen_pil_actual:
            QMessageBox.warning(
                self,
                "Aviso",
                "Ingresa primero el contenido para generar el código QR antes de guardar.",
            )
            return

        ruta_archivo, filtro = QFileDialog.getSaveFileName(
            self,
            "Guardar código QR",
            "codigo_qr.png",
            "Imagen PNG (*.png);;Imagen JPEG (*.jpg *.jpeg);;Imagen WebP (*.webp);;Imagen BMP (*.bmp);;Todos los archivos (*.*)",
        )

        if not ruta_archivo:
            return

        # Asegurar extensión acorde al filtro si el usuario no especificó ninguna
        _, ext = os.path.splitext(ruta_archivo)
        if not ext:
            if "JPEG" in filtro:
                ruta_archivo += ".jpg"
            elif "WebP" in filtro:
                ruta_archivo += ".webp"
            elif "BMP" in filtro:
                ruta_archivo += ".bmp"
            else:
                ruta_archivo += ".png"

        try:
            ruta_final = guardar_imagen_qr(
                self._imagen_pil_actual,
                archivo_salida=ruta_archivo,
            )
            self.status_bar.showMessage(f"QR guardado exitosamente en: {ruta_final}", 6000)
            QMessageBox.information(
                self,
                "QR Guardado",
                f"El código QR se generó y guardó correctamente en:\n\n{ruta_final}",
            )
        except Exception as error:
            QMessageBox.critical(self, "Error al guardar", f"No se pudo guardar el archivo:\n{error}")

    def _copiar_al_portapapeles(self):
        """Copia la imagen del QR actual al portapapeles del sistema operativo."""
        if self._timer_debounce.isActive():
            self._timer_debounce.stop()
            self._generar_preview_en_vivo()

        if not self._pixmap_actual:
            return

        portapapeles = QGuiApplication.clipboard()
        portapapeles.setPixmap(self._pixmap_actual)
        self.status_bar.showMessage("¡Código QR copiado al portapapeles!", 4000)


def iniciar_gui() -> int:
    """Punto de entrada para ejecutar la interfaz gráfica PySide6."""
    app = QApplication.instance()
    if app is None:
        # Asegurar que WM_CLASS en X11 y app_id en Wayland coincidan con APP_ID.desktop
        argv = list(sys.argv)
        if argv:
            argv[0] = APP_ID
        else:
            argv = [APP_ID]
        app = QApplication(argv)

    app.setApplicationName(APP_ID)
    app.setApplicationDisplayName(APP_NOMBRE)
    app.setOrganizationDomain("johannes.com")
    QGuiApplication.setDesktopFileName(APP_ID)

    icono_app = cargar_icono_aplicacion()
    if not icono_app.isNull():
        app.setWindowIcon(icono_app)

    app.setStyleSheet(ESTILO_APP)
    ventana = VentanaPrincipal()
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(iniciar_gui())
