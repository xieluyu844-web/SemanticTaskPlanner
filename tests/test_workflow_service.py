from __future__ import annotations

import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from tests.test_support import build_test_services


class WorkflowServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = Path("tests_runtime") / f"workflow_{uuid4().hex}"
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.services = build_test_services(self.tmp_dir)

    def tearDown(self) -> None:
        self.services["restore"]()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_save_task_and_parse_writes_both_records(self) -> None:
        workflow = self.services["workflow_service"]
        db = self.services["db"]
        result = workflow.save_task_and_parse(1, "请在A区域搜索失联人员，避开烟雾区，电量低于30%时返航。")
        self.assertTrue(result["task_id"] > 0)
        task_count = db.fetch_one("SELECT COUNT(*) AS c FROM tasks")["c"]
        parse_count = db.fetch_one("SELECT COUNT(*) AS c FROM parse_results")["c"]
        self.assertEqual(task_count, 1)
        self.assertEqual(parse_count, 1)

    def test_save_task_and_parse_rolls_back_on_failure(self) -> None:
        workflow = self.services["workflow_service"]
        parser = self.services["parser_service"]
        db = self.services["db"]

        original = parser.save_parse_result

        def fail(*args, **kwargs):
            raise RuntimeError("parse save failed")

        parser.save_parse_result = fail
        with self.assertRaises(RuntimeError):
            workflow.save_task_and_parse(1, "请在A区域搜索失联人员。")
        parser.save_parse_result = original

        task_count = db.fetch_one("SELECT COUNT(*) AS c FROM tasks")["c"]
        parse_count = db.fetch_one("SELECT COUNT(*) AS c FROM parse_results")["c"]
        self.assertEqual(task_count, 0)
        self.assertEqual(parse_count, 0)

    def test_generate_and_save_plan_writes_plan(self) -> None:
        workflow = self.services["workflow_service"]
        db = self.services["db"]
        workflow.save_task_and_parse(1, "请在A区域搜索失联人员，避开烟雾区，电量低于30%时返航。")
        parsed = db.fetch_one("SELECT raw_json FROM parse_results")["raw_json"]
        import json

        parsed_obj = json.loads(parsed)
        result = workflow.generate_and_save_plan(1, parsed_obj, {"risk_rules": "避开烟雾区"})
        self.assertTrue(result["plan_id"] > 0)
        plan_count = db.fetch_one("SELECT COUNT(*) AS c FROM plans")["c"]
        self.assertEqual(plan_count, 1)


if __name__ == "__main__":
    unittest.main()
