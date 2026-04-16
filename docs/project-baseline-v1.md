# 语义任务规划助手 V1 项目接管基线报告

- 生成日期：2026-04-15
- 基线范围：当前工作区 `d:\语义任务规划助手` 的 V1 代码与运行产物
- 说明：本报告用于接管、持续迭代与问题追踪，不包含大规模重构

## 1. 项目概述

- 项目名称：语义任务规划助手
- 项目定位：离线运行的自然语言任务解析与任务规划桌面工具（PySide6 GUI）
- 当前版本：V1.0.0（代码中 `app/config/settings.py` 的 `APP_VERSION = "1.0.0"`）
- 项目主要用途：
  - 管理项目与任务
  - 将自然语言任务解析为结构化字段
  - 生成推荐执行方案
  - 在本地导出 JSON/TXT 报告
- 当前交付形态：
  - 源码工程（Python）
  - 本地桌面运行（`python main.py`）
  - 可打包 EXE（PyInstaller，已有 `SemanticTaskPlanner.spec`、`dist/`、`build/`）

## 2. 技术栈信息

- 开发语言：Python（README 标注 3.10+，当前环境已有 3.12 运行痕迹）
- UI 框架：PySide6（Qt for Python）
- 本地数据库：SQLite3（`data/semantic_task_planner.db`）
- 使用到的第三方依赖：
  - `PySide6>=6.6`
  - `PyInstaller>=6.0`（运行非必需，打包必需）
- 项目运行环境要求：
  - Windows 10/11（README 优先说明）
  - 本地文件系统可写（`data/`、`logs/`、`reports/`、`app/config/app_settings.json`）
  - 无网络依赖
- 打包方式：
  - 命令行 `pyinstaller ... main.py`
  - 规格文件 `SemanticTaskPlanner.spec`
  - 产物目录 `dist/SemanticTaskPlanner/`

## 3. 项目目录结构分析

### 3.1 完整目录树

- 已输出快照文件：`docs/directory-tree.txt`（接管时间点完整文件树）

### 3.2 核心目录/文件作用

- `main.py`：主入口，初始化目录、日志、数据库、服务、主窗口
- `app/config/`：
  - `settings.py`：全局路径与应用基础配置
  - `semantic_rules.json`：离线语义词典/规则/模板
  - `app_settings.json`：系统级配置（数据库路径、导出路径）
- `app/db/`：
  - `schema.py`：SQLite 建表 SQL
  - `database.py`：数据库访问封装与轻量迁移
- `app/services/`：
  - `project_service.py`：项目、项目设置、导出记录管理
  - `task_service.py`：任务写入与查询
  - `semantic_parser_service.py`：规则驱动语义解析与结果落库
  - `planner_service.py`：执行方案生成、方案存储、结果导出
- `app/ui/`：
  - `main_window.py`：主界面装配与业务流程编排
  - `pages/*.py`：各页面 UI 与交互信号
- `app/models/state.py`：运行态内存状态（当前项目、最近解析、最近方案）
- `app/utils/`：日志初始化、输入校验、字段文本映射
- `data/`：SQLite 数据
- `logs/`：运行日志
- `reports/`：导出报告
- `build/`、`dist/`：打包中间产物与发布产物

### 3.3 主入口文件

- `main.py`

### 3.4 配置文件

- `app/config/settings.py`
- `app/config/app_settings.json`
- `app/config/semantic_rules.json`
- `SemanticTaskPlanner.spec`
- `requirements.txt`

### 3.5 数据库相关文件

- `app/db/schema.py`
- `app/db/database.py`
- `data/semantic_task_planner.db`

### 3.6 资源文件和导出文件相关目录

- 规则资源：`app/config/semantic_rules.json`
- 系统设置：`app/config/app_settings.json`
- 运行日志：`logs/`
- 导出报告：`reports/`
- 打包资源镜像：`dist/SemanticTaskPlanner/_internal/app/config/`

## 4. 核心模块分析

### 4.1 项目管理模块

- 功能职责：新建项目、保存项目、另存为项目、打开最近项目、载入项目级配置
- 相关文件：
  - `app/ui/pages/home_page.py`
  - `app/ui/main_window.py`
  - `app/services/project_service.py`
- 输入：项目名称、场景、描述、项目 ID
- 输出：`projects` 表记录、运行态当前项目信息
- 当前实现方式：
  - UI 信号触发 `MainWindow` 事件处理
  - Service 层执行 SQL
  - `save_as_project` 会复制 tasks/parse/plans/settings 历史
- 已知限制：
  - 无项目删除/归档能力
  - 另存为复制逻辑较重，缺少冲突和性能保护
  - 无并发编辑保护

### 4.2 任务输入模块

- 功能职责：展示示例任务、录入任务文本、基础校验并保存
- 相关文件：
  - `app/ui/pages/task_input_page.py`
  - `app/utils/validators.py`
  - `app/services/task_service.py`
- 输入：自然语言文本、可选模板名称
- 输出：`tasks` 表记录、触发解析流程
- 当前实现方式：
  - 文本长度与控制字符校验
  - 保存后立即调用解析服务
- 已知限制：
  - 未支持批量导入
  - 校验规则较基础（无领域词法校验）

### 4.3 语义解析模块

- 功能职责：按本地规则将自然语言解析为结构化字段与文字说明
- 相关文件：
  - `app/services/semantic_parser_service.py`
  - `app/config/semantic_rules.json`
  - `app/utils/field_text_mapper.py`
- 输入：任务文本、离线规则配置
- 输出：
  - 内存解析结果字典
  - `parse_results` 表记录（含 `raw_json`）
- 当前实现方式：
  - 关键词 + 正则模板打分解析
  - 规则可由 UI 编辑后写回 JSON
- 已知限制：
  - 规则式 NLP，复杂语句鲁棒性有限
  - 多目标/多位置拆分能力有限
  - 无单元测试覆盖解析准确率

### 4.4 任务规划模块

- 功能职责：基于解析结果生成推荐执行方案
- 相关文件：
  - `app/services/planner_service.py`
  - `app/ui/pages/generate_page.py`
- 输入：解析结果、项目规则（priority/risk/return）
- 输出：
  - 方案字典（summary/steps/risk_tips/return/replan）
  - `plans` 表记录
- 当前实现方式：
  - 模板化生成（固定步骤 + 风险拼接）
- 已知限制：
  - 方案生成逻辑偏模板，不是优化求解器
  - 规则对步骤排序影响有限

### 4.5 结果展示模块

- 功能职责：展示解析详情与推荐方案
- 相关文件：
  - `app/ui/pages/parse_result_page.py`
  - `app/ui/pages/result_page.py`
- 输入：解析结果、规划结果
- 输出：界面可视化展示
- 当前实现方式：
  - 页面级 `QScrollArea` 统一滚动
  - 文本可复制，完整展示
- 已知限制：
  - 缺少差异对比（如“解析前后版本”）
  - 缺少图表、时序等可视化

### 4.6 导出模块

- 功能职责：导出 JSON/TXT 报告并记录导出历史
- 相关文件：
  - `app/services/planner_service.py`
  - `app/ui/pages/result_page.py`
  - `app/ui/main_window.py`
- 输入：项目名、任务文本、解析结果、规划结果、导出目录
- 输出：
  - `reports/*.json|*.txt`
  - `exports` 表记录
- 当前实现方式：
  - 使用当前系统设置中的导出路径
  - 文件名含项目名和时间戳
- 已知限制：
  - 无导出失败重试机制
  - 无 PDF/Word 导出

### 4.7 设置模块

- 功能职责：
  - 规则配置（项目级）：优先级/风险/返航规则 + 关键词词典 + 示例模板
  - 系统设置（全局）：导出路径、数据库路径
- 相关文件：
  - `app/ui/pages/rule_config_page.py`
  - `app/ui/pages/system_settings_page.py`
  - `app/ui/main_window.py`
  - `app/services/project_service.py`
  - `app/config/app_settings.json`、`app/config/semantic_rules.json`
- 输入：UI 表单内容（文本与 JSON）
- 输出：
  - `settings` 表（项目级）
  - `app_settings.json`（系统级）
  - `semantic_rules.json`（词典与模板）
- 当前实现方式：
  - JSON 文本解析校验后落盘
  - 修改数据库路径后提示重启
- 已知限制：
  - 项目规则与全局词典共用保存入口，职责边界仍可进一步抽象
  - 无“配置版本”与回滚

## 5. 数据结构与存储分析

### 5.1 sqlite3 中的表

- 规范表（`schema.py`）：`projects`、`tasks`、`parse_results`、`settings`、`plans`、`exports`
- 实库发现的遗留表：`rules`（兼容旧版本读取）

### 5.2 每张表作用与主要字段

- `projects`：项目主表
  - 关键字段：`id`、`name`、`scenario`、`description`、`created_at`、`updated_at`
- `tasks`：任务原文
  - 关键字段：`id`、`project_id`、`raw_text`、`template_name`、`created_at`
- `parse_results`：解析结果
  - 关键字段：`task_id`、`task_type`、`target`、`attributes`、`location`、`priority`、`constraints`、`return_condition`、`missing_items`、`raw_json`、`created_at`
  - 兼容字段：`target_object`、`location_desc`、`priority_condition`、`risk_area` 等
- `settings`：项目级键值配置
  - 关键字段：`project_id`、`setting_key`、`setting_value`、`updated_at`
  - 唯一约束：`UNIQUE(project_id, setting_key)`
- `plans`：方案表
  - 关键字段：`task_id`、`summary`、`steps_json`、`risk_tips_json`、`replan_suggestion`、`created_at`
- `exports`：导出记录
  - 关键字段：`project_id`、`plan_id`、`file_path`、`created_at`
- `rules`（遗留）：旧版规则字段集合，当前仅作为 fallback 读取来源

### 5.3 表之间关系

- `projects (1) -> (N) tasks`
- `tasks (1) -> (N) parse_results`
- `tasks (1) -> (N) plans`
- `projects (1) -> (N) settings`
- `projects (1) -> (N) exports`
- `plans (1) -> (N) exports`（按导出次数）

### 5.4 当前数据流转过程

1. 创建/打开项目 -> 更新运行态 `AppState`
2. 保存任务 -> 写 `tasks`
3. 执行解析 -> 得到结构化结果 -> 写 `parse_results`
4. 一键生成 -> 生成执行方案 -> 写 `plans`
5. 导出报告 -> 写文件到 `reports/`（或自定义路径）-> 写 `exports`
6. 保存规则/系统配置 -> 分别写 `settings` / `app_settings.json` / `semantic_rules.json`

### 5.5 项目保存机制

- 项目基础信息：`projects` 更新
- 项目规则：`settings` 键值覆盖写入
- 另存为：复制源项目全部任务链路（task/parse/plan/settings）

### 5.6 导出机制

- 导出格式：JSON、TXT
- 命名：`{安全项目名}_{时间戳}.{ext}`
- 目录：系统设置中的 `default_export_path`
- 追踪：导出成功后写入 `exports`

## 6. 运行与部署信息

### 6.1 本地运行步骤

1. 安装 Python 3.10+（建议 3.12 与当前环境一致）
2. 在项目根目录执行 `pip install -r requirements.txt`
3. 执行 `python main.py`

### 6.2 依赖安装方式

- `pip install -r requirements.txt`

### 6.3 启动命令

- `python main.py`

### 6.4 打包命令

- 使用 spec：`pyinstaller SemanticTaskPlanner.spec`
- 或命令行：
  - Windows：
    - `pyinstaller --noconfirm --windowed --name SemanticTaskPlanner --add-data "app/config/semantic_rules.json;app/config" --add-data "app/config/app_settings.json;app/config" main.py`

### 6.5 运行时依赖资源文件

- `app/config/semantic_rules.json`
- `app/config/app_settings.json`（可自动生成）
- `data/semantic_task_planner.db`（可自动初始化）

### 6.6 容易出错的环境点

- 导出路径或数据库路径无写权限
- 修改数据库路径后未重启导致“看起来未生效”
- `semantic_rules.json` JSON 格式损坏导致解析服务加载失败
- 打包时遗漏 `--add-data` 导致运行时找不到配置文件

## 7. 当前版本完成度评估

### 7.1 已完成功能

- 项目管理（新建/保存/另存为/打开最近）
- 任务输入与基础校验
- 离线语义解析与结果落库
- 方案生成与结果展示
- JSON/TXT 导出与导出记录
- 规则配置与系统设置拆分页面

### 7.2 半完成功能

- 规则驱动解析可用，但精度依赖手工词典维护
- 规划模块可生成通用步骤，但业务智能深度有限
- 配置管理已可编辑，但缺少版本化与回滚

### 7.3 未实现但应预留功能

- 用户/角色与权限控制（多用户场景）
- 任务/方案版本对比与历史回放
- 插件化解析器或模型接口适配层
- 自动化测试（单元测试/回归测试）

### 7.4 MVP 级别功能

- 语义解析（关键词+正则）
- 任务规划（模板化步骤）
- 导出（JSON/TXT 两种基础格式）

### 7.5 明显技术债

- `MainWindow` 业务编排过重（UI 与流程逻辑耦合）
- 解析字段存在新旧字段并行（`target`/`target_object` 等）
- 文档与代码存在轻微不一致（README 中设置页描述滞后）
- 缺少系统化测试与 CI

## 8. 后续优化建议

### 8.1 低风险快速优化（优先级：高）

- 优化项：
  - README 与实际界面同步（规则配置/系统设置拆分说明）
  - 增加配置文件 JSON 合法性自检启动提示
  - 为导出失败增加更明确错误码/路径提示
- 收益：
  - 降低使用误解和支持成本
  - 提升线上可诊断性

### 8.2 中等规模结构优化（优先级：中高）

- 优化项：
  - 拆分 `MainWindow` 协调逻辑到 `controller/usecase` 层
  - 为解析与规划增加可替换策略接口
  - 增加 DAO 层与事务边界定义
- 收益：
  - 降低耦合、提高可测性
  - 为 V1.1/V1.2 持续扩展做结构准备

### 8.3 后续版本增强功能（优先级：中）

- 优化项：
  - 规则版本管理与回滚（本地快照）
  - 批量任务导入与批量导出
  - 更丰富的导出格式（PDF/Word）和模板化报告
- 收益：
  - 提升业务可用性与交付质量
  - 支持更复杂演示与交付场景

## 9. 风险与问题清单

### 9.1 潜在 Bug 风险

- `semantic_rules.json` 被用户手工编辑后格式错误，应用启动/保存阶段易失败
- `save_as_project` 数据复制链路长，异常中断会造成目标项目部分数据写入

### 9.2 代码耦合点

- `MainWindow` 同时承担 UI 跳转、校验、路径解析、业务编排
- 服务层与 UI 状态更新逻辑紧密绑定

### 9.3 可维护性风险

- 缺少自动化测试，重构回归成本高
- 字段命名历史包袱（新旧字段并存）提高理解成本

### 9.4 打包风险

- PyInstaller 数据文件遗漏会导致运行时失败
- 不同 Python/PySide6 小版本下打包体积与兼容性存在差异

### 9.5 路径/资源加载风险

- 相对路径依赖 `BASE_DIR`，若启动目录与部署方式变化需验证
- 自定义数据库路径若无权限可能创建失败

### 9.6 sqlite3 数据一致性风险

- 虽有外键约束，但跨表业务流程没有统一事务包裹（例如任务写入+解析写入）
- 遗留 `rules` 表与新 `settings` 并存，存在历史兼容分支

## 10. 项目基线档案（简版）

- 项目名称：语义任务规划助手
- 当前版本号：V1.0.0
- 当前主要模块：
  - 项目管理
  - 任务输入
  - 语义解析
  - 任务规划
  - 结果展示
  - 导出
  - 规则配置/系统设置
- 当前主要依赖：
  - Python 3.10+
  - PySide6
  - SQLite3（标准库）
  - PyInstaller（打包）
- 当前数据库结构摘要：
  - 核心表：`projects/tasks/parse_results/settings/plans/exports`
  - 遗留表：`rules`（兼容读取）
- 当前已知问题：
  - 解析与规划偏规则模板，智能深度有限
  - 代码耦合点集中在 `MainWindow`
  - 自动化测试缺失
  - 文档部分描述滞后
- 下一步推荐优化顺序：
  1. 文档同步与错误提示优化（低风险）
  2. `MainWindow` 业务编排下沉（中等改造）
  3. 规则版本化与批量能力（后续增强）

## 11. 版本管理规则（留痕机制）

- 版本号格式：`V主版本.次版本.修订号`（示例：`V1.0.0`、`V1.0.1`、`V1.1.0`、`V2.0.0`）
- 升级规则建议：
  - 升级修订号（Patch）：仅修复缺陷、文档修正、小范围兼容改动，不改变外部行为契约
  - 升级次版本号（Minor）：增加向后兼容新功能、模块增强、可选配置扩展
  - 升级主版本号（Major）：不兼容改动（数据结构重大变化、接口/流程重大调整）
- 当前建议基线版本：`V1.0.0`
- 留痕机制建议（轻量）：
  - `VERSION.md`：维护当前版本与升级规则
  - `CHANGELOG.md`：按版本记录改动摘要（遵循 Keep a Changelog 思路）
  - `docs/iteration-log.md`：按日期记录迭代目标、决策、风险与验证结论

## 12. 建议维护的文档清单

- `README.md`：运行方式、配置说明、常见问题（对用户）
- `CHANGELOG.md`：版本变更记录（对发布）
- `VERSION.md`：当前版本与升级策略（对管理）
- `docs/architecture.md`：模块关系与数据流（对开发）
- `docs/database.md`：表结构、关系、迁移策略（对数据）
- `docs/iteration-log.md`：迭代留痕与决策记录（对过程）
