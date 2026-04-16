from __future__ import annotations

import json


class RulePayloadService:
    def parse_keyword_dict(self, raw_text: str) -> dict:
        payload = self._parse_json(raw_text, "{}")
        if not isinstance(payload, dict):
            raise ValueError("鍏抽敭璇嶈瘝鍏稿繀椤绘槸 JSON 瀵硅薄銆?")
        return payload

    def parse_templates(self, raw_text: str) -> list[str]:
        payload = self._parse_json(raw_text, "[]")
        if not isinstance(payload, list):
            raise ValueError("浠诲姟妯℃澘蹇呴』鏄瓧绗︿覆鏁扮粍銆?")
        if not all(isinstance(item, str) for item in payload):
            raise ValueError("浠诲姟妯℃澘蹇呴』鏄瓧绗︿覆鏁扮粍銆?")
        return payload

    @staticmethod
    def _parse_json(raw_text: str, fallback_text: str):
        text = (raw_text or "").strip()
        if not text:
            text = fallback_text
        return json.loads(text)
