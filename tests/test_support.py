from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import settings
from app.db.database import Database
from app.services.planner_service import PlannerService
from app.services.semantic_parser_service import SemanticParserService
from app.services.task_service import TaskService
from app.services.workflow_service import WorkflowService


def write_test_rules(path: Path) -> None:
    data = {
        "task_type_rules": [
            {"task_type": "搜救", "keywords": ["搜救", "搜索"], "templates": ["(搜救|搜索).+"]},
            {"task_type": "巡检", "keywords": ["巡检"], "templates": ["(巡检).+"]},
        ],
        "target_dictionary": {"失联人员": ["失联人员", "被困人员"]},
        "attribute_dictionary": {"紧急程度": {"紧急": ["紧急", "立即"]}},
        "location_patterns": ["(?:在|于)([^，。；,;]{2,24}?)(?:区域|地点|执行)"],
        "priority_rules": {"高": ["紧急"], "中": ["尽快"], "低": ["延后"]},
        "constraint_keywords": ["避开烟雾区"],
        "constraint_patterns": ["(避开[^，。；,;]{2,24})"],
        "return_condition_patterns": ["(电量低于\\d{1,2}%[^，。；,;]*)"],
        "default_return_condition": "电量低于30%时返航",
        "example_tasks": ["请在A区域搜索失联人员，避开烟雾区，电量低于30%时返航。"],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def build_test_services(tmp_dir: Path) -> dict[str, Any]:
    db_path = tmp_dir / "test.db"
    rules_path = tmp_dir / "semantic_rules.json"
    write_test_rules(rules_path)

    old_rules_path = settings.SEMANTIC_RULES_PATH
    settings.SEMANTIC_RULES_PATH = rules_path
    try:
        db = Database(db_path)
        db.initialize()
        task_service = TaskService(db)
        parser_service = SemanticParserService(db)
        planner_service = PlannerService(db)
        workflow_service = WorkflowService(db, task_service, parser_service, planner_service)
        return {
            "db": db,
            "task_service": task_service,
            "parser_service": parser_service,
            "planner_service": planner_service,
            "workflow_service": workflow_service,
            "restore": lambda: _restore_rules_path(old_rules_path),
        }
    except Exception:
        settings.SEMANTIC_RULES_PATH = old_rules_path
        raise


def _restore_rules_path(old_path: Path) -> None:
    settings.SEMANTIC_RULES_PATH = old_path
