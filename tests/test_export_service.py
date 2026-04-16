from __future__ import annotations

import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from tests.test_support import build_test_services


class ExportServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = Path("tests_runtime") / f"export_{uuid4().hex}"
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.services = build_test_services(self.tmp_dir)
        self.report_dir = self.tmp_dir / "reports"
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.services["restore"]()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_export_json_and_txt(self) -> None:
        planner = self.services["planner_service"]
        parsed = {"task_type": "搜救", "target": "失联人员", "value_text": {"task_type": "搜救任务"}}
        plan = {"summary": "测试摘要", "steps": ["step1"], "risk_tips": ["risk1"]}

        json_path = planner.export_json_result("测试项目", "任务文本", parsed, plan, self.report_dir)
        txt_path = planner.export_txt_report("测试项目", "任务文本", parsed, plan, self.report_dir)

        self.assertTrue(json_path.exists())
        self.assertTrue(txt_path.exists())
        self.assertIn("测试项目", txt_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
