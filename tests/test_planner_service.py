from __future__ import annotations

import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from tests.test_support import build_test_services


class PlannerServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = Path("tests_runtime") / f"planner_{uuid4().hex}"
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.services = build_test_services(self.tmp_dir)

    def tearDown(self) -> None:
        self.services["restore"]()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_generate_plan_has_required_sections(self) -> None:
        planner = self.services["planner_service"]
        parsed = {
            "task_type": "搜救",
            "target": "失联人员",
            "location": "A区域",
            "priority": "高",
            "constraints": "避开烟雾区",
            "return_condition": "电量低于30%时返航",
        }
        plan = planner.generate_plan(parsed, {"risk_rules": "避开烟雾区"})
        self.assertIn("summary", plan)
        self.assertIn("steps", plan)
        self.assertIn("risk_tips", plan)
        self.assertTrue(plan["steps"])
        self.assertTrue(plan["risk_tips"])


if __name__ == "__main__":
    unittest.main()
