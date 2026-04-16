from __future__ import annotations

from datetime import datetime

from app.db.database import Database


class ProjectService:
    STATUS_ACTIVE = "active"
    STATUS_ARCHIVED = "archived"
    STATUS_DELETED = "deleted"
    SETTING_KEYS = ("priority_rules", "risk_rules", "return_conditions", "export_path")

    PROJECT_SELECT_SQL = """
    SELECT id, name, scenario, description, status, archived_at, deleted_at, created_at, updated_at
    FROM projects
    """

    def __init__(self, db: Database) -> None:
        self.db = db

    def create_project(self, name: str, scenario: str, description: str) -> int:
        now = self._now()
        sql = """
        INSERT INTO projects(name, scenario, description, status, archived_at, deleted_at, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        return self.db.execute(
            sql,
            (name, scenario, description, self.STATUS_ACTIVE, "", "", now, now),
        )

    def get_project(self, project_id: int, include_deleted: bool = True) -> dict | None:
        sql = f"{self.PROJECT_SELECT_SQL} WHERE id = ?"
        params: tuple = (project_id,)
        if not include_deleted:
            sql += " AND status <> ?"
            params = (project_id, self.STATUS_DELETED)

        row = self.db.fetch_one(sql, params)
        return dict(row) if row else None

    def open_project(self, project_id: int) -> dict | None:
        return self.get_project(project_id, include_deleted=False)

    def update_project(self, project_id: int, name: str, scenario: str, description: str) -> bool:
        now = self._now()
        sql = """
        UPDATE projects
        SET name = ?, scenario = ?, description = ?, updated_at = ?
        WHERE id = ? AND status <> ?
        """
        return self.db.execute_non_query(sql, (name, scenario, description, now, project_id, self.STATUS_DELETED)) > 0

    def list_projects(self, limit: int = 20, statuses: tuple[str, ...] = (STATUS_ACTIVE,)) -> list[dict]:
        if not statuses:
            rows = self.db.fetch_all(
                f"{self.PROJECT_SELECT_SQL} ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in rows]

        placeholders = ", ".join(["?"] * len(statuses))
        sql = f"""
        {self.PROJECT_SELECT_SQL}
        WHERE status IN ({placeholders})
        ORDER BY id DESC
        LIMIT ?
        """
        rows = self.db.fetch_all(sql, (*statuses, limit))
        return [dict(row) for row in rows]

    def save_project(self, project_id: int, name: str, scenario: str, description: str) -> bool:
        return self.update_project(project_id, name, scenario, description)

    def archive_project(self, project_id: int) -> bool:
        now = self._now()
        return self.db.execute_non_query(
            """
            UPDATE projects
            SET status = ?, archived_at = ?, deleted_at = '', updated_at = ?
            WHERE id = ? AND status <> ?
            """,
            (self.STATUS_ARCHIVED, now, now, project_id, self.STATUS_DELETED),
        ) > 0

    def soft_delete_project(self, project_id: int) -> bool:
        now = self._now()
        return self.db.execute_non_query(
            """
            UPDATE projects
            SET status = ?, deleted_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (self.STATUS_DELETED, now, now, project_id),
        ) > 0

    def restore_project(self, project_id: int) -> bool:
        now = self._now()
        return self.db.execute_non_query(
            """
            UPDATE projects
            SET status = ?, archived_at = '', deleted_at = '', updated_at = ?
            WHERE id = ?
            """,
            (self.STATUS_ACTIVE, now, project_id),
        ) > 0

    def save_as_project(
        self,
        source_project_id: int,
        name: str,
        scenario: str,
        description: str,
    ) -> int:
        source_project = self.get_project(source_project_id)
        if not source_project:
            raise ValueError("源项目不存在，无法另存为。")

        now = self._now()
        with self.db.transaction() as conn:
            insert_project = conn.execute(
                """
                INSERT INTO projects(name, scenario, description, status, archived_at, deleted_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name or source_project["name"],
                    scenario if scenario is not None else source_project["scenario"],
                    description if description is not None else source_project["description"],
                    self.STATUS_ACTIVE,
                    "",
                    "",
                    now,
                    now,
                ),
            )
            new_project_id = int(insert_project.lastrowid)

            task_id_map = self._copy_tasks(conn, source_project_id, new_project_id)
            self._copy_parse_results(conn, task_id_map)
            self._copy_plans(conn, task_id_map)
            self._copy_settings(conn, source_project_id, new_project_id)

        return new_project_id

    def save_project_settings(self, project_id: int, settings_dict: dict) -> None:
        now = self._now()
        with self.db.transaction() as conn:
            for key in self.SETTING_KEYS:
                if key not in settings_dict:
                    continue
                conn.execute(
                    """
                    INSERT INTO settings(project_id, setting_key, setting_value, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(project_id, setting_key) DO UPDATE SET
                        setting_value = excluded.setting_value,
                        updated_at = excluded.updated_at
                    """,
                    (project_id, key, str(settings_dict.get(key, "")), now),
                )

    def get_project_settings(self, project_id: int) -> dict:
        rows = self.db.fetch_all(
            """
            SELECT setting_key, setting_value
            FROM settings
            WHERE project_id = ?
            """,
            (project_id,),
        )
        settings_data = {row["setting_key"]: row["setting_value"] for row in rows}
        if settings_data:
            return settings_data

        legacy_rules = self._read_legacy_rules(project_id)
        if legacy_rules:
            self.save_project_settings(project_id, legacy_rules)
        return legacy_rules

    def save_rule_config(self, project_id: int, rules: dict) -> None:
        self.save_project_settings(project_id, rules)

    def get_rule_config(self, project_id: int) -> dict:
        return self.get_project_settings(project_id)

    def record_export(self, project_id: int, plan_id: int, file_path: str) -> int:
        now = self._now()
        return self.db.execute(
            """
            INSERT INTO exports(project_id, plan_id, file_path, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (project_id, plan_id, file_path, now),
        )

    def list_recent_exports(self, project_id: int, limit: int = 10) -> list[dict]:
        rows = self.db.fetch_all(
            """
            SELECT e.id, e.file_path, e.created_at
            FROM exports e
            WHERE e.project_id = ?
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (project_id, limit),
        )
        return [dict(row) for row in rows]

    def _copy_tasks(self, conn, source_project_id: int, new_project_id: int) -> dict[int, int]:
        task_id_map: dict[int, int] = {}
        task_rows = conn.execute(
            """
            SELECT id, raw_text, template_name, created_at
            FROM tasks
            WHERE project_id = ?
            ORDER BY id ASC
            """,
            (source_project_id,),
        ).fetchall()

        for src_task in task_rows:
            insert_task = conn.execute(
                """
                INSERT INTO tasks(project_id, raw_text, template_name, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (new_project_id, src_task["raw_text"], src_task["template_name"], src_task["created_at"]),
            )
            task_id_map[int(src_task["id"])] = int(insert_task.lastrowid)
        return task_id_map

    def _copy_parse_results(self, conn, task_id_map: dict[int, int]) -> None:
        parse_cols = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(parse_results)").fetchall()
            if row["name"] != "id"
        ]
        if not parse_cols:
            return

        parse_select = ", ".join(parse_cols)
        placeholders = ", ".join(["?"] * len(parse_cols))
        task_col_index = parse_cols.index("task_id") if "task_id" in parse_cols else -1

        for old_task_id, new_task_id in task_id_map.items():
            rows = conn.execute(
                f"""
                SELECT {parse_select}
                FROM parse_results
                WHERE task_id = ?
                ORDER BY id ASC
                """,
                (old_task_id,),
            ).fetchall()
            for row in rows:
                values = [row[col] for col in parse_cols]
                if task_col_index >= 0:
                    values[task_col_index] = new_task_id
                conn.execute(
                    f"INSERT INTO parse_results({parse_select}) VALUES ({placeholders})",
                    values,
                )

    def _copy_plans(self, conn, task_id_map: dict[int, int]) -> None:
        for old_task_id, new_task_id in task_id_map.items():
            rows = conn.execute(
                """
                SELECT summary, steps_json, risk_tips_json, replan_suggestion, created_at
                FROM plans
                WHERE task_id = ?
                ORDER BY id ASC
                """,
                (old_task_id,),
            ).fetchall()
            for row in rows:
                conn.execute(
                    """
                    INSERT INTO plans(task_id, summary, steps_json, risk_tips_json, replan_suggestion, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_task_id,
                        row["summary"],
                        row["steps_json"],
                        row["risk_tips_json"],
                        row["replan_suggestion"],
                        row["created_at"],
                    ),
                )

    def _copy_settings(self, conn, source_project_id: int, new_project_id: int) -> None:
        settings_rows = conn.execute(
            """
            SELECT setting_key, setting_value, updated_at
            FROM settings
            WHERE project_id = ?
            """,
            (source_project_id,),
        ).fetchall()
        for item in settings_rows:
            conn.execute(
                """
                INSERT INTO settings(project_id, setting_key, setting_value, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (new_project_id, item["setting_key"], item["setting_value"], item["updated_at"]),
            )

    def _read_legacy_rules(self, project_id: int) -> dict:
        try:
            row = self.db.fetch_one(
                """
                SELECT priority_rules, risk_rules, return_conditions, export_path
                FROM rules
                WHERE project_id = ?
                """,
                (project_id,),
            )
        except Exception:
            return {}
        return dict(row) if row else {}

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")
