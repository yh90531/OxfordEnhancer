from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QStatusBar,
    QMenuBar,
)
from PySide6.QtCore import Qt


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Oxford Enhancer")
        self.resize(1400, 900)

        # 菜单栏
        menu_bar = self.menuBar()
        menu_bar.addMenu("文件(File)")
        menu_bar.addMenu("编辑(Edit)")
        menu_bar.addMenu("工具(Tools)")
        menu_bar.addMenu("帮助(Help)")

        # 中央窗口
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)

        title = QLabel("Oxford Enhancer")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size:28px;
            font-weight:bold;
            padding:20px;
        """)

        layout.addWidget(title)

        info = QLabel(
            "Version 0.1\n\n"
            "当前阶段：开发 PDF 浏览器\n\n"
            "下一步：打开 PDF"
        )

        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet("font-size:18px;")

        layout.addWidget(info)

        layout.addStretch()

        # 状态栏
        status = QStatusBar()
        status.showMessage("Ready")
        self.setStatusBar(status)