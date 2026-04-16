# 迭代日志

## 记录规范

- 每次迭代至少记录：
  - 日期
  - 目标
  - 关键改动
  - 风险/问题
  - 验证结果
  - 下步计划

---

## 2026-04-15 | V1 基线接管

- 目标：
  - 完成 V1 项目接管分析
  - 建立版本留痕与文档基线
- 关键改动：
  - 新增 `docs/project-baseline-v1.md`
  - 新增 `VERSION.md`、`CHANGELOG.md`
  - 新增 `docs/architecture.md`、`docs/database.md`
- 风险/问题：
  - `rules` 遗留表与 `settings` 并存
  - README 设置页描述与现状存在滞后
  - 自动化测试缺失
- 验证结果：
  - 文档已落地，可作为后续迭代基线
- 下步计划：
  1. 同步 README 与当前 UI 结构
  2. 拆分 MainWindow 业务编排职责
  3. 增加基础回归测试

---

## 2026-04-15 | V1.1 第二批功能增强

- 目标：
  - 完成第二批功能增强（批量导入、规则版本、项目生命周期、PDF 导出、本地图表）
- 关键改动：
  - 数据库新增/扩展：`rule_versions`、`batch_import_logs`、`projects.status`
  - 新增 `RuleVersionService`、`BatchImportService`
  - 首页支持活跃/归档/已删除筛选，并支持归档/删除/恢复
  - 规则配置页新增规则版本列表与恢复入口
  - 任务输入页新增批量 CSV 导入入口
  - 结果页新增本地统计图并支持 PDF 导出
- 风险/问题：
  - 批量导入目前仅支持 CSV，不含 XLSX
  - PDF 中文字体显示依赖目标系统字体
- 验证结果：
  - 代码编译通过，核心流程可执行
- 下步计划：
  1. 增补最小测试集（解析/导出/DB）
  2. 评估 XLSX 导入与更完整的导出体验

---

## 2026-04-15 | V1.1 第三批结构补强

- 目标：
  - 局部下沉 MainWindow 编排逻辑
  - 为关键写库流程建立统一事务边界
  - 增加解析/规划/导出/写库最小测试集
  - 增强规则配置文件的健壮性校验
- 关键改动：
  - 新增 `WorkflowService`（事务化保存任务与生成方案）
  - 新增 `RulePayloadService`（规则页 JSON 解析）
  - `Database` 新增事务上下文 `transaction()`
  - `TaskService`、`SemanticParserService`、`PlannerService` 增加可复用连接参数
  - `SemanticParserService` 增加配置容错加载、结构归一化、原子写入
  - 新增 4 个 `unittest` 测试模块并通过
- 风险/问题：
  - 配置文件损坏时会回退默认配置，需结合日志定位具体配置错误
  - 当前测试集为最小覆盖，后续仍需补充 UI 端到端回归
- 验证结果：
  - `python -m unittest discover -s tests -p "test_*.py" -v` 通过（7/7）
  - 编译检查通过
- 下步计划：
  1. 补充批量导入与规则回滚链路测试
  2. 增加关键 UI 行为的手工回归清单

---

## 2026-04-15 | V1.1 发版前整理

- 目标：
  - 对齐版本与变更留痕文档
  - 补齐 V1.1 验收清单与打包验证清单
  - 检查打包资源完整性并修复低风险一致性问题
- 关键改动：
  - 校验 `VERSION.md` 与代码版本一致（`APP_VERSION=1.1.1`）
  - 校验 `CHANGELOG.md`、`docs/iteration-log.md` 迭代记录完整
  - 更新 `README.md`（V1.1 功能/导出/测试/打包说明）
  - 新增 `docs/v1.1 checklist.md`
  - 新增 `docs/packaging-checklist.md`
  - 批量导入单行写库流程增加事务包裹（任务+解析同成同败）
  - 新增 `tests/test_batch_import_service.py` 覆盖导入失败回滚
- 风险/问题：
  - EXE 运行目录若无写权限，仍可能影响 `data/logs/reports` 写入
  - PDF 中文显示仍依赖目标系统字体
- 验证结果：
  - `python -m unittest discover -s tests -p "test_*.py" -v` 通过
  - 发布检查项已形成独立清单文档
- 下步计划：
  1. 执行一轮 EXE 实机打包冒烟并记录结果
  2. 继续补充规则回滚与项目生命周期自动化测试

---

## 2026-04-15 | V1.1 界面与交互精简

- 目标：
  - 调整首页项目操作按钮布局
  - 简化结果导出项与解析结果展示
  - 增加批量导入 CSV 示例文件导航能力
- 关键改动：
  - `HomePage` 将“归档/删除/恢复当前项目”移动到右侧项目列表下方
  - `ResultPage` 移除 PDF 导出按钮，保留 JSON/TXT
  - `MainWindow` 导出逻辑移除 PDF 分支
  - `TaskInputPage` 新增“导入CSV示例文件”按钮
  - 新增项目根目录示例文件 `batch_import_sample.csv`
  - `MainWindow` 新增示例文件定位处理（Windows 使用 Explorer 选中文件）
  - `ParseResultPage` 重构展示为“结果 + 说明”，去除冗余标签
  - `SemanticTaskPlanner.spec` 纳入示例 CSV 打包
- 风险/问题：
  - 旧版文档若仍描述 PDF 导出，需同步更新避免误导
  - 非 Windows 环境下示例文件定位策略为打开所在目录
- 验证结果：
  - 单元测试通过
  - 编译检查通过
- 下步计划：
  1. 做一轮 UI 手工回归（首页/任务输入/解析结果/结果导出）
  2. 执行 EXE 打包并验证示例 CSV 资源可访问

---

## 2026-04-16 | V1.1 工程化可维护性改造（基于 tmp.md）

- 目标：
  - 按 `tmp.md` 的原则优化代码可维护性，不改变现有功能
  - 重点处理 Early Return、命名收敛、错误边界统一
- 关键改动：
  - 重构 `ProjectService`：统一时间戳生成、减少重复 SQL、拆分复制流程为私有方法、用事务上下文替代手动提交
  - 重构 `RulePayloadService`：统一 JSON 解析入口，减少重复分支
  - 重构 `user_friendly_error`：异常分类输出与上下文格式统一
  - 校验工具 `validators` 保持行为不变的前提下整理结构
- 风险/问题：
  - 本次改造不涉及数据库结构变更，主要风险在于重构引入语义回归
- 验证结果：
  - `python -m unittest discover -s tests -p "test_*.py" -q` 通过（8/8）
  - `python -m compileall main.py app tests` 通过
- 下步计划：
  1. 继续补充 `ProjectService.save_as_project` 的链路测试
  2. 逐步将同类风格重构扩展到其余服务模块

---

## 2026-04-16 | V1.1 学术简洁主题配色优化（仅 UI 样式）

- 目标：
  - 将软件名称统一为“语义任务规划软件”
  - 为 PySide6 桌面界面新增固定“学术简洁主题”配色
  - 仅优化视觉层次，不改变功能与交互
- 关键改动：
  - `app/config/settings.py` 中 `APP_NAME` 更新为“语义任务规划软件”
  - 新增集中式样式文件 `app/ui/themes/academic_simple.qss`
  - `main.py` 启动时加载全局 QSS（无主题切换逻辑）
  - `SemanticTaskPlanner.spec` 增加 QSS 资源打包项
  - `main_window.py` 与 `app/ui/pages/*.py` 增加样式标识（`objectName` / 动态属性）
  - 清理页面内零散内联样式，统一由 QSS 管理
- 风险/问题：
  - 需手工回归确认不同页面文本对比度与控件可点击状态
  - 需在打包后验证 QSS 资源路径是否随 EXE 正常加载
- 验证结果：
  - 样式改动未触及服务层、数据库层、配置读写逻辑
  - 版本线保持 V1.1，不做功能增删
- 下步计划：
  1. 执行一轮 UI 手工冒烟（导航、输入、解析、生成、导出）
  2. 执行一次 PyInstaller 打包验证主题资源可用性
