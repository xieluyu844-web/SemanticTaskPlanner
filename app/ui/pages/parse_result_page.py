from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

class ParseResultPage(QWidget):
    STATUS_COLORS = {
        "已识别": QColor("#2E7D4F"),
        "缺失": QColor("#C47A1B"),
    }

    TABLE_FIELDS = [
        ("task_type", "任务类型"),
        ("target", "目标对象"),
        ("attributes", "任务属性"),
        ("location", "执行位置"),
        ("priority", "优先级"),
        ("constraints", "约束条件"),
        ("return_condition", "返航条件"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()
        self.set_parse_result({})

    def _build_ui(self) -> None:
        self.setObjectName("pageContainer")
        root_layout = QVBoxLayout(self)
        root_layout.setSpacing(10)

        self.summary_box = QFrame()
        self.summary_box.setObjectName("chartPanel")
        summary_layout = QHBoxLayout(self.summary_box)
        summary_layout.setContentsMargins(10, 8, 10, 8)
        summary_layout.setSpacing(16)

        self.summary_status = QLabel("[解析状态：-]")
        self.summary_priority = QLabel("[优先级：-]")
        self.summary_location = QLabel("[位置：-]")
        self.summary_missing = QLabel("[缺失项：-]")
        for w in (
            self.summary_status,
            self.summary_priority,
            self.summary_location,
            self.summary_missing,
        ):
            w.setTextFormat(Qt.PlainText)
            w.setTextInteractionFlags(Qt.TextSelectableByMouse)
            summary_layout.addWidget(w)
        summary_layout.addStretch(1)
        root_layout.addWidget(self.summary_box)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["字段名称", "解析结果", "状态", "建议"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setWordWrap(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.setColumnWidth(0, 120)
        self.table.setColumnWidth(1, 260)
        self.table.setColumnWidth(2, 80)
        root_layout.addWidget(self.table, 1)

        tips_title = QLabel("提示")
        tips_title.setProperty("role", "sectionTitle")
        root_layout.addWidget(tips_title)

        self.tips_box = QTextEdit()
        self.tips_box.setReadOnly(True)
        self.tips_box.setMinimumHeight(100)
        self.tips_box.setObjectName("statusLog")
        root_layout.addWidget(self.tips_box)

    def set_parse_result(self, result: dict) -> None:
        if not isinstance(result, dict) or not result:
            self._set_summary("-", "-", "-", "-")
            self.table.setRowCount(0)
            self.tips_box.setPlainText("暂无解析结果，请先在“任务输入”页保存并解析任务。")
            self._set_label_state(self.summary_status, "draft")
            self._set_label_state(self.summary_priority, "draft")
            self._set_label_state(self.summary_location, "draft")
            self._set_label_state(self.summary_missing, "draft")
            return

        mapping = self._build_mapping(result)
        rows: list[tuple[str, str, str, str]] = []
        missing_labels: list[str] = []
        for field_key, label in self.TABLE_FIELDS:
            value = str(mapping.get(field_key, "")).strip() or "-"
            identified = value != "-"
            status = "已识别" if identified else "缺失"
            suggestion = self._build_suggestion(field_key, identified, value)
            rows.append((label, value, status, suggestion))
            if not identified:
                missing_labels.append(label)

        self._fill_table(rows)

        priority = str(mapping.get("priority", "")).strip() or "-"
        location = str(mapping.get("location", "")).strip() or "-"
        missing_count = len(missing_labels)
        self._set_summary("完成", priority, location, str(missing_count))
        self._set_label_state(self.summary_status, "success")
        self._set_label_state(
            self.summary_priority,
            "danger" if priority == "高" else ("risk" if priority == "中" else "info"),
        )
        self._set_label_state(self.summary_location, "info")
        self._set_label_state(self.summary_missing, "risk" if missing_count else "success")

        tips = self._build_tips(result, missing_labels)
        self.tips_box.setPlainText("\n".join(tips))

    def _build_mapping(self, result: dict) -> dict:
        return {
            "task_type": result.get("task_type", ""),
            "target": result.get("target", result.get("target_object", "")),
            "attributes": result.get("attributes", ""),
            "location": result.get("location", result.get("location_desc", "")),
            "priority": result.get("priority", result.get("priority_condition", "")),
            "constraints": result.get("constraints", result.get("risk_area", "")),
            "return_condition": result.get("return_condition", ""),
        }

    def _fill_table(self, rows: list[tuple[str, str, str, str]]) -> None:
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                if c == 2:
                    color = self.STATUS_COLORS.get(value)
                    if color is not None:
                        item.setForeground(color)
                self.table.setItem(r, c, item)
        self.table.resizeRowsToContents()

    def _set_summary(self, status: str, priority: str, location: str, missing_count: str) -> None:
        self.summary_status.setText(f"[解析状态：{status}]")
        self.summary_priority.setText(f"[优先级：{priority}]")
        self.summary_location.setText(f"[位置：{location}]")
        self.summary_missing.setText(f"[缺失项：{missing_count}]")

    def _build_suggestion(self, field_key: str, identified: bool, value: str) -> str:
        if not identified:
            return "建议补充"
        if field_key == "priority":
            if value == "高":
                return "建议立即执行"
            if value == "中":
                return "建议尽快执行"
            if value == "低":
                return "建议按计划执行"
        if field_key == "constraints":
            return "建议持续核验"
        return "-"

    def _build_tips(self, result: dict, missing_labels: list[str]) -> list[str]:
        tips: list[str] = []
        raw_missing = str(result.get("missing_items", "")).strip()
        if raw_missing:
            tips.append(f"- 缺失项：{raw_missing}")
        elif missing_labels:
            tips.append(f"- 缺失项：{'、'.join(missing_labels)}未明确")
        else:
            tips.append("- 缺失项：无")

        if "约束条件" in missing_labels:
            tips.append("- 建议补充：禁飞区、危险源、天气限制")
        elif missing_labels:
            tips.append("- 建议补充：完善缺失字段后重新解析")
        else:
            tips.append("- 建议：字段完整，可进入生成方案阶段")
        return tips

    def _set_label_state(self, label: QLabel, state: str) -> None:
        label.setProperty("state", state)
        label.style().unpolish(label)
        label.style().polish(label)
