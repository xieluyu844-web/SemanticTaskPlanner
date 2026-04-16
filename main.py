from __future__ import annotations
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from app.config import settings
from app.db.database import Database
from app.services.batch_import_service import BatchImportService
from app.services.draft_service import DraftService
from app.services.planner_service import PlannerService
from app.services.project_service import ProjectService
from app.services.rule_payload_service import RulePayloadService
from app.services.rule_version_service import RuleVersionService
from app.services.semantic_parser_service import SemanticParserService
from app.services.task_service import TaskService
from app.services.workflow_service import WorkflowService
from app.ui.main_window import MainWindow
from app.utils.logger import setup_logging


def build_services(database: Database) -> dict:
    task_service = TaskService(database)
    semantic_parser_service = SemanticParserService(database)
    planner_service = PlannerService(database)
    return {
        "project_service": ProjectService(database),
        "task_service": task_service,
        "semantic_parser_service": semantic_parser_service,
        "planner_service": planner_service,
        "draft_service": DraftService(database),
        "rule_version_service": RuleVersionService(database),
        "rule_payload_service": RulePayloadService(),
        "workflow_service": WorkflowService(database, task_service, semantic_parser_service, planner_service),
        "batch_import_service": BatchImportService(database, task_service, semantic_parser_service),
    }


def load_academic_theme(app: QApplication) -> None:
    theme_path = Path(settings.BASE_DIR) / "app" / "ui" / "themes" / "academic_simple.qss"
    if not theme_path.exists():
        return
    try:
        app.setStyleSheet(theme_path.read_text(encoding="utf-8"))
    except Exception:
        # Keep startup robust even when theme file is unavailable or malformed.
        pass


def main() -> int:
    settings.ensure_runtime_dirs()
    setup_logging()

    database = Database(settings.get_db_path())
    database.initialize()
    services = build_services(database)

    app = QApplication(sys.argv)
    app.setApplicationName(settings.APP_NAME)
    app.setApplicationVersion(settings.APP_VERSION)
    load_academic_theme(app)

    window = MainWindow(services)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
