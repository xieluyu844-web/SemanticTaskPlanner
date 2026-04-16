from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class TaskInputPage(QWidget):
    save_task_requested = Signal(str, str)
    draft_autosave_requested = Signal(str)
    batch_import_requested = Signal()
    open_batch_sample_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._draft_dirty = False
        self._suspend_autosave = False
        self._build_ui()
        self._build_autosave_timer()
        self.clear_project()

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        layout = QVBoxLayout(self)
        self.project_label = QLabel("当前项目：未选择")
        self.project_label.setProperty("role", "sectionTitle")
        self.empty_hint = QLabel("请先在“首页/项目”新建或打开项目，再输入任务。")
        self.empty_hint.setProperty("role", "muted")
        self.draft_status = QLabel("草稿状态：未启用")
        self._set_label_state(self.draft_status, "draft")
        layout.addWidget(self.project_label)
        layout.addWidget(self.empty_hint)
        layout.addWidget(self.draft_status)

        row = QHBoxLayout()
        self.example_combo = QComboBox()
        self.example_combo.addItem("请选择示例任务（可选）")
        self.use_example_btn = QPushButton("填入示例")
        self.use_example_btn.setProperty("buttonRole", "primary")
        self.use_example_btn.clicked.connect(self._apply_example)
        row.addWidget(QLabel("示例："))
        row.addWidget(self.example_combo, 1)
        row.addWidget(self.use_example_btn)
        layout.addLayout(row)

        self.task_text = QTextEdit()
        self.task_text.setPlaceholderText("请输入自然语言任务描述，支持自由输入。")
        self.task_text.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.task_text, 1)

        self.save_btn = QPushButton("保存任务并解析")
        self.save_btn.setProperty("buttonRole", "primary")
        self.save_btn.clicked.connect(self._emit_save)
        row = QHBoxLayout()
        row.addWidget(self.save_btn)
        self.batch_import_btn = QPushButton("批量导入 CSV")
        self.batch_import_btn.clicked.connect(self.batch_import_requested.emit)
        row.addWidget(self.batch_import_btn)
        self.open_sample_btn = QPushButton("导入CSV示例文件")
        self.open_sample_btn.clicked.connect(self.open_batch_sample_requested.emit)
        row.addWidget(self.open_sample_btn)
        row.addStretch(1)
        layout.addLayout(row)

    def _build_autosave_timer(self) -> None:
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setInterval(4000)
        self.autosave_timer.timeout.connect(self._emit_autosave_if_needed)

    def set_project_name(self, name: str) -> None:
        self.project_label.setText(f"当前项目：{name}")
        self.empty_hint.setText("可输入任务并执行离线语义解析。")
        self._set_label_state(self.empty_hint, "info")
        self.draft_status.setText("草稿状态：自动保存已启用（4 秒）")
        self._set_label_state(self.draft_status, "draft")
        self._set_editable(True)

    def clear_project(self) -> None:
        self.project_label.setText("当前项目：未选择")
        self.empty_hint.setText("请先在“首页/项目”新建或打开项目，再输入任务。")
        self._set_label_state(self.empty_hint, "muted")
        self.draft_status.setText("草稿状态：未启用")
        self._set_label_state(self.draft_status, "draft")
        self._set_editable(False)
        self.clear_input()

    def clear_input(self) -> None:
        self._set_task_text("")
        self.example_combo.setCurrentIndex(0)

    def set_example_tasks(self, examples: list[str]) -> None:
        current = self.example_combo.currentText()
        self.example_combo.blockSignals(True)
        self.example_combo.clear()
        self.example_combo.addItem("请选择示例任务（可选）")
        for item in examples[:10]:
            self.example_combo.addItem(item)
        idx = self.example_combo.findText(current)
        if idx >= 0:
            self.example_combo.setCurrentIndex(idx)
        self.example_combo.blockSignals(False)

    def load_draft(self, draft_text: str, updated_at: str = "") -> None:
        self._set_task_text(draft_text)
        if updated_at:
            self.draft_status.setText(f"草稿状态：已恢复（保存时间：{updated_at}）")
        else:
            self.draft_status.setText("草稿状态：已恢复")
        self._set_label_state(self.draft_status, "info")

    def mark_draft_saved(self) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.draft_status.setText(f"草稿状态：已自动保存（{ts}）")
        self._set_label_state(self.draft_status, "success")

    def mark_draft_skipped(self) -> None:
        self.draft_status.setText("草稿状态：已检测到历史草稿，本次未恢复")
        self._set_label_state(self.draft_status, "risk")

    def mark_task_saved(self) -> None:
        self.draft_status.setText("草稿状态：已提交任务并清空草稿")
        self._set_label_state(self.draft_status, "success")

    def load_import_preview(self, task_text: str, success_count: int) -> None:
        self._set_task_text(task_text)
        self.draft_status.setText(f"草稿状态：批量导入完成，已加载最新任务预览（成功 {success_count} 条）")
        self._set_label_state(self.draft_status, "info")

    def _apply_example(self) -> None:
        text = self.example_combo.currentText().strip()
        if text.startswith("请选择示例任务"):
            return
        self._set_task_text(text)

    def _emit_save(self) -> None:
        source = self.example_combo.currentText().strip()
        if source.startswith("请选择示例任务"):
            source = ""
        self.save_task_requested.emit(self.task_text.toPlainText(), source)

    def _on_text_changed(self) -> None:
        if self._suspend_autosave or not self.task_text.isEnabled():
            return
        self._draft_dirty = True
        self.draft_status.setText("草稿状态：待自动保存...")
        self._set_label_state(self.draft_status, "draft")
        if not self.autosave_timer.isActive():
            self.autosave_timer.start()

    def _emit_autosave_if_needed(self) -> None:
        if not self.task_text.isEnabled() or not self._draft_dirty:
            return
        self._draft_dirty = False
        self.draft_autosave_requested.emit(self.task_text.toPlainText())

    def _set_task_text(self, text: str) -> None:
        self._suspend_autosave = True
        self.task_text.setPlainText(text)
        self._suspend_autosave = False
        self._draft_dirty = False

    def _set_editable(self, enabled: bool) -> None:
        self.example_combo.setEnabled(enabled)
        self.use_example_btn.setEnabled(enabled)
        self.task_text.setEnabled(enabled)
        self.save_btn.setEnabled(enabled)
        self.batch_import_btn.setEnabled(enabled)
        self.open_sample_btn.setEnabled(True)
        if not enabled:
            self.autosave_timer.stop()

    def _set_label_state(self, label: QLabel, state: str) -> None:
        label.setProperty("state", state)
        label.style().unpolish(label)
        label.style().polish(label)
