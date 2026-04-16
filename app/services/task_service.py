from __future__ import annotations

import sqlite3
from datetime import datetime

from app.db.database import Database


class TaskService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def create_task(
        self,
        project_id: int,
        raw_text: str,
        template_name: str = "",
        *,
        conn: sqlite3.Connection | None = None,
    ) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        sql = """
        INSERT INTO tasks(project_id, raw_text, template_name, created_at)
        VALUES (?, ?, ?, ?)
        """
        params = (project_id, raw_text, template_name, now)
        if conn is not None:
            cur = conn.execute(sql, params)
            return int(cur.lastrowid)
        return self.db.execute(sql, params)

    def list_tasks(self, project_id: int, limit: int = 20) -> list[dict]:
        sql = """
        SELECT id, raw_text, template_name, created_at
        FROM tasks
        WHERE project_id = ?
        ORDER BY id DESC
        LIMIT ?
        """
        rows = self.db.fetch_all(sql, (project_id, limit))
        return [dict(row) for row in rows]
