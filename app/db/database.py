from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable

from app.db.schema import SCHEMA_SQL


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def connect(self) -> sqlite3.Connection:
        return self._connect()

    @contextmanager
    def transaction(self):
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            self._migrate_projects(conn)
            self._migrate_parse_results(conn)
            conn.commit()

    def execute(self, sql: str, params: Iterable = ()) -> int:
        with self._connect() as conn:
            cur = conn.execute(sql, tuple(params))
            conn.commit()
            return int(cur.lastrowid)

    def execute_non_query(self, sql: str, params: Iterable = ()) -> int:
        with self._connect() as conn:
            cur = conn.execute(sql, tuple(params))
            conn.commit()
            return int(cur.rowcount)

    def fetch_one(self, sql: str, params: Iterable = ()) -> sqlite3.Row | None:
        with self._connect() as conn:
            cur = conn.execute(sql, tuple(params))
            return cur.fetchone()

    def fetch_all(self, sql: str, params: Iterable = ()) -> list[sqlite3.Row]:
        with self._connect() as conn:
            cur = conn.execute(sql, tuple(params))
            return cur.fetchall()

    def _migrate_parse_results(self, conn: sqlite3.Connection) -> None:
        existing = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(parse_results)").fetchall()
        }
        required: dict[str, str] = {
            "target": "TEXT DEFAULT ''",
            "attributes": "TEXT DEFAULT ''",
            "location": "TEXT DEFAULT ''",
            "priority": "TEXT DEFAULT ''",
            "constraints": "TEXT DEFAULT ''",
            "return_condition": "TEXT DEFAULT ''",
            "target_object": "TEXT DEFAULT ''",
            "location_desc": "TEXT DEFAULT ''",
            "time_requirement": "TEXT DEFAULT ''",
            "risk_area": "TEXT DEFAULT ''",
            "priority_condition": "TEXT DEFAULT ''",
            "missing_items": "TEXT DEFAULT ''",
        }
        for column, ddl in required.items():
            if column in existing:
                continue
            conn.execute(f"ALTER TABLE parse_results ADD COLUMN {column} {ddl}")

    def _migrate_projects(self, conn: sqlite3.Connection) -> None:
        existing = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(projects)").fetchall()
        }
        required: dict[str, str] = {
            "status": "TEXT NOT NULL DEFAULT 'active'",
            "archived_at": "TEXT DEFAULT ''",
            "deleted_at": "TEXT DEFAULT ''",
        }
        for column, ddl in required.items():
            if column in existing:
                continue
            conn.execute(f"ALTER TABLE projects ADD COLUMN {column} {ddl}")
