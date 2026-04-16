from __future__ import annotations

from pathlib import Path
from typing import Callable, Literal, TypeVar

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QWidget,
)

from app.config import settings
from app.models.state import AppState
from app.services.project_service import ProjectService
from app.ui.pages.generate_page import GeneratePage
from app.ui.pages.home_page import HomePage
from app.ui.pages.parse_result_page import ParseResultPage
from app.ui.pages.result_page import ResultPage
from app.ui.pages.rule_config_page import RuleConfigPage
from app.ui.pages.system_settings_page import SystemSettingsPage
from app.ui.pages.task_input_page import TaskInputPage
from app.utils.user_friendly_error import format_error
from app.utils.validators import validate_task_input

T = TypeVar("T")


class MainWindow(QMainWindow):
    PAGE_HOME = 0
    PAGE_TASK_INPUT = 1
    PAGE_PARSE_RESULT = 2
    PAGE_RULE_CONFIG = 3
    PAGE_GENERATE = 4
    PAGE_RESULT = 5
    PAGE_SYSTEM_SETTINGS = 6

    def __init__(self, services: dict) -> None:
        super().__init__()
        self.setObjectName("mainWindow")
        self.project_service = services["project_service"]
        self.task_service = services["task_service"]
        self.semantic_parser_service = services["semantic_parser_service"]
        self.planner_service = services["planner_service"]
        self.draft_service = services["draft_service"]
        self.rule_version_service = services["rule_version_service"]
        self.rule_payload_service = services["rule_payload_service"]
        self.workflow_service = services["workflow_service"]
        self.batch_import_service = services["batch_import_service"]
        self.state = AppState()

        self.setWindowTitle(f"{settings.APP_NAME} v{settings.APP_VERSION}")
        self.resize(1260, 780)
        self._build_ui()
        self._bind_signals()
        self._load_config_pages()
        self.task_page.set_example_tasks(self.semantic_parser_service.get_example_tasks())
        self._refresh_recent_projects()
        self.statusBar().showMessage("就绪")

    def _build_ui(self) -> None:
        root = QWidget(self)
        root.setObjectName("mainRoot")
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)

        self.nav = QListWidget()
        self.nav.setObjectName("sideNav")
        self.nav.addItems(
            [
                "首页/项目",
                "任务输入",
                "解析结果",
                "规则配置",
                "一键生成",
                "结果展示",
                "系统设置",
            ]
        )
        self.nav.setFixedWidth(180)

        self.stack = QStackedWidget()
        self.stack.setObjectName("contentStack")
        self.home_page = HomePage()
        self.task_page = TaskInputPage()
        self.parse_page = ParseResultPage()
        self.rule_page = RuleConfigPage()
        self.system_page = SystemSettingsPage()
        self.generate_page = GeneratePage()
        self.result_page = ResultPage()

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.task_page)
        self.stack.addWidget(self.parse_page)
        self.stack.addWidget(self.rule_page)
        self.stack.addWidget(self.generate_page)
        self.stack.addWidget(self.result_page)
        self.stack.addWidget(self.system_page)

        layout.addWidget(self.nav)
        layout.addWidget(self.stack, 1)
        self.nav.setCurrentRow(self.PAGE_HOME)

    def _bind_signals(self) -> None:
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)

        self.home_page.create_project_requested.connect(self._on_create_project)
        self.home_page.save_project_requested.connect(self._on_save_project)
        self.home_page.save_as_project_requested.connect(self._on_save_as_project)
        self.home_page.open_recent_project_requested.connect(self._on_open_project)
        self.home_page.project_filter_changed.connect(self._on_project_filter_changed)
        self.home_page.archive_project_requested.connect(self._on_archive_project)
        self.home_page.delete_project_requested.connect(self._on_delete_project)
        self.home_page.restore_project_requested.connect(self._on_restore_project)

        self.task_page.save_task_requested.connect(self._on_save_task)
        self.task_page.draft_autosave_requested.connect(self._on_autosave_draft)
        self.task_page.batch_import_requested.connect(self._on_batch_import_tasks)
        self.task_page.open_batch_sample_requested.connect(self._on_open_batch_sample_csv)

        self.rule_page.save_rules_requested.connect(self._on_save_rules)
        self.rule_page.refresh_rule_versions_requested.connect(self._refresh_rule_versions)
        self.rule_page.restore_rule_version_requested.connect(self._on_restore_rule_version)

        self.system_page.save_settings_requested.connect(self._on_save_system_settings)
        self.generate_page.generate_requested.connect(self._on_generate_plan)
        self.result_page.export_requested.connect(self._on_export_report)

    def _refresh_recent_projects(self) -> None:
        current_filter = self.home_page.current_filter()
        statuses = {
            HomePage.FILTER_ACTIVE: (ProjectService.STATUS_ACTIVE,),
            HomePage.FILTER_ARCHIVED: (ProjectService.STATUS_ARCHIVED,),
            HomePage.FILTER_DELETED: (ProjectService.STATUS_DELETED,),
        }.get(current_filter, (ProjectService.STATUS_ACTIVE,))
        self.home_page.set_recent_projects(self.project_service.list_projects(limit=50, statuses=statuses))

    def _on_project_filter_changed(self, _: str) -> None:
        self._refresh_recent_projects()

    def _show_warning(self, title: str, message: str) -> None:
        QMessageBox.warning(self, title, message)

    def _show_info(self, title: str, message: str) -> None:
        QMessageBox.information(self, title, message)

    def _show_action_error(
        self,
        title: str,
        action: str,
        exc: Exception,
        *,
        level: Literal["warning", "critical"] = "critical",
    ) -> None:
        message = format_error(action, exc)
        if level == "warning":
            self._show_warning(title, message)
            return
        QMessageBox.critical(self, title, message)

    def _run_ui_action(
        self,
        title: str,
        action: str,
        fn: Callable[[], T],
        *,
        error_level: Literal["warning", "critical"] = "critical",
    ) -> tuple[bool, T | None]:
        try:
            return True, fn()
        except Exception as exc:
            self._show_action_error(title, action, exc, level=error_level)
            return False, None

    def _confirm_then(self, title: str, message: str, fn: Callable[[], None]) -> None:
        answer = QMessageBox.question(self, title, message)
        if answer != QMessageBox.Yes:
            return
        fn()

    def _require_current_project(self, warning_message: str, *, redirect_page: int | None = None) -> bool:
        if self.state.current_project_id:
            return True
        self._show_warning("提示", warning_message)
        if redirect_page is not None:
            self.nav.setCurrentRow(redirect_page)
        return False

    def _require_non_empty(self, value: str, warning_message: str, *, title: str = "提示") -> bool:
        if value:
            return True
        self._show_warning(title, warning_message)
        return False

    def _on_create_project(self, payload: dict) -> None:
        name = payload.get("name", "").strip()
        if not self._require_non_empty(name, "项目名称不能为空。"):
            return

        def action() -> None:
            project_id = self.project_service.create_project(
                name=name,
                scenario=payload.get("scenario", ""),
                description=payload.get("description", ""),
            )
            project = self.project_service.open_project(project_id)
            if project:
                self._activate_project(project)
            self._refresh_recent_projects()
            self.statusBar().showMessage(f"项目已创建：{name}")
            self.nav.setCurrentRow(self.PAGE_TASK_INPUT)

        self._run_ui_action("创建失败", "创建项目", action)

    def _on_open_project(self, project_id: int, project_name: str) -> None:
        def action() -> None:
            project = self.project_service.get_project(project_id, include_deleted=True)
            if not project:
                self._show_warning("提示", f"项目不存在或已删除：{project_name}")
                self._refresh_recent_projects()
                return
            self._activate_project(project)
            self.statusBar().showMessage(f"已打开项目：{project['name']}")
            self.nav.setCurrentRow(self.PAGE_TASK_INPUT)

        self._run_ui_action("打开失败", "打开项目", action)

    def _on_save_project(self, payload: dict) -> None:
        if self.state.current_project_status == ProjectService.STATUS_DELETED:
            self._show_warning("提示", "当前项目处于已删除状态，请先恢复后再保存。")
            return
        name = payload.get("name", "").strip()
        if not self._require_non_empty(name, "项目名称不能为空。"):
            return
        scenario = payload.get("scenario", "")
        description = payload.get("description", "")

        def action() -> None:
            if not self.state.current_project_id:
                project_id = self.project_service.create_project(name, scenario, description)
                project = self.project_service.get_project(project_id)
                if project:
                    self._activate_project(project)
                self.statusBar().showMessage(f"已新建并保存项目：{name}")
            else:
                ok = self.project_service.save_project(self.state.current_project_id, name, scenario, description)
                if not ok:
                    self._show_warning("提示", "保存失败：当前项目不存在或已删除。")
                    return
                project = self.project_service.get_project(self.state.current_project_id, include_deleted=True)
                if project:
                    self._activate_project(project, clear_runtime=False)
                self.statusBar().showMessage(f"项目已保存：{name}")
            self._refresh_recent_projects()

        self._run_ui_action("保存失败", "保存项目", action)

    def _on_save_as_project(self, payload: dict) -> None:
        name = payload.get("name", "").strip()
        if not self._require_non_empty(name, "另存为时项目名称不能为空。"):
            return
        scenario = payload.get("scenario", "")
        description = payload.get("description", "")

        def action() -> None:
            if not self.state.current_project_id:
                project_id = self.project_service.create_project(name, scenario, description)
                project = self.project_service.get_project(project_id)
                if project:
                    self._activate_project(project)
                self._refresh_recent_projects()
                self.statusBar().showMessage(f"当前无活动项目，已新建项目：{name}")
                self.nav.setCurrentRow(self.PAGE_TASK_INPUT)
                return

            new_project_id = self.project_service.save_as_project(
                self.state.current_project_id,
                name,
                scenario,
                description,
            )
            project = self.project_service.get_project(new_project_id)
            if project:
                self._activate_project(project)
            self._refresh_recent_projects()
            self.statusBar().showMessage(f"项目已另存为：{name}")
            self.nav.setCurrentRow(self.PAGE_TASK_INPUT)

        self._run_ui_action("另存为失败", "另存为项目", action)

    def _on_archive_project(self) -> None:
        if not self._require_current_project("请先打开一个项目。"):
            return

        def action() -> None:
            if not self.project_service.archive_project(self.state.current_project_id):
                self._show_warning("提示", "归档失败：项目不存在或已删除。")
                return
            self.statusBar().showMessage("项目已归档。")
            self._clear_current_project_context()

        self._confirm_then("归档确认", "确认归档当前项目？", lambda: self._run_ui_action("归档失败", "归档项目", action))

    def _on_delete_project(self) -> None:
        if not self._require_current_project("请先打开一个项目。"):
            return

        def action() -> None:
            if not self.project_service.soft_delete_project(self.state.current_project_id):
                self._show_warning("提示", "删除失败：项目不存在。")
                return
            self.statusBar().showMessage("项目已软删除。")
            self._clear_current_project_context()

        self._confirm_then(
            "删除确认",
            "确认软删除当前项目？可在“已删除项目”中恢复。",
            lambda: self._run_ui_action("删除失败", "删除项目", action),
        )

    def _on_restore_project(self) -> None:
        if not self._require_current_project("请先打开一个已归档或已删除项目。"):
            return

        def action() -> None:
            if not self.project_service.restore_project(self.state.current_project_id):
                self._show_warning("提示", "恢复失败：项目不存在。")
                return
            project = self.project_service.get_project(self.state.current_project_id, include_deleted=True)
            if project:
                self._activate_project(project, clear_runtime=False)
            self.statusBar().showMessage("项目已恢复为活跃状态。")
            self._refresh_recent_projects()

        self._run_ui_action("恢复失败", "恢复项目", action)

    def _on_save_task(self, raw_text: str, template_name: str) -> None:
        if not self._require_current_project("请先在首页创建或打开项目。", redirect_page=self.PAGE_HOME):
            return
        if self.state.current_project_status == ProjectService.STATUS_DELETED:
            self._show_warning("提示", "当前项目处于已删除状态，请先恢复后再录入任务。")
            return

        ok, msg = validate_task_input(raw_text)
        if not ok:
            self._show_warning("输入校验", msg)
            return

        def action() -> None:
            result = self.workflow_service.save_task_and_parse(
                self.state.current_project_id,
                raw_text,
                template_name,
            )
            task_id = int(result["task_id"])
            parsed = dict(result["parsed"])
            self.draft_service.clear_draft(self.state.current_project_id)

            self.state.latest_task_id = task_id
            self.state.latest_task_text = raw_text
            self.state.parsed_result = parsed

            self.task_page.mark_task_saved()
            self.parse_page.set_parse_result(parsed)
            self.result_page.set_result(raw_text, parsed, self.state.plan_result)
            self.generate_page.set_status("任务解析完成，可进行一键生成。")
            self.statusBar().showMessage("任务输入与解析已保存。")
            self.nav.setCurrentRow(self.PAGE_PARSE_RESULT)

        self._run_ui_action("解析失败", "保存并解析任务", action)

    def _on_autosave_draft(self, draft_text: str) -> None:
        if not self.state.current_project_id:
            return
        try:
            self.draft_service.save_draft(self.state.current_project_id, draft_text)
            self.task_page.mark_draft_saved()
        except Exception:
            self.task_page.mark_draft_skipped()

    def _on_batch_import_tasks(self) -> None:
        if not self._require_current_project("请先打开项目，再执行批量导入。"):
            return

        csv_path, _ = QFileDialog.getOpenFileName(self, "选择批量任务 CSV 文件", "", "CSV 文件 (*.csv)")
        if not csv_path:
            return

        source_path = Path(csv_path)

        def action() -> None:
            result = self.batch_import_service.import_csv(self.state.current_project_id, source_path)
            self._handle_batch_import_result(result, source_path)

        self._run_ui_action("批量导入失败", "批量导入任务", action)

    def _on_open_batch_sample_csv(self) -> None:
        if not self._require_current_project("请先打开项目，再导入示例 CSV。"):
            return

        sample_path = settings.BATCH_IMPORT_SAMPLE_CSV_PATH.resolve()
        if not sample_path.exists():
            self._show_warning("提示", f"未找到示例文件：\n{sample_path}")
            return

        def import_sample() -> None:
            result = self.batch_import_service.import_csv(self.state.current_project_id, sample_path)
            self._handle_batch_import_result(result, sample_path)

        def action() -> None:
            self._confirm_then(
                "导入示例 CSV",
                f"是否将示例文件批量导入当前项目？\n{sample_path}",
                import_sample,
            )

        self._run_ui_action("导入失败", "导入 CSV 示例文件", action)

    def _handle_batch_import_result(self, result: dict, source_path: Path) -> None:
        msg = (
            f"文件：{source_path.name}\n"
            f"总行数：{result['total_count']}\n"
            f"成功：{result['success_count']}\n"
            f"失败：{result['failed_count']}\n"
            f"跳过：{result['skipped_count']}"
        )
        if result["errors"]:
            error_preview = "\n".join(result["errors"][:3])
            msg += f"\n\n部分错误示例：\n{error_preview}"

        if int(result.get("success_count", 0)) > 0 and self.state.current_project_id:
            latest = self.task_service.list_tasks(self.state.current_project_id, limit=1)
            if latest:
                latest_task = latest[0]
                latest_text = str(latest_task.get("raw_text", ""))
                latest_id = int(latest_task.get("id", 0) or 0)
                parsed = self.semantic_parser_service.parse_task(latest_text)

                self.state.latest_task_id = latest_id if latest_id > 0 else None
                self.state.latest_task_text = latest_text
                self.state.parsed_result = parsed

                self.task_page.load_import_preview(latest_text, int(result["success_count"]))
                self.parse_page.set_parse_result(parsed)
                self.result_page.set_result(latest_text, parsed, self.state.plan_result)
                self.generate_page.set_status("批量导入完成，已加载最新任务预览。")
                self.nav.setCurrentRow(self.PAGE_TASK_INPUT)

        self._show_info("批量导入完成", msg)
        self.statusBar().showMessage(
            f"批量导入完成：成功 {result['success_count']}，失败 {result['failed_count']}。"
        )

    def _on_save_rules(self, payload: dict) -> None:
        if not self._require_current_project("请先创建或打开项目，再保存规则配置。", redirect_page=self.PAGE_HOME):
            return

        keyword_ok, keyword_dict = self._run_ui_action(
            "词典格式错误",
            "解析关键词词典",
            lambda: self.semantic_parser_service.validate_keyword_dictionary(
                self.rule_payload_service.parse_keyword_dict(payload.get("keyword_dict_json", "{}"))
            ),
            error_level="warning",
        )
        if not keyword_ok:
            self.nav.setCurrentRow(self.PAGE_RULE_CONFIG)
            return

        template_ok, templates = self._run_ui_action(
            "模板格式错误",
            "解析任务模板",
            lambda: self.semantic_parser_service.validate_templates(
                self.rule_payload_service.parse_templates(payload.get("template_json", "[]"))
            ),
            error_level="warning",
        )
        if not template_ok:
            self.nav.setCurrentRow(self.PAGE_RULE_CONFIG)
            return

        rules = {
            "priority_rules": payload.get("priority_rules", ""),
            "risk_rules": payload.get("risk_rules", ""),
            "return_conditions": payload.get("return_conditions", ""),
        }

        def action() -> None:
            self.project_service.save_project_settings(self.state.current_project_id, rules)
            self.semantic_parser_service.update_keyword_dictionary(keyword_dict)
            self.semantic_parser_service.update_default_templates(templates)
            self.task_page.set_example_tasks(self.semantic_parser_service.get_example_tasks())

            snapshot = {
                "project_rules": rules,
                "keyword_dict": keyword_dict,
                "templates": templates,
            }
            self.rule_version_service.create_version(self.state.current_project_id, snapshot, note="手动保存规则配置")

            self.state.rule_config = self.project_service.get_project_settings(self.state.current_project_id)
            self._load_config_pages()
            self._refresh_rule_versions()
            self.generate_page.set_status("规则配置已保存，并已生成规则版本快照。")
            self.statusBar().showMessage("规则配置保存成功。")

        self._run_ui_action("保存失败", "保存规则配置", action)

    def _refresh_rule_versions(self) -> None:
        if not self.state.current_project_id:
            self.rule_page.set_rule_versions([])
            return
        versions = self.rule_version_service.list_versions(self.state.current_project_id, limit=10)
        self.rule_page.set_rule_versions(versions)

    def _on_restore_rule_version(self, version_id: int) -> None:
        if not self._require_current_project("请先打开项目。"):
            return

        def action() -> None:
            payload = self.rule_version_service.get_version_payload(version_id)
            if not payload:
                self._show_warning("提示", "未找到该规则版本。")
                return

            rules = payload.get("project_rules", {}) or {}
            keyword_dict = payload.get("keyword_dict", {}) or {}
            templates = payload.get("templates", []) or []

            self.project_service.save_project_settings(self.state.current_project_id, rules)
            self.semantic_parser_service.update_keyword_dictionary(keyword_dict)
            self.semantic_parser_service.update_default_templates(templates)
            self.task_page.set_example_tasks(self.semantic_parser_service.get_example_tasks())
            self.state.rule_config = self.project_service.get_project_settings(self.state.current_project_id)
            self._load_config_pages()
            self.generate_page.set_status("规则版本已恢复。")
            self.statusBar().showMessage("规则版本恢复成功。")

        self._confirm_then(
            "恢复确认",
            "恢复后将覆盖当前规则配置，是否继续？",
            lambda: self._run_ui_action("恢复失败", "恢复规则版本", action),
        )

    def _on_save_system_settings(self, payload: dict) -> None:
        old_db_path = settings.get_db_path()

        def resolve_paths() -> tuple[Path, Path]:
            export_dir = self._resolve_path(payload.get("export_path", ""), settings.get_default_export_path())
            db_path = self._resolve_path(payload.get("db_path", ""), settings.get_db_path())
            export_dir.mkdir(parents=True, exist_ok=True)
            db_path.parent.mkdir(parents=True, exist_ok=True)
            return export_dir, db_path

        path_ok, resolved_paths = self._run_ui_action("路径错误", "校验路径", resolve_paths, error_level="warning")
        if not path_ok:
            self.nav.setCurrentRow(self.PAGE_SYSTEM_SETTINGS)
            return

        export_dir, db_path = resolved_paths

        def action() -> None:
            settings.save_app_settings(
                {
                    "default_export_path": str(export_dir),
                    "db_path": str(db_path),
                }
            )
            self._load_config_pages()
            self.generate_page.set_status("系统设置已保存。")
            self.statusBar().showMessage("系统设置保存成功。")

            if db_path != old_db_path:
                self._show_info(
                    "提示",
                    "数据库路径已更新。重启应用后将使用新的 sqlite3 文件位置。",
                )
        self._run_ui_action("保存失败", "保存系统设置", action)

    def _on_generate_plan(self) -> None:
        if not self.state.parsed_result:
            self._show_warning("提示", "请先输入任务并完成解析。")
            self.nav.setCurrentRow(self.PAGE_TASK_INPUT)
            return

        def action() -> None:
            result = self.workflow_service.generate_and_save_plan(
                self.state.latest_task_id,
                self.state.parsed_result,
                self.state.rule_config,
            )
            self.state.plan_result = dict(result["plan"])
            self.state.latest_plan_id = result["plan_id"]
            self.result_page.set_result(self.state.latest_task_text, self.state.parsed_result, self.state.plan_result)
            self.generate_page.set_status("推荐执行方案生成完成。")
            self.statusBar().showMessage("一键生成完成。")
            self.nav.setCurrentRow(self.PAGE_RESULT)

        self._run_ui_action("生成失败", "生成执行方案", action)

    def _on_export_report(self, export_format: str) -> None:
        if not self.state.parsed_result:
            self._show_warning("提示", "暂无可导出的解析结果，请先保存并解析任务。")
            return

        project_name = self.state.current_project_name or "未命名项目"
        app_settings_data = settings.load_app_settings()
        export_dir = self._resolve_path(
            app_settings_data.get("default_export_path", ""),
            settings.get_default_export_path(),
        )

        def action() -> None:
            export_dir.mkdir(parents=True, exist_ok=True)
            if export_format == "json":
                export_path = self.planner_service.export_json_result(
                    project_name=project_name,
                    task_text=self.state.latest_task_text,
                    parsed=self.state.parsed_result,
                    plan=self.state.plan_result,
                    report_dir=export_dir,
                )
            else:
                export_path = self.planner_service.export_txt_report(
                    project_name=project_name,
                    task_text=self.state.latest_task_text,
                    parsed=self.state.parsed_result,
                    plan=self.state.plan_result,
                    report_dir=export_dir,
                )

            if self.state.current_project_id and self.state.latest_plan_id:
                self.project_service.record_export(
                    self.state.current_project_id,
                    self.state.latest_plan_id,
                    str(export_path),
                )
            self.state.latest_export_path = str(export_path)
            self.state.latest_export_format = export_format
            self._show_info("导出成功", f"文件已导出到：\n{export_path}")
            self.statusBar().showMessage(f"导出成功：{export_path.name}")

        self._run_ui_action("导出失败", "导出报告", action)

    def _activate_project(self, project: dict, clear_runtime: bool = True) -> None:
        self.state.current_project_id = int(project["id"])
        self.state.current_project_name = str(project["name"])
        self.state.current_project_scenario = str(project.get("scenario", ""))
        self.state.current_project_description = str(project.get("description", ""))
        self.state.current_project_status = str(project.get("status", ProjectService.STATUS_ACTIVE))

        self.home_page.set_project_form(
            self.state.current_project_name,
            self.state.current_project_scenario,
            self.state.current_project_description,
        )
        self.task_page.set_project_name(self.state.current_project_name)

        draft = self.draft_service.get_draft(self.state.current_project_id)
        self.task_page.clear_input()
        if draft and str(draft.get("draft_text", "")).strip():
            answer = QMessageBox.question(
                self,
                "恢复草稿",
                f"检测到当前项目有未提交草稿（{draft.get('updated_at', '')}），是否恢复？",
            )
            if answer == QMessageBox.Yes:
                self.task_page.load_draft(str(draft.get("draft_text", "")), str(draft.get("updated_at", "")))
            else:
                self.task_page.mark_draft_skipped()

        self.state.rule_config = self.project_service.get_project_settings(self.state.current_project_id)
        self._load_config_pages()
        self._refresh_rule_versions()
        if clear_runtime:
            self._clear_runtime_cache()

    def _load_config_pages(self) -> None:
        app_settings_data = settings.load_app_settings()
        keyword_dict = self.semantic_parser_service.get_keyword_dictionary()
        templates = self.semantic_parser_service.get_default_templates()
        self.rule_page.load_rules(
            self.state.rule_config,
            keyword_dict=keyword_dict,
            templates=templates,
        )
        self.system_page.load_settings(app_settings_data)

    def _clear_runtime_cache(self) -> None:
        self.state.latest_task_id = None
        self.state.latest_task_text = ""
        self.state.latest_plan_id = None
        self.state.latest_export_path = ""
        self.state.latest_export_format = ""
        self.state.parsed_result = {}
        self.state.plan_result = {}
        self.parse_page.set_parse_result({})
        self.result_page.set_result("", {}, {})

    def _clear_current_project_context(self) -> None:
        self.state.current_project_id = None
        self.state.current_project_name = ""
        self.state.current_project_scenario = ""
        self.state.current_project_description = ""
        self.state.current_project_status = ProjectService.STATUS_ACTIVE
        self.task_page.clear_project()
        self._clear_runtime_cache()
        self._refresh_recent_projects()
        self.nav.setCurrentRow(self.PAGE_HOME)

    def _resolve_path(self, path_text: str, default_path: Path) -> Path:
        raw = path_text.strip()
        if not raw:
            return default_path
        p = Path(raw).expanduser()
        return p if p.is_absolute() else (settings.BASE_DIR / p).resolve()
