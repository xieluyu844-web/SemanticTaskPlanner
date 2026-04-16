from __future__ import annotations

import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from app.services.batch_import_service import BatchImportService
from tests.test_support import build_test_services


class BatchImportServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = Path("tests_runtime") / f"batch_{uuid4().hex}"
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.services = build_test_services(self.tmp_dir)

    def tearDown(self) -> None:
        self.services["restore"]()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_import_row_rollback_when_parse_save_fails(self) -> None:
        db = self.services["db"]
        task_service = self.services["task_service"]
        parser_service = self.services["parser_service"]
        batch_service = BatchImportService(db, task_service, parser_service)

        csv_path = self.tmp_dir / "tasks.csv"
        csv_path.write_text("task_text\n请在A区域搜索失联人员\n", encoding="utf-8")

        original = parser_service.save_parse_result

        def fail(*args, **kwargs):
            raise RuntimeError("parse save failed")

        parser_service.save_parse_result = fail
        try:
            result = batch_service.import_csv(1, csv_path)
        finally:
            parser_service.save_parse_result = original

        self.assertEqual(result["success_count"], 0)
        self.assertEqual(result["failed_count"], 1)
        self.assertEqual(db.fetch_one("SELECT COUNT(*) AS c FROM tasks")["c"], 0)
        self.assertEqual(db.fetch_one("SELECT COUNT(*) AS c FROM parse_results")["c"], 0)


if __name__ == "__main__":
    unittest.main()
