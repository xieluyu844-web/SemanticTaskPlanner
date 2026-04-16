# 语义任务规划软件（V1.1 离线版）

## 1. 项目定位
- 完全离线运行（不联网、不调用在线 API）
- 本地 SQLite3 存储
- PySide6 桌面应用
- 支持本地导出与 PyInstaller 打包 EXE

## 2. 运行环境
- Python 3.10+
- Windows 10/11（优先）

## 3. 安装与启动

```bash
pip install -r requirements.txt
python main.py
```

首次启动会自动创建：
- `data/`（默认 sqlite3 数据库目录）
- `logs/`（运行日志）
- `reports/`（默认导出目录）
- `app/config/app_settings.json`（系统设置）

## 4. V1.1 核心能力
- 项目管理：新建/保存/另存为/打开最近项目
- 项目生命周期：归档、删除、恢复
- 任务输入：文本录入、自动保存草稿、批量 CSV 导入、示例 CSV 一键定位
- 语义解析：离线关键词+规则解析并入库
- 任务规划：一键生成方案并入库
- 结果展示：任务文本/解析结果/规划结果对照展示 + 本地图表
- 导出：`JSON` / `TXT`
- 规则版本：规则快照、版本列表、恢复回滚

## 5. 页面说明

### 5.1 规则配置
可维护以下内容：
- 项目级规则：优先级、风险、返航条件
- 语义规则词典（JSON）
- 示例任务模板（JSON 数组）
- 规则版本快照与恢复

保存后会自动：
- 写入项目级规则（`settings` 表）
- 更新本地语义规则文件（`app/config/semantic_rules.json`）
- 生成规则版本快照（`rule_versions` 表）

### 5.2 系统设置
可维护以下内容：
- 默认导出路径
- SQLite3 数据库路径（修改后需重启生效）

保存后会写入：
- `app/config/app_settings.json`

## 6. 导出说明
- `JSON`：结构化数据，适合二次处理
- `TXT`：文本报告，适合直接阅读

导出记录会写入 `exports` 表，默认导出目录来自系统设置。

## 7. 自动化测试

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## 8. PyInstaller 打包

### 8.1 推荐命令（使用 spec）

```powershell
pyinstaller --noconfirm SemanticTaskPlanner.spec
```

### 8.2 spec 已包含的数据文件
- `app/config/semantic_rules.json`
- `app/config/app_settings.json`

### 8.3 运行前注意事项
- 尽量不要把 EXE 部署到无写权限目录（例如受限 `Program Files`）
- 需确保运行目录可写（`data/`、`logs/`、`reports/`）

## 9. 常见问题
- 修改数据库路径后未生效：重启应用
- 词典/模板保存失败：检查 JSON 格式是否合法
- 找不到批量导入示例：确认根目录存在 `batch_import_sample.csv`
- 导出失败：检查导出目录是否存在写权限
