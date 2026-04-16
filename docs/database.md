# 数据库说明（SQLite3）

## 1. 数据库文件

- 默认路径：`data/semantic_task_planner.db`
- 可通过系统设置修改（`app/config/app_settings.json`）

## 2. 表结构摘要

### 2.1 projects

- 作用：项目信息主表
- 关键字段：`id`, `name`, `scenario`, `description`, `created_at`, `updated_at`

### 2.2 tasks

- 作用：任务原始输入
- 关键字段：`id`, `project_id`, `raw_text`, `template_name`, `created_at`
- 关系：`project_id -> projects.id`

### 2.3 parse_results

- 作用：语义解析结果
- 关键字段：
  - 现用：`task_type`, `target`, `attributes`, `location`, `priority`, `constraints`, `return_condition`, `missing_items`, `raw_json`
  - 兼容：`target_object`, `location_desc`, `priority_condition`, `risk_area`, `time_requirement`
- 关系：`task_id -> tasks.id`

### 2.4 settings

- 作用：项目级键值配置
- 关键字段：`project_id`, `setting_key`, `setting_value`, `updated_at`
- 唯一约束：`UNIQUE(project_id, setting_key)`

### 2.5 plans

- 作用：规划方案
- 关键字段：`task_id`, `summary`, `steps_json`, `risk_tips_json`, `replan_suggestion`, `created_at`
- 关系：`task_id -> tasks.id`

### 2.6 exports

- 作用：导出记录
- 关键字段：`project_id`, `plan_id`, `file_path`, `created_at`
- 关系：`project_id -> projects.id`, `plan_id -> plans.id`

### 2.7 rules（遗留）

- 作用：历史版本规则表
- 当前状态：代码中只在 `ProjectService._read_legacy_rules` 做兼容读取

## 3. 数据流

1. 新建项目 -> `projects`
2. 保存任务 -> `tasks`
3. 解析任务 -> `parse_results`
4. 生成方案 -> `plans`
5. 导出报告 -> 文件系统 + `exports`
6. 保存项目规则 -> `settings`

## 4. 迁移与兼容

- 启动时 `database.initialize()` 会执行建表与 `parse_results` 字段补齐迁移
- 遗留 `rules` 表通过兼容逻辑兜底读取，建议后续统一迁移到 `settings`
