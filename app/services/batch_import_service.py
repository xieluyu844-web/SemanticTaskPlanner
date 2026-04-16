from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from app.db.database import Database
from app.services.semantic_parser_service import SemanticParserService
from app.services.task_service import TaskService
from app.utils.validators import validate_task_input


class BatchImportService:
    def __init__(
        self,
        db: Database,
        task_service: TaskService,
        semantic_parser_service: SemanticParserService,
    ) -> None:
        self.db = db
        self.task_service = task_service
        self.semantic_parser_service = semantic_parser_service

    def import_csv(self, project_id: int, csv_path: Path) -> dict:
        rows = self._read_csv_rows(csv_path)
        parsed_rows = self._extract_task_texts(rows)

        success_count = 0
        failed_count = 0
        skipped_count = 0
        errors: list[str] = []
        created_task_ids: list[int] = []

        for idx, text in enumerate(parsed_rows, start=1):
            text = (text or "").strip()
            if not text:
                skipped_count += 1
                continue

            ok, msg = validate_task_input(text)
            if not ok:
                failed_count += 1
                errors.append(f"第 {idx} 行校验失败：{msg}")
                continue

            try:
                # Keep one row import atomic: task save and parse save succeed or fail together.
                with self.db.transaction() as conn:
                    task_id = self.task_service.create_task(project_id, text, "批量导入", conn=conn)
                    parsed = self.semantic_parser_service.parse_task(text)
                    self.semantic_parser_service.save_parse_result(task_id, parsed, conn=conn)
                created_task_ids.append(task_id)
                success_count += 1
            except Exception as exc:
                failed_count += 1
                errors.append(f"第 {idx} 行导入失败：{exc}")

        total_count = len(parsed_rows)
        self._record_import_log(
            project_id=project_id,
            file_path=str(csv_path),
            total_count=total_count,
            success_count=success_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            errors=errors,
        )

        return {
            "total_count": total_count,
            "success_count": success_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "errors": errors,
            "created_task_ids": created_task_ids,
        }

    def list_recent_import_logs(self, project_id: int, limit: int = 10) -> list[dict]:
        rows = self.db.fetch_all(
            """
            SELECT id, file_path, total_count, success_count, failed_count, skipped_count, created_at
            FROM batch_import_logs
            WHERE project_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (project_id, limit),
        )
        return [dict(row) for row in rows]

    def _read_csv_rows(self, csv_path: Path) -> list[dict]:
        for encoding in ("utf-8-sig", "gbk"):
            try:
                with csv_path.open("r", encoding=encoding, newline="") as f:
                    raw_rows = [row for row in csv.reader(f)]
                if not raw_rows:
                    return []

                header = [str(x).strip() for x in raw_rows[0]]
                header_text = "|".join(header).lower()
                looks_like_header = ("任务" in header_text) or ("task" in header_text) or ("text" in header_text)

                if looks_like_header:
                    data_rows = raw_rows[1:]
                    result: list[dict] = []
                    for row in data_rows:
                        padded = row + [""] * max(0, len(header) - len(row))
                        result.append({header[i]: (padded[i] if i < len(padded) else "") for i in range(len(header))})
                    return result

                return [{"task_text": (row[0] if row else "")} for row in raw_rows]
            except UnicodeDecodeError:
                continue
        raise UnicodeDecodeError("csv", b"", 0, 1, "CSV 编码不支持，请使用 UTF-8 或 GBK。")

    def _extract_task_texts(self, rows: list[dict]) -> list[str]:
        if not rows:
            return []
        preferred_columns = ("task_text", "任务文本", "任务", "raw_text", "text")
        headers = list(rows[0].keys())

        selected = ""
        for col in preferred_columns:
            if col in headers:
                selected = col
                break
        if not selected:
            selected = headers[0]
        return [str(row.get(selected, "") or "").strip() for row in rows]

    def _record_import_log(
        self,
        *,
        project_id: int,
        file_path: str,
        total_count: int,
        success_count: int,
        failed_count: int,
        skipped_count: int,
        errors: list[str],
    ) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        self.db.execute(
            """
            INSERT INTO batch_import_logs(
                project_id, file_path, total_count, success_count, failed_count, skipped_count, error_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                file_path,
                total_count,
                success_count,
                failed_count,
                skipped_count,
                json.dumps(errors, ensure_ascii=False),
                now,
            ),
        )
