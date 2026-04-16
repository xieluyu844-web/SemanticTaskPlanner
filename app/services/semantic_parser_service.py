from __future__ import annotations

import json
import logging
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config import settings
from app.db.database import Database
from app.utils.field_text_mapper import build_value_texts

logger = logging.getLogger(__name__)


class SemanticParserService:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.config_path = settings.SEMANTIC_RULES_PATH
        self.config = self._load_config(self.config_path)

    def reload_config(self) -> None:
        self.config = self._load_config(self.config_path)

    def get_example_tasks(self) -> list[str]:
        tasks = self.config.get("example_tasks", [])
        return [str(item).strip() for item in tasks if str(item).strip()]

    def get_keyword_dictionary(self) -> dict:
        return {
            "task_type_rules": self.config.get("task_type_rules", []),
            "target_dictionary": self.config.get("target_dictionary", {}),
            "attribute_dictionary": self.config.get("attribute_dictionary", {}),
            "priority_rules": self.config.get("priority_rules", {}),
            "constraint_keywords": self.config.get("constraint_keywords", []),
            "constraint_patterns": self.config.get("constraint_patterns", []),
            "location_patterns": self.config.get("location_patterns", []),
            "return_condition_patterns": self.config.get("return_condition_patterns", []),
            "default_return_condition": self.config.get("default_return_condition", ""),
        }

    def validate_keyword_dictionary(self, keyword_dict: dict) -> dict:
        if not isinstance(keyword_dict, dict):
            raise ValueError("关键词词典必须是 JSON 对象。")

        expected_types: dict[str, type | tuple[type, ...]] = {
            "task_type_rules": list,
            "target_dictionary": dict,
            "attribute_dictionary": dict,
            "priority_rules": dict,
            "constraint_keywords": list,
            "constraint_patterns": list,
            "location_patterns": list,
            "return_condition_patterns": list,
            "default_return_condition": str,
        }
        cleaned: dict = {}
        for key, expected in expected_types.items():
            if key not in keyword_dict:
                continue
            value = keyword_dict[key]
            if not isinstance(value, expected):
                expected_name = (
                    ", ".join(tp.__name__ for tp in expected)
                    if isinstance(expected, tuple)
                    else expected.__name__
                )
                raise ValueError(f"{key} 字段类型错误，应为 {expected_name}。")
            cleaned[key] = value
        return cleaned

    def update_keyword_dictionary(self, keyword_dict: dict) -> None:
        cleaned = self.validate_keyword_dictionary(keyword_dict)
        allowed = {
            "task_type_rules",
            "target_dictionary",
            "attribute_dictionary",
            "priority_rules",
            "constraint_keywords",
            "constraint_patterns",
            "location_patterns",
            "return_condition_patterns",
            "default_return_condition",
        }
        new_config = dict(self.config)
        for key in allowed:
            if key in cleaned:
                new_config[key] = cleaned[key]
        self._save_config(new_config)
        self.config = self._load_config(self.config_path)

    def get_default_templates(self) -> list[str]:
        return self.get_example_tasks()

    def validate_templates(self, templates: list[str]) -> list[str]:
        if not isinstance(templates, list):
            raise ValueError("任务模板必须是字符串数组。")
        cleaned = [str(item).strip() for item in templates if str(item).strip()]
        return cleaned

    def update_default_templates(self, templates: list[str]) -> None:
        cleaned = self.validate_templates(templates)
        new_config = dict(self.config)
        new_config["example_tasks"] = cleaned
        self._save_config(new_config)
        self.config = self._load_config(self.config_path)

    def parse_task(self, raw_text: str) -> dict:
        text = re.sub(r"\s+", " ", raw_text.strip())
        task_type = self._extract_task_type(text)
        target = self._extract_target(text)
        attributes = self._extract_attributes(text)
        location = self._extract_location(text)
        priority = self._extract_priority(text, attributes)
        constraints = self._extract_constraints(text)
        return_condition = self._extract_return_condition(text)

        missing_items = []
        if not target:
            missing_items.append("目标未明确")
        if not location:
            missing_items.append("位置未明确")
        if not constraints:
            missing_items.append("约束条件未明确")

        result = {
            "task_type": task_type,
            "target": target or "",
            "attributes": "；".join(attributes),
            "location": location or "",
            "priority": priority,
            "constraints": "；".join(constraints),
            "return_condition": return_condition,
            "missing_items": "；".join(missing_items),
        }
        result["value_text"] = build_value_texts(result)
        return result

    def save_parse_result(
        self,
        task_id: int,
        result: dict,
        *,
        conn: sqlite3.Connection | None = None,
    ) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        raw_json = json.dumps(result, ensure_ascii=False)
        sql = """
        INSERT INTO parse_results(
            task_id, task_type, target, attributes, location, priority, constraints, return_condition,
            target_object, location_desc, priority_condition, risk_area, missing_items,
            raw_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            task_id,
            result.get("task_type", ""),
            result.get("target", ""),
            result.get("attributes", ""),
            result.get("location", ""),
            result.get("priority", ""),
            result.get("constraints", ""),
            result.get("return_condition", ""),
            result.get("target", ""),
            result.get("location", ""),
            result.get("priority", ""),
            result.get("constraints", ""),
            result.get("missing_items", ""),
            raw_json,
            now,
        )
        if conn is not None:
            cur = conn.execute(sql, params)
            return int(cur.lastrowid)
        return self.db.execute(sql, params)

    def _extract_task_type(self, text: str) -> str:
        rules = self.config.get("task_type_rules", [])
        best_type = "未识别"
        best_score = -1
        for rule in rules:
            task_type = str(rule.get("task_type", "未识别"))
            score = 0
            for kw in rule.get("keywords", []):
                if kw and kw in text:
                    score += 2
            for tmpl in rule.get("templates", []):
                if tmpl and re.search(tmpl, text):
                    score += 3
            if score > best_score:
                best_score = score
                best_type = task_type
        return best_type if best_score > 0 else "未识别"

    def _extract_target(self, text: str) -> str:
        dictionary: dict = self.config.get("target_dictionary", {})
        hits: list[str] = []
        for canonical, aliases in dictionary.items():
            if any(alias and alias in text for alias in aliases):
                hits.append(str(canonical))

        if not hits:
            m = re.search(r"(?:搜索|搜救|查找|定位|巡检|观察|监测|侦察)([^，。；,;]{1,18})", text)
            if m:
                candidate = m.group(1).strip(" 的目标")
                if candidate:
                    hits.append(candidate)
        return "、".join(dict.fromkeys(hits))

    def _extract_attributes(self, text: str) -> list[str]:
        result: list[str] = []
        attr_dict = self.config.get("attribute_dictionary", {})
        for group_name, group_values in attr_dict.items():
            for attr_name, aliases in group_values.items():
                if any(alias and alias in text for alias in aliases):
                    result.append(f"{group_name}:{attr_name}")
        return list(dict.fromkeys(result))

    def _extract_location(self, text: str) -> str:
        for pattern in self.config.get("location_patterns", []):
            m = re.search(pattern, text)
            if m:
                return m.group(1).strip()
        fallback = re.search(r"([A-Za-z0-9一-龥]{2,20})(?:区域|片区|地带|线路|场地)", text)
        if fallback:
            return fallback.group(1).strip()
        return ""

    def _extract_priority(self, text: str, attributes: list[str]) -> str:
        score = {"高": 0, "中": 0, "低": 0}
        for level, keywords in self.config.get("priority_rules", {}).items():
            for kw in keywords:
                if kw and kw in text:
                    score[str(level)] = score.get(str(level), 0) + 1
        if any("紧急程度:紧急" == item for item in attributes):
            score["高"] += 2
        if score["高"] == score["中"] == score["低"] == 0:
            return "中"
        return max(score, key=score.get)

    def _extract_constraints(self, text: str) -> list[str]:
        hits: list[str] = []
        for kw in self.config.get("constraint_keywords", []):
            if kw and kw in text:
                hits.append(str(kw))
        for pattern in self.config.get("constraint_patterns", []):
            matches = re.findall(pattern, text)
            for m in matches:
                val = str(m).strip()
                if val:
                    hits.append(val)
        return list(dict.fromkeys(hits))

    def _extract_return_condition(self, text: str) -> str:
        for pattern in self.config.get("return_condition_patterns", []):
            m = re.search(pattern, text)
            if m:
                return m.group(1).strip()
        return str(self.config.get("default_return_condition", "电量不足或通信异常时返航"))

    def _load_config(self, file_path: Path) -> dict:
        default = self._default_config()
        if not file_path.exists():
            logger.warning("语义规则文件不存在，已创建默认配置: %s", file_path)
            self._save_config(default)
            return default

        try:
            raw = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.exception("语义规则文件读取失败，使用默认配置: %s", exc)
            return default

        if not isinstance(raw, dict):
            logger.warning("语义规则配置根节点非对象，使用默认配置。")
            return default
        return self._normalize_config(raw)

    def _save_config(self, data: dict) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        normalized = self._normalize_config(data)
        tmp_path = self.config_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp_path.replace(self.config_path)

    def _normalize_config(self, raw: dict) -> dict:
        default = self._default_config()
        normalized = dict(default)
        type_map = {
            "task_type_rules": list,
            "target_dictionary": dict,
            "attribute_dictionary": dict,
            "location_patterns": list,
            "priority_rules": dict,
            "constraint_keywords": list,
            "constraint_patterns": list,
            "return_condition_patterns": list,
            "default_return_condition": str,
            "example_tasks": list,
        }
        for key, expected_type in type_map.items():
            value = raw.get(key, default[key])
            normalized[key] = value if isinstance(value, expected_type) else default[key]
        return normalized

    def _default_config(self) -> dict:
        return {
            "task_type_rules": [],
            "target_dictionary": {},
            "attribute_dictionary": {},
            "location_patterns": [],
            "priority_rules": {},
            "constraint_keywords": [],
            "constraint_patterns": [],
            "return_condition_patterns": [],
            "default_return_condition": "电量不足或通信异常时返航",
            "example_tasks": [],
        }
