# EXE 打包验证清单（PyInstaller）

## 1. 打包前
- [ ] 使用与开发一致的 Python 主版本（建议 3.10+）
- [ ] `pip install -r requirements.txt`
- [ ] 执行测试：`python -m unittest discover -s tests -p "test_*.py" -v`
- [ ] 清理旧产物（可选）：`build/`、`dist/`

## 2. 打包命令
- [ ] 执行：`pyinstaller --noconfirm SemanticTaskPlanner.spec`
- [ ] 产物存在：`dist/SemanticTaskPlanner/SemanticTaskPlanner.exe`

## 3. 资源校验
- [ ] `dist/.../_internal/app/config/semantic_rules.json` 存在
- [ ] `dist/.../_internal/app/config/app_settings.json` 存在
- [ ] `dist/.../_internal/batch_import_sample.csv` 存在
- [ ] 启动后可创建/写入 `data/`、`logs/`、`reports/`

## 4. 功能冒烟
- [ ] 启动 EXE 正常
- [ ] 新建项目 -> 输入任务 -> 解析 -> 生成 -> 导出可走通
- [ ] JSON/TXT 均可导出
- [ ] 系统设置修改导出路径后可生效
- [ ] “导入CSV示例文件”按钮可定位到示例文件

## 5. 典型风险点
- [ ] 运行目录写权限（避免受限目录）
- [ ] 修改数据库路径后需重启应用
