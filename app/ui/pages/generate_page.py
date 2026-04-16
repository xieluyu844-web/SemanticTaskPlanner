from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QPushButton, QTextEdit, QVBoxLayout, QWidget


class GeneratePage(QWidget):
    generate_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        layout = QVBoxLayout(self)
        self.generate_btn = QPushButton("一键生成行动建议")
        self.generate_btn.setProperty("buttonRole", "primary")
        self.generate_btn.clicked.connect(self.generate_requested.emit)
        self.log_text = QTextEdit()
        self.log_text.setObjectName("statusLog")
        self.log_text.setReadOnly(True)
        self.log_text.setPlaceholderText("生成过程状态将显示在这里...")
        layout.addWidget(self.generate_btn)
        layout.addWidget(self.log_text, 1)

    def set_status(self, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{ts}] {message}")
