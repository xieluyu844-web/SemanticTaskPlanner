# Changelog

All notable changes to this project will be documented in this file.

## [V1.1.1] - 2026-04-15

### Added

- 新增 `WorkflowService`，统一关键链路事务流程：
  - 保存任务 + 写入解析结果
  - 生成方案 + 写入 plans
- 新增 `RulePayloadService`，下沉规则页 JSON 载荷解析
- 新增最小测试集（`unittest`）：
  - `tests/test_semantic_parser_service.py`
  - `tests/test_planner_service.py`
  - `tests/test_export_service.py`
  - `tests/test_workflow_service.py`

### Changed

- `Database` 增加事务上下文管理（`transaction()`）
- `TaskService.create_task`、`SemanticParserService.save_parse_result`、`PlannerService.save_plan` 支持传入连接以复用事务
- `MainWindow` 的保存任务/生成方案流程改为调用工作流服务，降低业务编排复杂度
- 规则保存流程改为通过 `RulePayloadService + SemanticParserService` 双层校验
- `SemanticParserService` 增强配置容错（缺失/格式错误降级为默认配置）与原子写入
- 首页将“归档/删除/恢复当前项目”操作移动到右侧项目列表区域下方
- 结果页移除 PDF 导出入口，保留 JSON/TXT 导出
- 解析结果页精简展示结构，统一为“结果 + 说明”，去除冗余文案
- 任务输入页新增“导入CSV示例文件”按钮，支持快速定位示例文件
- `SemanticTaskPlanner.spec` 增加 `batch_import_sample.csv` 打包资源
- 依据 `tmp.md` 对服务层与工具层做可维护性重构（Early Return、命名收敛、异常兜底），外部接口与功能行为不变

### Fixed

- 批量导入单行流程增加事务边界，避免“任务已写入但解析结果写入失败”导致的数据不一致

### Docs

- 更新 `README.md`：补充 V1.1 实际功能、系统设置页说明与测试/打包说明
- 新增 `docs/v1.1 checklist.md`
- 新增 `docs/packaging-checklist.md`

### Notes

- 本版本聚焦结构补强与回归保障，不改变既有用户操作路径。

## [V1.1.0] - 2026-04-15

### Added

- 批量任务导入（CSV）与导入日志（`batch_import_logs`）
- 规则版本管理与回滚（`rule_versions` + 规则版本页签）
- 项目归档 / 删除 / 恢复（项目状态流转）
- PDF 报告导出（离线 Qt PDF 引擎）
- 本地统计图可视化（步骤数量 / 风险数量 / 字段完整度）

### Changed

- `projects` 表扩展状态字段（兼容迁移）
- 规则配置页新增版本历史管理入口
- 首页新增项目状态筛选与生命周期操作
- 结果页升级为“对照 + 图表 + 多格式导出”
- 主窗口编排接入批量导入与规则版本服务

### Notes

- 仍保持离线单机、SQLite3、本地导出与 PyInstaller 打包路线。

## [V1.0.0] - 2026-04-15

### Added

- 完成 V1 项目接管基线文档：
  - `docs/project-baseline-v1.md`
  - `docs/architecture.md`
  - `docs/database.md`
  - `docs/iteration-log.md`
  - `VERSION.md`

### Changed

- 形成版本留痕机制（VERSION + CHANGELOG + iteration log）

### Notes

- 当前代码版本来自 V1 离线版，后续迭代按 `V主.次.修订` 规则升级。
