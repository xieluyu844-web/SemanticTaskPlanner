# 架构说明（V1 基线）

## 1. 架构分层

- UI 层：`app/ui/main_window.py` + `app/ui/pages/*`
- 业务层：`app/services/*`
- 数据层：`app/db/database.py` + `app/db/schema.py`
- 配置层：`app/config/settings.py` + `app/config/*.json`
- 工具层：`app/utils/*`

## 2. 核心运行流程

1. `main.py` 启动，创建运行目录、日志、数据库连接与表结构
2. 初始化服务对象并注入 `MainWindow`
3. 用户操作触发页面信号，`MainWindow` 调用服务层
4. 服务层写入/读取 SQLite 与本地 JSON 配置
5. 结果回填 UI，并支持导出文件

## 3. 模块关系（简化）

- `MainWindow` 协调：
  - `ProjectService`（项目与项目设置）
  - `TaskService`（任务保存）
  - `SemanticParserService`（解析）
  - `PlannerService`（规划与导出）
- `AppState` 保存当前运行态（当前项目、最近解析、最近方案）

## 4. 当前架构特点

- 优点：
  - 结构清晰、依赖简单、离线可运行
  - 配置与数据库均可本地持久化
- 局限：
  - `MainWindow` 业务编排偏重
  - 缺少自动化测试与分层接口抽象

## 5. 建议演进方向

- V1.0.x：文档与可观测性增强、错误处理完善
- V1.1.x：引入 controller/usecase，降低 UI 与业务耦合
- V1.2.x：引入规则版本管理、批量处理能力
