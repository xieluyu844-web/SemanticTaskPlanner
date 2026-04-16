from __future__ import annotations

import html
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from PySide6.QtGui import QFont, QPageSize, QPdfWriter, QTextDocument

from app.db.database import Database
from app.utils.field_text_mapper import build_value_texts


class PlannerService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def generate_plan(self, parsed: dict, rules: dict | None = None) -> dict:
        rules = rules or {}
        task_type = parsed.get("task_type", "未识别")
        target = parsed.get("target") or parsed.get("target_object") or "未明确"
        location = parsed.get("location") or parsed.get("location_desc") or "未明确"
        priority = parsed.get("priority") or parsed.get("priority_condition") or "中"
        attributes = parsed.get("attributes", "")
        constraints = parsed.get("constraints") or parsed.get("risk_area") or ""

        summary = (
            f"任务类型：{task_type}；"
            f"目标：{target}；"
            f"区域：{location}；"
            f"优先级：{priority}。"
        )
        if attributes:
            summary += f" 属性：{attributes}。"

        steps = [
            "1) 执行前检查电量、通信链路与安全参数。",
            "2) 按优先级进入目标区域执行任务，并持续记录关键状态。",
            "3) 如触发约束条件，立即规避风险并上报，再执行重规划。",
            "4) 满足返航条件后结束任务并安全返航。",
        ]

        risk_tips: list[str] = []
        if constraints:
            risk_tips.extend([item for item in constraints.split("；") if item.strip()])
        risk_rule = rules.get("risk_rules", "").strip()
        if risk_rule:
            risk_tips.append(f"规则约束：{risk_rule}")
        if not risk_tips:
            risk_tips.append("未识别明显风险约束，建议按标准安全流程执行。")

        parsed_return = parsed.get("return_condition", "").strip()
        rules_return = rules.get("return_conditions", "").strip()
        return_conditions = parsed_return or rules_return or "电量低于30%或通信异常时返航"
        replan = "约束变化（天气、障碍、目标位置）时，建议重新解析并生成方案。"

        return {
            "summary": summary,
            "steps": steps,
            "risk_tips": risk_tips,
            "return_conditions": return_conditions,
            "replan_suggestion": replan,
        }

    def save_plan(self, task_id: int, plan: dict, *, conn: sqlite3.Connection | None = None) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        sql = """
        INSERT INTO plans(task_id, summary, steps_json, risk_tips_json, replan_suggestion, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (
            task_id,
            plan.get("summary", ""),
            json.dumps(plan.get("steps", []), ensure_ascii=False),
            json.dumps(plan.get("risk_tips", []), ensure_ascii=False),
            plan.get("replan_suggestion", ""),
            now,
        )
        if conn is not None:
            cur = conn.execute(sql, params)
            return int(cur.lastrowid)
        return self.db.execute(sql, params)

    def export_txt_report(
        self,
        project_name: str,
        task_text: str,
        parsed: dict,
        plan: dict,
        report_dir: Path,
    ) -> Path:
        report_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = self._safe_file_name(project_name)
        file_path = report_dir / f"{safe_name}_{timestamp}.txt"

        lines = [
            f"项目名称：{project_name}",
            f"导出时间：{datetime.now().isoformat(timespec='seconds')}",
            "",
            "一、原始任务",
            task_text or "",
            "",
            "二、结构化解析结果",
            json.dumps(parsed or {}, ensure_ascii=False, indent=2),
            "",
            "三、字段文字说明",
            json.dumps((parsed or {}).get("value_text", build_value_texts(parsed or {})), ensure_ascii=False, indent=2),
            "",
            "四、推荐执行方案",
            json.dumps(plan or {}, ensure_ascii=False, indent=2),
            "",
        ]
        file_path.write_text("\n".join(lines), encoding="utf-8")
        return file_path

    def export_json_result(
        self,
        project_name: str,
        task_text: str,
        parsed: dict,
        plan: dict,
        report_dir: Path,
    ) -> Path:
        report_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = self._safe_file_name(project_name)
        file_path = report_dir / f"{safe_name}_{timestamp}.json"
        data = {
            "project_name": project_name,
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "raw_task": task_text or "",
            "parsed_result": parsed or {},
            "parsed_value_text": (parsed or {}).get("value_text", build_value_texts(parsed or {})),
            "recommended_plan": plan or {},
        }
        file_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return file_path

    def export_pdf_report(
        self,
        project_name: str,
        task_text: str,
        parsed: dict,
        plan: dict,
        report_dir: Path,
    ) -> Path:
        report_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = self._safe_file_name(project_name)
        file_path = report_dir / f"{safe_name}_{timestamp}.pdf"

        html_content = self._build_pdf_html(project_name, task_text, parsed, plan)
        writer = QPdfWriter(str(file_path))
        writer.setPageSize(QPageSize(QPageSize.A4))
        writer.setResolution(120)

        doc = QTextDocument()
        doc.setDefaultFont(QFont("Microsoft YaHei", 10))
        doc.setHtml(html_content)
        doc.print(writer)
        return file_path

    def _build_pdf_html(self, project_name: str, task_text: str, parsed: dict, plan: dict) -> str:
        def block(title: str, body: str) -> str:
            return (
                f"<h2>{html.escape(title)}</h2>"
                f"<pre style='white-space:pre-wrap; font-family:Microsoft YaHei, sans-serif;'>{html.escape(body)}</pre>"
            )

        parsed_text = json.dumps(parsed or {}, ensure_ascii=False, indent=2)
        plan_text = json.dumps(plan or {}, ensure_ascii=False, indent=2)
        value_text = json.dumps((parsed or {}).get("value_text", build_value_texts(parsed or {})), ensure_ascii=False, indent=2)

        return (
            "<html><body style='font-family:Microsoft YaHei, sans-serif;'>"
            f"<h1>语义任务规划报告</h1>"
            f"<p><b>项目名称：</b>{html.escape(project_name)}</p>"
            f"<p><b>导出时间：</b>{html.escape(datetime.now().isoformat(timespec='seconds'))}</p>"
            f"{block('一、原始任务', task_text or '')}"
            f"{block('二、结构化解析结果', parsed_text)}"
            f"{block('三、字段文字说明', value_text)}"
            f"{block('四、推荐执行方案', plan_text)}"
            "</body></html>"
        )

    def _safe_file_name(self, name: str) -> str:
        safe = re.sub(r'[\\/:*?"<>|]+', "_", name or "未命名项目").strip()
        return safe or "未命名项目"
