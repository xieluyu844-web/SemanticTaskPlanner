from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import settings


class SystemSettingsPage(QWidget):
    save_settings_requested = Signal(dict)

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        root_layout = QVBoxLayout(self)
        form = QFormLayout()

        self.export_path = QLineEdit(str(settings.get_default_export_path()))
        self.db_path = QLineEdit(str(settings.get_db_path()))
        form.addRow("默认导出路径：", self.export_path)
        form.addRow("SQLite 数据库文件：", self.db_path)

        root_layout.addLayout(form)
        root_layout.addStretch(1)

        action_row = QHBoxLayout()
        self.hint_label = QLabel("提示：数据库路径修改后，重启应用即可切换到新数据库。")
        self.hint_label.setProperty("state", "info")
        self.save_btn = QPushButton("保存系统设置")
        self.save_btn.setProperty("buttonRole", "primary")
        self.save_btn.clicked.connect(self._emit_save)
        action_row.addWidget(self.hint_label, 1)
        action_row.addWidget(self.save_btn)
        root_layout.addLayout(action_row)

    def load_settings(self, app_settings: dict | None = None) -> None:
        app_settings = app_settings or {}
        self.export_path.setText(str(app_settings.get("default_export_path", settings.get_default_export_path())))
        self.db_path.setText(str(app_settings.get("db_path", settings.get_db_path())))

    def _emit_save(self) -> None:
        self.save_settings_requested.emit(
            {
                "export_path": self.export_path.text().strip(),
                "db_path": self.db_path.text().strip(),
            }
        )
