from __future__ import annotations

import json
from datetime import datetime

from app.db.database import Database


class RuleVersionService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def create_version(self, project_id: int, rules_payload: dict, note: str = "") -> int:
        return self.db.execute(
            """
            INSERT INTO rule_versions(project_id, version_label, note, rules_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                project_id,
                self._new_version_label(),
                note.strip(),
                json.dumps(rules_payload, ensure_ascii=False),
                self._now(),
            ),
        )

    def list_versions(self, project_id: int, limit: int = 10) -> list[dict]:
        rows = self.db.fetch_all(
            """
            SELECT id, version_label, note, created_at
            FROM rule_versions
            WHERE project_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (project_id, limit),
        )
        return [dict(row) for row in rows]

    def get_version_payload(self, version_id: int) -> dict | None:
        row = self.db.fetch_one(
            """
            SELECT rules_json
            FROM rule_versions
            WHERE id = ?
            """,
            (version_id,),
        )
        if not row:
            return None
        return json.loads(row["rules_json"])

    @staticmethod
    def _new_version_label() -> str:
        return datetime.now().strftime("R%Y%m%d_%H%M%S")

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")
