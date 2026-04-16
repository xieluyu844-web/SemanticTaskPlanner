from __future__ import annotations

from app.db.database import Database
from app.services.planner_service import PlannerService
from app.services.semantic_parser_service import SemanticParserService
from app.services.task_service import TaskService


class WorkflowService:
    def __init__(
        self,
        db: Database,
        task_service: TaskService,
        semantic_parser_service: SemanticParserService,
        planner_service: PlannerService,
    ) -> None:
        self.db = db
        self.task_service = task_service
        self.semantic_parser_service = semantic_parser_service
        self.planner_service = planner_service

    def save_task_and_parse(self, project_id: int, raw_text: str, template_name: str = "") -> dict:
        parsed = self.semantic_parser_service.parse_task(raw_text)
        with self.db.transaction() as conn:
            task_id = self.task_service.create_task(project_id, raw_text, template_name, conn=conn)
            self.semantic_parser_service.save_parse_result(task_id, parsed, conn=conn)
        return {"task_id": task_id, "parsed": parsed}

    def generate_and_save_plan(self, task_id: int | None, parsed_result: dict, rule_config: dict) -> dict:
        plan = self.planner_service.generate_plan(parsed_result, rule_config)
        if not task_id:
            return {"plan": plan, "plan_id": None}

        with self.db.transaction() as conn:
            plan_id = self.planner_service.save_plan(task_id, plan, conn=conn)
        return {"plan": plan, "plan_id": plan_id}
