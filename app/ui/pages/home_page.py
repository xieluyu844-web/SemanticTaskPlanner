from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class HomePage(QWidget):
    create_project_requested = Signal(dict)
    save_project_requested = Signal(dict)
    save_as_project_requested = Signal(dict)
    open_recent_project_requested = Signal(int, str)
    project_filter_changed = Signal(str)
    archive_project_requested = Signal()
    delete_project_requested = Signal()
    restore_project_requested = Signal()

    FILTER_ACTIVE = "active"
    FILTER_ARCHIVED = "archived"
    FILTER_DELETED = "deleted"

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        layout = QHBoxLayout(self)

        create_box = QGroupBox("项目初始化")
        create_box.setObjectName("panelGroup")
        form_layout = QFormLayout(create_box)

        self.project_name = QLineEdit()
        self.scenario = QComboBox()
        self.scenario.addItems(["搜救", "巡检", "巡逻", "应急演练", "教学演示"])
        self.description = QTextEdit()
        self.description.setPlaceholderText("输入项目背景、任务目标与约束...")
        self.description.setFixedHeight(120)

        self.create_btn = QPushButton("新建项目")
        self.create_btn.setProperty("buttonRole", "primary")
        self.create_btn.clicked.connect(self._emit_create_project)
        self.save_btn = QPushButton("保存项目")
        self.save_btn.setProperty("buttonRole", "success")
        self.save_btn.clicked.connect(self._emit_save_project)
        self.save_as_btn = QPushButton("另存为项目")
        self.save_as_btn.clicked.connect(self._emit_save_as_project)

        form_layout.addRow("项目名称：", self.project_name)
        form_layout.addRow("应用场景：", self.scenario)
        form_layout.addRow("任务说明：", self.description)
        button_row = QHBoxLayout()
        button_row.addWidget(self.create_btn)
        button_row.addWidget(self.save_btn)
        button_row.addWidget(self.save_as_btn)
        form_layout.addRow("", button_row)

        right = QVBoxLayout()
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("项目列表："))
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("活跃项目", self.FILTER_ACTIVE)
        self.filter_combo.addItem("已归档项目", self.FILTER_ARCHIVED)
        self.filter_combo.addItem("已删除项目", self.FILTER_DELETED)
        self.filter_combo.currentIndexChanged.connect(self._emit_filter_changed)
        filter_row.addWidget(self.filter_combo, 1)
        right.addLayout(filter_row)

        self.recent_list = QListWidget()
        self.recent_list.itemDoubleClicked.connect(self._emit_open_recent)
        right.addWidget(self.recent_list, 1)
        self.open_btn = QPushButton("打开选中项目")
        self.open_btn.setProperty("buttonRole", "primary")
        self.open_btn.clicked.connect(self._emit_open_selected)
        right.addWidget(self.open_btn)

        lifecycle_row = QHBoxLayout()
        self.archive_btn = QPushButton("归档当前项目")
        self.archive_btn.clicked.connect(self.archive_project_requested.emit)
        self.delete_btn = QPushButton("删除当前项目")
        self.delete_btn.setProperty("buttonRole", "danger")
        self.delete_btn.clicked.connect(self.delete_project_requested.emit)
        self.restore_btn = QPushButton("恢复当前项目")
        self.restore_btn.setProperty("buttonRole", "success")
        self.restore_btn.clicked.connect(self.restore_project_requested.emit)
        lifecycle_row.addWidget(self.archive_btn)
        lifecycle_row.addWidget(self.delete_btn)
        lifecycle_row.addWidget(self.restore_btn)
        right.addLayout(lifecycle_row)

        guide_box = QGroupBox("操作流程")
        guide_box.setObjectName("panelGroup")
        guide_layout = QVBoxLayout(guide_box)
        guide_text = QLabel(
            "1. 新建/打开项目并填写任务背景。\n"
            "2. 在“任务输入”中录入任务并保存解析。\n"
            "3. 到“规则配置”和“系统设置”完善参数。\n"
            "4. 在“一键生成”中生成方案。\n"
            "5. 在“结果展示”中查看完整结果并导出报告。"
        )
        guide_text.setWordWrap(True)
        guide_text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        guide_text.setProperty("role", "muted")
        guide_layout.addWidget(guide_text)
        right.addWidget(guide_box)

        version_hint = QLabel("V1.1 目标：离线运行、可演示、可打包。", alignment=Qt.AlignRight)
        version_hint.setProperty("state", "info")
        right.addWidget(version_hint)

        layout.addWidget(create_box, 3)
        layout.addLayout(right, 2)

    def set_recent_projects(self, projects: list[dict]) -> None:
        self.recent_list.clear()
        for p in projects:
            status = p.get("status", "active")
            status_text = {"active": "活跃", "archived": "归档", "deleted": "已删除"}.get(status, status)
            text = f"{p['name']} | {p.get('scenario', '')} | {status_text} | {p.get('created_at', '')}"
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, (p["id"], p["name"]))
            self.recent_list.addItem(item)

    def current_filter(self) -> str:
        return str(self.filter_combo.currentData() or self.FILTER_ACTIVE)

    def _emit_create_project(self) -> None:
        self.create_project_requested.emit(self.get_form_payload())

    def _emit_save_project(self) -> None:
        self.save_project_requested.emit(self.get_form_payload())

    def _emit_save_as_project(self) -> None:
        self.save_as_project_requested.emit(self.get_form_payload())

    def _emit_open_recent(self, item: QListWidgetItem) -> None:
        project_id, name = item.data(Qt.UserRole)
        self.open_recent_project_requested.emit(int(project_id), str(name))

    def _emit_open_selected(self) -> None:
        item = self.recent_list.currentItem()
        if not item:
            return
        self._emit_open_recent(item)

    def _emit_filter_changed(self) -> None:
        self.project_filter_changed.emit(self.current_filter())

    def get_form_payload(self) -> dict:
        return {
            "name": self.project_name.text().strip(),
            "scenario": self.scenario.currentText(),
            "description": self.description.toPlainText().strip(),
        }

    def set_project_form(self, name: str, scenario: str, description: str) -> None:
        self.project_name.setText(name)
        idx = self.scenario.findText(scenario)
        self.scenario.setCurrentIndex(idx if idx >= 0 else 0)
        self.description.setPlainText(description)
