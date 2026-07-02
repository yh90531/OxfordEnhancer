from pathlib import Path

import fitz

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QImage, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSlider,
    QSpinBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)


class PdfGraphicsView(QGraphicsView):
    def __init__(self):
        super().__init__()

        self.setScene(QGraphicsScene(self))
        self.pixmap_item: QGraphicsPixmapItem | None = None
        self.zoom_factor = 1.0

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setStyleSheet("background-color: #888888;")

        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

    def set_pixmap(self, pixmap: QPixmap):
        self.scene().clear()
        self.pixmap_item = self.scene().addPixmap(pixmap)
        self.scene().setSceneRect(self.pixmap_item.boundingRect())

        self.zoom_factor = 1.0
        self.resetTransform()
        self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def wheelEvent(self, event):
        if self.pixmap_item is None:
            return

        if event.angleDelta().y() > 0:
            factor = 1.25
        else:
            factor = 0.8

        new_zoom = self.zoom_factor * factor

        if new_zoom < 0.2 or new_zoom > 8.0:
            return

        self.zoom_factor = new_zoom
        self.scale(factor, factor)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Oxford Enhancer")
        self.resize(1400, 900)

        self.pdf_path: Path | None = None
        self.pdf_doc: fitz.Document | None = None
        self.current_page_index = 0
        self.page_count = 0

        self._build_menu()
        self._build_ui()

        status = QStatusBar()
        status.showMessage("Ready")
        self.setStatusBar(status)

    def _build_menu(self):
        file_menu = self.menuBar().addMenu("文件(File)")

        open_action = QAction("打开 PDF", self)
        open_action.triggered.connect(self.open_pdf)
        file_menu.addAction(open_action)

        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        self.menuBar().addMenu("编辑(Edit)")
        self.menuBar().addMenu("工具(Tools)")
        self.menuBar().addMenu("帮助(Help)")

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)

        top_layout = QHBoxLayout()

        self.pdf_name_edit = QLineEdit()
        self.pdf_name_edit.setPlaceholderText("请选择 PDF 文件")
        self.pdf_name_edit.setReadOnly(True)

        open_button = QPushButton("打开 PDF")
        open_button.clicked.connect(self.open_pdf)

        top_layout.addWidget(QLabel("PDF："))
        top_layout.addWidget(self.pdf_name_edit, stretch=1)
        top_layout.addWidget(open_button)

        main_layout.addLayout(top_layout)

        page_layout = QHBoxLayout()

        self.prev_button = QPushButton("◀ 上一页")
        self.prev_button.clicked.connect(self.prev_page)
        self.prev_button.setEnabled(False)

        self.next_button = QPushButton("下一页 ▶")
        self.next_button.clicked.connect(self.next_page)
        self.next_button.setEnabled(False)

        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.setMaximum(1)
        self.page_spin.setEnabled(False)
        self.page_spin.valueChanged.connect(self.jump_to_page)

        self.page_total_label = QLabel("第 0 页 / 共 0 页")

        page_layout.addWidget(self.prev_button)
        page_layout.addWidget(self.next_button)
        page_layout.addStretch()
        page_layout.addWidget(QLabel("跳转到："))
        page_layout.addWidget(self.page_spin)
        page_layout.addWidget(self.page_total_label)

        main_layout.addLayout(page_layout)

        # 新增：快速跳页滑动条
        slider_layout = QHBoxLayout()

        self.page_slider = QSlider(Qt.Orientation.Horizontal)
        self.page_slider.setMinimum(1)
        self.page_slider.setMaximum(1)
        self.page_slider.setEnabled(False)
        self.page_slider.valueChanged.connect(self.jump_to_page)

        slider_layout.addWidget(QLabel("快速定位："))
        slider_layout.addWidget(self.page_slider, stretch=1)

        main_layout.addLayout(slider_layout)

        self.pdf_view = PdfGraphicsView()
        main_layout.addWidget(self.pdf_view, stretch=1)

    def open_pdf(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 PDF 文件",
            "",
            "PDF Files (*.pdf)",
        )

        if not file_path:
            return

        try:
            self.pdf_path = Path(file_path)
            self.pdf_doc = fitz.open(str(self.pdf_path))
            self.page_count = len(self.pdf_doc)
            self.current_page_index = 0

            self.pdf_name_edit.setText(self.pdf_path.name)

            self.page_spin.setEnabled(True)
            self.page_spin.setMaximum(self.page_count)

            self.page_slider.setEnabled(True)
            self.page_slider.setMaximum(self.page_count)

            self.prev_button.setEnabled(True)
            self.next_button.setEnabled(True)

            self._sync_page_controls()
            self.render_current_page()

            self.statusBar().showMessage(f"已打开：{self.pdf_path}")

        except Exception as e:
            self.statusBar().showMessage(f"打开 PDF 失败：{e}")

    def render_current_page(self):
        if self.pdf_doc is None:
            return

        page = self.pdf_doc[self.current_page_index]

        zoom = 2.0
        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)

        image = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        )

        pixmap = QPixmap.fromImage(image)
        self.pdf_view.set_pixmap(pixmap)

        self.page_total_label.setText(
            f"第 {self.current_page_index + 1} 页 / 共 {self.page_count} 页"
        )

        self.statusBar().showMessage(
            f"{self.pdf_path} | 第 {self.current_page_index + 1} 页 / 共 {self.page_count} 页"
        )

    def prev_page(self):
        if self.pdf_doc is None:
            return

        if self.current_page_index > 0:
            self.current_page_index -= 1
            self._sync_page_controls()
            self.render_current_page()

    def next_page(self):
        if self.pdf_doc is None:
            return

        if self.current_page_index < self.page_count - 1:
            self.current_page_index += 1
            self._sync_page_controls()
            self.render_current_page()

    def jump_to_page(self, page_number: int):
        if self.pdf_doc is None:
            return

        page_number = max(1, min(page_number, self.page_count))
        self.current_page_index = page_number - 1

        self._sync_page_controls()
        self.render_current_page()

    def _sync_page_controls(self):
        page_number = self.current_page_index + 1

        self.page_spin.blockSignals(True)
        self.page_spin.setValue(page_number)
        self.page_spin.blockSignals(False)

        self.page_slider.blockSignals(True)
        self.page_slider.setValue(page_number)
        self.page_slider.blockSignals(False)