"""Interfaz gráfica (GUI) en PySide6 para el Generador Universal de Códigos QR."""

import os
import sys
from typing import Optional
from PIL import Image

from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QImage,
    QPixmap,
    QPainter,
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

from generar_qr import generar_imagen_qr, guardar_qr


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
        self._solicitar_actualizacion()

    def _construir_ui(self):
        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        layout_principal = QHBoxLayout(widget_central)
        layout_principal.setContentsMargins(14, 14, 14, 14)
        layout_principal.setSpacing(14)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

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
        self.txt_contenido.setPlaceholderText("Escribe aquí la URL, texto, credenciales Wi-Fi, vCard o cualquier dato...")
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
        self.slider_logo.setRange(10, 35)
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
        self.input_hex_qr.setFixedWidth(85)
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
        self.input_hex_fondo.setFixedWidth(85)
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
        self.combo_correccion.currentIndexChanged.connect(self._solicitar_actualizacion)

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
        splitter.addWidget(scroll_area)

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
        self.lbl_canvas_qr.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_marco.addWidget(self.lbl_canvas_qr)

        layout_visor.addWidget(self.marco_preview, 1)

        splitter.addWidget(panel_visor)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 5)

        layout_principal.addWidget(splitter)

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

    def _actualizar_botones_color(self):
        self.btn_color_qr.setStyleSheet(
            f"background-color: {self._color_qr}; border: 1px solid #777; border-radius: 4px;"
        )
        self.btn_color_fondo.setStyleSheet(
            f"background-color: {self._color_fondo}; border: 1px solid #777; border-radius: 4px;"
        )

    def _elegir_color_qr(self):
        color = QColorDialog.getColor(QColor(self._color_qr), self, "Seleccionar color del QR")
        if color.isValid():
            self._color_qr = color.name()
            self.input_hex_qr.setText(self._color_qr)
            self._actualizar_botones_color()
            self._solicitar_actualizacion()

    def _elegir_color_fondo(self):
        color = QColorDialog.getColor(QColor(self._color_fondo), self, "Seleccionar color de fondo")
        if color.isValid():
            self._color_fondo = color.name()
            self.input_hex_fondo.setText(self._color_fondo)
            self._actualizar_botones_color()
            self._solicitar_actualizacion()

    def _on_hex_qr_cambio(self, texto: str):
        if QColor.isValidColorName(texto):
            self._color_qr = texto
            self._actualizar_botones_color()
            self._solicitar_actualizacion()

    def _on_hex_fondo_cambio(self, texto: str):
        if QColor.isValidColorName(texto):
            self._color_fondo = texto
            self._actualizar_botones_color()
            self._solicitar_actualizacion()

    def _seleccionar_logo(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de logotipo",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.webp *.bmp *.svg);;Todos los archivos (*.*)",
        )
        if ruta:
            self.input_ruta_logo.setText(ruta)
            self._solicitar_actualizacion()

    def _limpiar_logo(self):
        self.input_ruta_logo.clear()
        self._solicitar_actualizacion()

    def _restablecer_valores(self):
        self.txt_contenido.clear()
        self.input_ruta_logo.clear()
        self.slider_logo.setValue(22)
        self._color_qr = "#1a1a1a"
        self._color_fondo = "#ffffff"
        self.input_hex_qr.setText(self._color_qr)
        self.input_hex_fondo.setText(self._color_fondo)
        self._actualizar_botones_color()
        self.combo_correccion.setCurrentIndex(0)
        self.spin_quiet_zone.setValue(4)
        self.spin_resolucion.setValue(16)
        self._solicitar_actualizacion()
        self.status_bar.showMessage("Valores restablecidos por defecto", 3000)

    def _generar_preview_en_vivo(self):
        """Genera el QR en memoria y actualiza el visor en tiempo real."""
        contenido = self.txt_contenido.toPlainText().strip()

        if not contenido:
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
            )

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
            self.status_bar.showMessage("QR actualizado en tiempo real", 2000)

        except Exception as error:
            self._imagen_pil_actual = None
            self._pixmap_actual = None
            self.btn_guardar.setEnabled(False)
            self.btn_copiar.setEnabled(False)
            self.lbl_canvas_qr.setText(f"⚠️ Error al generar: {error}")
            self.lbl_canvas_qr.setStyleSheet("color: #ff6666; font-size: 13px;")
            self.status_bar.showMessage(f"Error: {error}", 5000)

    def _redimensionar_preview(self):
        """Ajusta la imagen mostrada al tamaño disponible en el visor manteniendo proporción."""
        if not self._pixmap_actual:
            return

        tamano_disponible = self.marco_preview.size() - QSize(36, 36)
        limite = max(120, min(tamano_disponible.width(), tamano_disponible.height()))

        pixmap_escalado = self._pixmap_actual.scaled(
            limite,
            limite,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.lbl_canvas_qr.setPixmap(pixmap_escalado)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._redimensionar_preview()

    def _guardar_archivo_qr(self):
        """Muestra el diálogo para guardar el archivo del QR generado."""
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
            "Imagen PNG (*.png);;Imagen JPEG (*.jpg *.jpeg);;Todos los archivos (*.*)",
        )

        if not ruta_archivo:
            return

        contenido = self.txt_contenido.toPlainText().strip()
        ruta_logo = self.input_ruta_logo.text().strip() or None
        proporcion_logo = self.slider_logo.value() / 100.0
        nivel_correccion = self.combo_correccion.currentData() or "H"
        border = self.spin_quiet_zone.value()
        box_size = self.spin_resolucion.value()

        try:
            ruta_final = guardar_qr(
                contenido=contenido,
                archivo_salida=ruta_archivo,
                ruta_logo=ruta_logo,
                color_qr=self._color_qr,
                color_fondo=self._color_fondo,
                proporcion_logo=proporcion_logo,
                nivel_correccion=nivel_correccion,
                box_size=box_size,
                border=border,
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
        if not self._pixmap_actual:
            return

        portapapeles = QGuiApplication.clipboard()
        portapapeles.setPixmap(self._pixmap_actual)
        self.status_bar.showMessage("¡Código QR copiado al portapapeles!", 4000)


def iniciar_gui() -> int:
    """Punto de entrada para ejecutar la interfaz gráfica PySide6."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    app.setStyleSheet(ESTILO_APP)
    ventana = VentanaPrincipal()
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(iniciar_gui())
