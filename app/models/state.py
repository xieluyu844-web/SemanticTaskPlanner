from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AppState:
    current_project_id: int | None = None
    current_project_name: str = ""
    current_project_scenario: str = ""
    current_project_description: str = ""
    current_project_status: str = "active"
    latest_task_id: int | None = None
    latest_task_text: str = ""
    latest_plan_id: int | None = None
    latest_export_path: str = ""
    latest_export_format: str = ""
    parsed_result: dict = field(default_factory=dict)
    plan_result: dict = field(default_factory=dict)
    rule_config: dict = field(default_factory=dict)
