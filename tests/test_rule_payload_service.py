from __future__ import annotations

import unittest

from app.services.rule_payload_service import RulePayloadService


class RulePayloadServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.service = RulePayloadService()

    def test_parse_keyword_dict_accepts_empty(self) -> None:
        parsed = self.service.parse_keyword_dict("")
        self.assertEqual(parsed, {})

    def test_parse_keyword_dict_rejects_non_object(self) -> None:
        with self.assertRaises(ValueError):
            self.service.parse_keyword_dict("[]")

    def test_parse_templates_accepts_empty(self) -> None:
        parsed = self.service.parse_templates("")
        self.assertEqual(parsed, [])

    def test_parse_templates_rejects_non_string_items(self) -> None:
        with self.assertRaises(ValueError):
            self.service.parse_templates('["ok", 1]')


if __name__ == "__main__":
    unittest.main()
