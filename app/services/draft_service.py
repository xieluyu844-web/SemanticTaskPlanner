from __future__ import annotations

from datetime import datetime

from app.db.database import Database


class DraftService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_draft(self, project_id: int) -> dict | None:
        row = self.db.fetch_one(
            """
            SELECT project_id, draft_text, updated_at
            FROM drafts
            WHERE project_id = ?
            """,
            (project_id,),
        )
        return dict(row) if row else None

    def save_draft(self, project_id: int, draft_text: str) -> None:
        text = draft_text or ""
        if not text.strip():
            self.clear_draft(project_id)
            return

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO drafts(project_id, draft_text, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    draft_text = excluded.draft_text,
                    updated_at = excluded.updated_at
                """,
                (project_id, text, self._now()),
            )

    def clear_draft(self, project_id: int) -> None:
        self.db.execute_non_query(
            """
            DELETE FROM drafts
            WHERE project_id = ?
            """,
            (project_id,),
        )

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")
