from __future__ import annotations

import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class ResultPage(QWidget):
    export_requested = Signal(str)
    PARSE_TABLE_FIELDS = [
        ("task_type", "任务类型"),
        ("target", "目标对象"),
        ("attributes", "任务属性"),
        ("location", "执行位置"),
        ("priority", "优先级"),
        ("constraints", "约束条件"),
        ("return_condition", "返航条件"),
        ("missing_items", "缺失项"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()
        self.set_result("", {}, {})

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        root_layout = QVBoxLayout(self)
        self.empty_label = QLabel("暂无结果，请先完成任务解析并生成执行方案。")
        self._set_label_state(self.empty_label, "draft")
        root_layout.addWidget(self.empty_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setSpacing(14)

        self._build_compare_section()
        self._build_chart_section()

        self.risks = self._add_section("风险提示", tone="risk")
        self.return_label = self._add_section("返航条件", tone="info")
        self.replan_label = self._add_section("重规划建议", tone="danger")
        self.scroll_layout.addStretch(1)

        self.scroll.setWidget(self.scroll_content)
        root_layout.addWidget(self.scroll, 1)

        export_row = QHBoxLayout()
        self.export_json_btn = QPushButton("导出 JSON")
        self.export_json_btn.setProperty("buttonRole", "primary")
        self.export_json_btn.clicked.connect(lambda: self.export_requested.emit("json"))
        self.export_txt_btn = QPushButton("导出 TXT 报告")
        self.export_txt_btn.clicked.connect(lambda: self.export_requested.emit("txt"))
        export_row.addWidget(self.export_json_btn)
        export_row.addWidget(self.export_txt_btn)
        export_row.addStretch(1)
        root_layout.addLayout(export_row)

    def _build_compare_section(self) -> None:
        title = QLabel("任务/解析/规划对照")
        title.setProperty("role", "sectionTitle")
        self.scroll_layout.addWidget(title)

        row = QHBoxLayout()
        self.raw_task = self._build_card("原始任务", row)
        self.parse_result_table = self._build_parse_table_card(row)
        self.plan_result = self._build_card("推荐执行方案", row)
        self.scroll_layout.addLayout(row)

    def _build_chart_section(self) -> None:
        title = QLabel("本地统计图（离线）")
        title.setProperty("role", "sectionTitle")
        self.scroll_layout.addWidget(title)

        chart_box = QFrame()
        chart_box.setObjectName("chartPanel")
        chart_layout = QVBoxLayout(chart_box)
        chart_layout.setSpacing(8)

        self.steps_bar = self._build_chart_row("步骤数量", chart_layout)
        self.risk_bar = self._build_chart_row("风险项数量", chart_layout)
        self.completeness_bar = self._build_chart_row("字段完整度", chart_layout)
        self.scroll_layout.addWidget(chart_box)

    def _build_chart_row(self, title: str, parent_layout: QVBoxLayout) -> QProgressBar:
        row = QHBoxLayout()
        label = QLabel(title)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(0)
        row.addWidget(label)
        row.addWidget(bar, 1)
        parent_layout.addLayout(row)
        return bar

    def _build_card(self, title: str, parent_layout: QHBoxLayout) -> QLabel:
        card = QFrame()
        card.setObjectName("resultCard")
        card.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(card)
        t = QLabel(title)
        t.setProperty("role", "sectionTitle")
        v = QLabel("-")
        v.setTextFormat(Qt.PlainText)
        v.setWordWrap(True)
        v.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(t)
        layout.addWidget(v, 1)
        parent_layout.addWidget(card, 1)
        return v

    def _build_parse_table_card(self, parent_layout: QHBoxLayout) -> QTableWidget:
        card = QFrame()
        card.setObjectName("resultCard")
        card.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(card)

        title = QLabel("结构化解析结果")
        title.setProperty("role", "sectionTitle")
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels(["字段", "结果"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.horizontalHeader().setStretchLastSection(True)
        table.setColumnWidth(0, 120)

        layout.addWidget(title)
        layout.addWidget(table, 1)
        parent_layout.addWidget(card, 1)
        return table

    def _add_section(self, title: str, tone: str = "info") -> QLabel:
        title_label = QLabel(title)
        title_label.setProperty("role", "sectionTitle")
        self._set_label_state(title_label, tone)
        value_label = QLabel("-")
        value_label.setTextFormat(Qt.PlainText)
        value_label.setWordWrap(True)
        value_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._set_label_state(value_label, tone)
        self.scroll_layout.addWidget(title_label)
        self.scroll_layout.addWidget(value_label)
        return value_label

    def set_result(self, raw_task: str, parsed: dict, plan: dict) -> None:
        has_result = bool(raw_task or parsed or plan)
        self.empty_label.setText(
            "结果已生成，可查看对照内容、离线统计图并导出 JSON/TXT 报告。"
            if has_result
            else "暂无结果，请先完成任务解析并生成执行方案。"
        )
        self._set_label_state(self.empty_label, "info" if has_result else "draft")

        self.raw_task.setText(raw_task or "-")
        self._set_parse_table(parsed or {})
        self.plan_result.setText(self._format_plan_text(plan))

        risk_tips = (plan or {}).get("risk_tips", [])
        self.risks.setText("\n".join(risk_tips) if risk_tips else "-")
        self.return_label.setText((plan or {}).get("return_conditions", "") or "-")
        self.replan_label.setText((plan or {}).get("replan_suggestion", "") or "-")
        self._update_chart_values(parsed, plan)

    def _format_plan_text(self, plan: dict | None) -> str:
        if not plan:
            return "-"
        summary = (plan or {}).get("summary", "")
        steps = (plan or {}).get("steps", [])
        lines = [summary] if summary else []
        for idx, step in enumerate(steps, start=1):
            text = str(step).strip()
            if not text:
                continue
            if re.match(r"^\d+\s*[\)\.、]", text):
                lines.append(text)
            else:
                lines.append(f"{idx}. {text}")
        return "\n".join(lines) if lines else "-"

    def _update_chart_values(self, parsed: dict, plan: dict) -> None:
        steps = (plan or {}).get("steps", [])
        risks = (plan or {}).get("risk_tips", [])
        fields = ("task_type", "target", "location", "priority", "constraints", "return_condition")
        filled = sum(1 for key in fields if str((parsed or {}).get(key, "")).strip())
        completeness = int((filled / len(fields)) * 100) if fields else 0

        self.steps_bar.setValue(min(100, len(steps) * 20))
        self.risk_bar.setValue(min(100, len(risks) * 20))
        self.completeness_bar.setValue(completeness)

    def _set_parse_table(self, parsed: dict) -> None:
        rows = []
        for key, label in self.PARSE_TABLE_FIELDS:
            value = self._get_parsed_value(parsed, key)
            rows.append((label, value or "-"))

        self.parse_result_table.setRowCount(len(rows))
        for r, (label, value) in enumerate(rows):
            label_item = QTableWidgetItem(label)
            value_item = QTableWidgetItem(value)
            label_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            value_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.parse_result_table.setItem(r, 0, label_item)
            self.parse_result_table.setItem(r, 1, value_item)
        self.parse_result_table.resizeRowsToContents()

    def _get_parsed_value(self, parsed: dict, key: str) -> str:
        if key == "target":
            return str(parsed.get("target", parsed.get("target_object", ""))).strip()
        if key == "location":
            return str(parsed.get("location", parsed.get("location_desc", ""))).strip()
        if key == "priority":
            return str(parsed.get("priority", parsed.get("priority_condition", ""))).strip()
        if key == "constraints":
            return str(parsed.get("constraints", parsed.get("risk_area", ""))).strip()
        return str(parsed.get(key, "")).strip()

    def _set_label_state(self, label: QLabel, state: str) -> None:
        label.setProperty("state", state)
        label.style().unpolish(label)
        label.style().polish(label)
