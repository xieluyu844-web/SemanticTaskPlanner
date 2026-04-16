from __future__ import annotations

import unittest
from pathlib import Path
import shutil
from uuid import uuid4

from tests.test_support import build_test_services


class SemanticParserServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = Path("tests_runtime") / f"parser_{uuid4().hex}"
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.services = build_test_services(self.tmp_dir)

    def tearDown(self) -> None:
        self.services["restore"]()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_parse_task_extracts_core_fields(self) -> None:
        parser = self.services["parser_service"]
        result = parser.parse_task("请在A区域搜索失联人员，避开烟雾区，电量低于30%时返航。")
        self.assertIn("task_type", result)
        self.assertIn("target", result)
        self.assertIn("constraints", result)
        self.assertIn("return_condition", result)
        self.assertTrue(result["task_type"])
        self.assertIn("失联人员", result["target"])
        self.assertIn("避开烟雾区", result["constraints"])
        self.assertIn("电量低于30%", result["return_condition"])

    def test_validate_keyword_dictionary_rejects_invalid_type(self) -> None:
        parser = self.services["parser_service"]
        with self.assertRaises(ValueError):
            parser.validate_keyword_dictionary({"target_dictionary": []})


if __name__ == "__main__":
    unittest.main()
