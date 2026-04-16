from __future__ import annotations

import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class RuleConfigPage(QWidget):
    save_rules_requested = Signal(dict)
    refresh_rule_versions_requested = Signal()
    restore_rule_version_requested = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        root_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        root_layout.addWidget(self.tabs, 1)

        self._build_plan_tab()
        self._build_dictionary_tab()
        self._build_template_tab()
        self._build_version_tab()

        action_row = QHBoxLayout()
        self.hint_label = QLabel("提示：规则配置保存到当前项目，系统路径请在“系统设置”模块修改。")
        self.hint_label.setProperty("state", "info")
        self.save_btn = QPushButton("保存规则配置")
        self.save_btn.setProperty("buttonRole", "primary")
        self.save_btn.clicked.connect(self._emit_save)
        action_row.addWidget(self.hint_label, 1)
        action_row.addWidget(self.save_btn)
        root_layout.addLayout(action_row)

    def _build_plan_tab(self) -> None:
        tab = QWidget()
        form = QFormLayout(tab)

        self.default_priority_rules = "人员优先于设备；紧急任务优先于常规任务。"
        self.default_risk_rules = "避开烟雾区、坍塌区、禁入区。"
        self.default_return_conditions = "电量不足、通信异常、目标已确认。"

        self.priority_rules = QTextEdit(self.default_priority_rules)
        self.priority_rules.setFixedHeight(80)
        self.risk_rules = QTextEdit(self.default_risk_rules)
        self.risk_rules.setFixedHeight(80)
        self.return_conditions = QTextEdit(self.default_return_conditions)
        self.return_conditions.setFixedHeight(80)

        form.addRow("优先级规则：", self.priority_rules)
        form.addRow("风险规则：", self.risk_rules)
        form.addRow("返航/中止条件：", self.return_conditions)
        self.tabs.addTab(tab, "规划规则")

    def _build_dictionary_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(QLabel("默认关键词词典（JSON）"))
        self.keyword_dict_text = QTextEdit()
        self.keyword_dict_text.setPlaceholderText("请输入 JSON 对象")
        layout.addWidget(self.keyword_dict_text, 1)
        self.tabs.addTab(tab, "关键词词典")

    def _build_template_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(QLabel("默认任务模板（JSON 数组，每项为字符串）"))
        self.template_text = QTextEdit()
        self.template_text.setPlaceholderText("例如：[\"任务1\", \"任务2\"]")
        layout.addWidget(self.template_text, 1)
        self.tabs.addTab(tab, "任务模板")

    def _build_version_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(QLabel("规则版本历史（双击或选中后恢复）"))
        self.version_list = QListWidget()
        self.version_list.itemDoubleClicked.connect(self._emit_restore_selected)
        layout.addWidget(self.version_list, 1)

        row = QHBoxLayout()
        self.refresh_version_btn = QPushButton("刷新版本列表")
        self.refresh_version_btn.clicked.connect(self.refresh_rule_versions_requested.emit)
        self.restore_version_btn = QPushButton("恢复选中版本")
        self.restore_version_btn.setProperty("buttonRole", "success")
        self.restore_version_btn.clicked.connect(self._emit_restore_selected)
        row.addWidget(self.refresh_version_btn)
        row.addWidget(self.restore_version_btn)
        row.addStretch(1)
        layout.addLayout(row)
        self.tabs.addTab(tab, "规则版本")

    def load_rules(
        self,
        rules: dict,
        *,
        keyword_dict: dict | None = None,
        templates: list[str] | None = None,
    ) -> None:
        keyword_dict = keyword_dict or {}
        templates = templates or []

        self.priority_rules.setPlainText(rules.get("priority_rules", self.default_priority_rules))
        self.risk_rules.setPlainText(rules.get("risk_rules", self.default_risk_rules))
        self.return_conditions.setPlainText(rules.get("return_conditions", self.default_return_conditions))

        self.keyword_dict_text.setPlainText(json.dumps(keyword_dict, ensure_ascii=False, indent=2))
        self.template_text.setPlainText(json.dumps(templates, ensure_ascii=False, indent=2))

    def set_rule_versions(self, versions: list[dict]) -> None:
        self.version_list.clear()
        if not versions:
            item = QListWidgetItem("暂无规则版本记录")
            item.setFlags(Qt.NoItemFlags)
            self.version_list.addItem(item)
            return

        for version in versions:
            note = (version.get("note") or "").strip()
            text = f"{version.get('version_label', '-') } | {version.get('created_at', '-')}"
            if note:
                text += f" | 备注：{note}"
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, int(version["id"]))
            self.version_list.addItem(item)

    def _emit_restore_selected(self, _item: QListWidgetItem | None = None) -> None:
        item = self.version_list.currentItem()
        if not item:
            return
        version_id = item.data(Qt.UserRole)
        if not version_id:
            return
        self.restore_rule_version_requested.emit(int(version_id))

    def _emit_save(self) -> None:
        self.save_rules_requested.emit(
            {
                "priority_rules": self.priority_rules.toPlainText().strip(),
                "risk_rules": self.risk_rules.toPlainText().strip(),
                "return_conditions": self.return_conditions.toPlainText().strip(),
                "keyword_dict_json": self.keyword_dict_text.toPlainText().strip(),
                "template_json": self.template_text.toPlainText().strip(),
            }
        )
