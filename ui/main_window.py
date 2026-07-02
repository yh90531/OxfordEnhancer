from pathlib import Path

import fitz

from PySide6.QtCore import QRectF, Qt, QPointF
from PySide6.QtGui import QAction, QImage, QPixmap, QPen, QColor, QBrush
from PySide6.QtWidgets import (
    QFileDialog,
    QButtonGroup,
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QRadioButton,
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

        self.current_selection_type: str | None = None
        self.is_selecting = False
        self.selection_start: QPointF | None = None

        self.rect_items: dict[str, QGraphicsRectItem] = {}
        self.rect_values: dict[str, QRectF] = {}

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #888888;")
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

    def set_pixmap(self, pixmap: QPixmap):
        self.scene().clear()

        self.pixmap_item = self.scene().addPixmap(pixmap)
        self.scene().setSceneRect(self.pixmap_item.boundingRect())

        self.rect_items.clear()
        self.rect_values.clear()

        self.current_selection_type = None
        self.is_selecting = False
        self.selection_start = None

        self.zoom_factor = 1.0
        self.resetTransform()
        self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def wheelEvent(self, event):
        if self.pixmap_item is None:
            return

        factor = 1.25 if event.angleDelta().y() > 0 else 0.8
        new_zoom = self.zoom_factor * factor

        if new_zoom < 0.2 or new_zoom > 8.0:
            return

        self.zoom_factor = new_zoom
        self.scale(factor, factor)

    def start_selection(self, selection_type: str):
        self.current_selection_type = selection_type
        self._show_status(f"开始框选：{self._selection_name(selection_type)}")

    def clear_selection(self, selection_type: str):
        if selection_type in self.rect_items:
            self.scene().removeItem(self.rect_items[selection_type])
            del self.rect_items[selection_type]

        if selection_type in self.rect_values:
            del self.rect_values[selection_type]

        self._show_status(f"已清除：{self._selection_name(selection_type)}")

    def clear_all_selections(self):
        for item in list(self.rect_items.values()):
            self.scene().removeItem(item)

        self.rect_items.clear()
        self.rect_values.clear()
        self._show_status("已清除全部区域")

    def set_full_page_region(self):
        if self.pixmap_item is None:
            return

        self.clear_all_selections()

        rect = self.pixmap_item.boundingRect()
        self._create_or_update_rect("full_page", rect)
        self.rect_values["full_page"] = rect

        self._show_status(
            f"整页模式：x={int(rect.x())}, y={int(rect.y())}, "
            f"w={int(rect.width())}, h={int(rect.height())}"
        )

    def mousePressEvent(self, event):
        if self.pixmap_item is None or self.current_selection_type is None:
            return super().mousePressEvent(event)

        if event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = True
            self.selection_start = self.mapToScene(event.position().toPoint())

            self._create_or_update_rect(
                self.current_selection_type,
                QRectF(self.selection_start, self.selection_start),
            )
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (
            self.is_selecting
            and self.selection_start is not None
            and self.current_selection_type is not None
        ):
            current_pos = self.mapToScene(event.position().toPoint())
            rect = QRectF(self.selection_start, current_pos).normalized()

            self._create_or_update_rect(self.current_selection_type, rect)
            self.rect_values[self.current_selection_type] = rect

            self._show_rect_status("正在框选", self.current_selection_type, rect)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.is_selecting
            and self.current_selection_type is not None
        ):
            self.is_selecting = False

            rect = self.rect_values.get(self.current_selection_type)

            if rect is not None:
                self._show_rect_status("选区完成", self.current_selection_type, rect)

            self.current_selection_type = None
        else:
            super().mouseReleaseEvent(event)

    def _create_or_update_rect(self, selection_type: str, rect: QRectF):
        if selection_type not in self.rect_items:
            item = QGraphicsRectItem()
            item.setZValue(20)

            pen = self._pen_for(selection_type)
            brush = self._brush_for(selection_type)

            item.setPen(pen)
            item.setBrush(brush)

            self.scene().addItem(item)
            self.rect_items[selection_type] = item

        self.rect_items[selection_type].setRect(rect)

    def _pen_for(self, selection_type: str) -> QPen:
        if selection_type == "image":
            color = QColor(255, 0, 0)
        elif selection_type == "words":
            color = QColor(0, 80, 255)
        else:
            color = QColor(0, 80, 255)

        pen = QPen(color)
        pen.setWidth(3)

        if selection_type == "full_page":
            pen.setStyle(Qt.PenStyle.DashLine)

        return pen

    def _brush_for(self, selection_type: str) -> QBrush:
        if selection_type == "image":
            return QBrush(QColor(255, 0, 0, 20))
        if selection_type == "words":
            return QBrush(QColor(0, 80, 255, 20))
        return QBrush(QColor(0, 80, 255, 10))

    def _selection_name(self, selection_type: str) -> str:
        if selection_type == "image":
            return "图片区域（红框）"
        if selection_type == "words":
            return "单词区域（蓝框）"
        if selection_type == "full_page":
            return "整页区域"
        return selection_type

    def _show_rect_status(self, prefix: str, selection_type: str, rect: QRectF):
        self._show_status(
            f"{prefix} - {self._selection_name(selection_type)}: "
            f"x={int(rect.x())}, y={int(rect.y())}, "
            f"w={int(rect.width())}, h={int(rect.height())}"
        )

    def _show_status(self, message: str):
        window = self.window()
        if hasattr(window, "statusBar"):
            window.statusBar().showMessage(message)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Oxford Enhancer")
        self.resize(1500, 950)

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

        root_layout = QHBoxLayout(central)

        self.left_panel = self._build_left_panel()
        root_layout.addWidget(self.left_panel)

        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)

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

        root_layout.addWidget(main_area, stretch=1)

    def _build_left_panel(self) -> QWidget:
        panel = QFrame()
        panel.setFixedWidth(320)
        panel.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(panel)

        mode_group = QGroupBox("框选模式")
        mode_layout = QVBoxLayout(mode_group)

        self.full_page_radio = QRadioButton("整页模式（默认）")
        self.region_radio = QRadioButton("区域模式（图片区域 + 单词区域）")

        self.full_page_radio.setChecked(True)

        self.mode_group = QButtonGroup()
        self.mode_group.addButton(self.full_page_radio)
        self.mode_group.addButton(self.region_radio)

        self.full_page_radio.toggled.connect(self.on_mode_changed)

        mode_layout.addWidget(self.full_page_radio)
        mode_layout.addWidget(QLabel("使用当前完整页面作为识别区域"))
        mode_layout.addSpacing(10)
        mode_layout.addWidget(self.region_radio)
        mode_layout.addWidget(QLabel("分别框选图片区域和单词区域"))

        layout.addWidget(mode_group)

        region_group = QGroupBox("区域设置（区域模式）")
        region_layout = QVBoxLayout(region_group)

        self.select_image_button = QPushButton("绘制图片区域（红框）")
        self.select_image_button.clicked.connect(
            lambda: self.pdf_view.start_selection("image")
        )

        self.clear_image_button = QPushButton("清除图片区域")
        self.clear_image_button.clicked.connect(
            lambda: self.pdf_view.clear_selection("image")
        )

        self.select_words_button = QPushButton("绘制单词区域（蓝框）")
        self.select_words_button.clicked.connect(
            lambda: self.pdf_view.start_selection("words")
        )

        self.clear_words_button = QPushButton("清除单词区域")
        self.clear_words_button.clicked.connect(
            lambda: self.pdf_view.clear_selection("words")
        )

        image_row = QHBoxLayout()
        image_row.addWidget(self.select_image_button)
        image_row.addWidget(self.clear_image_button)

        words_row = QHBoxLayout()
        words_row.addWidget(self.select_words_button)
        words_row.addWidget(self.clear_words_button)

        region_layout.addWidget(QLabel("图片区域：识别图中的编号"))
        region_layout.addLayout(image_row)
        region_layout.addSpacing(10)
        region_layout.addWidget(QLabel("单词区域：识别编号对应的英文单词"))
        region_layout.addLayout(words_row)

        layout.addWidget(region_group)

        action_group = QGroupBox("区域操作")
        action_layout = QVBoxLayout(action_group)

        self.apply_current_button = QPushButton("应用当前模式")
        self.apply_current_button.clicked.connect(self.apply_current_mode)

        self.clear_all_button = QPushButton("清除全部区域")
        self.clear_all_button.clicked.connect(self.clear_all_regions)

        action_layout.addWidget(self.apply_current_button)
        action_layout.addWidget(self.clear_all_button)

        layout.addWidget(action_group)

        help_group = QGroupBox("使用说明")
        help_layout = QVBoxLayout(help_group)

        help_text = QLabel(
            "1. 整页模式：直接使用整个当前页面。\n"
            "2. 区域模式：\n"
            "   - 红框：图片区域\n"
            "   - 蓝框：单词区域\n"
            "3. 后续OCR会分别识别两个区域，\n"
            "   再用编号进行匹配。"
        )
        help_text.setWordWrap(True)
        help_layout.addWidget(help_text)

        layout.addWidget(help_group)

        layout.addStretch()

        return panel

    def on_mode_changed(self):
        if self.full_page_radio.isChecked():
            self.statusBar().showMessage("当前模式：整页模式")
        else:
            self.statusBar().showMessage("当前模式：区域模式")

    def apply_current_mode(self):
        if self.pdf_doc is None:
            self.statusBar().showMessage("请先打开 PDF")
            return

        if self.full_page_radio.isChecked():
            self.pdf_view.set_full_page_region()
        else:
            self.statusBar().showMessage("区域模式：请分别绘制红框和蓝框")

    def clear_all_regions(self):
        self.pdf_view.clear_all_selections()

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