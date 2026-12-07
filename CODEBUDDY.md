# CODEBUDDY.md

本项目是「舆情监控小程序」，一个用于企业风险识别与辅助尽职调查的轻量化 Prototype。

## 必读文档

1. `PROJECT_STATUS.md`：当前项目状态、阶段、已知问题和下一步计划（最重要）。
2. `README.md`：项目介绍、安装、启动和使用说明。
3. `AGENTS.md`：所有 AI 编程助手应遵守的通用开发规则。
4. `.codebuddy/rules/project-workflow.md`：CodeBuddy 项目级规则。
5. `docs/`：按任务需要阅读具体设计文档。

## 快速命令

```powershell
python -m pytest tests -q
streamlit run app.py
python scripts/check_provider.py "测试企业 欠薪" --count 5
python scripts/check_llm.py
```

## 当前基线

- 版本：v1.0.0
- 状态：第七阶段 2/2 完成，轻量化 Prototype 正式发布，功能冻结；MIT 许可证
- 测试：最近一次 82 passed，0 failed，0 skipped
- 注意：正式发布不等同于商业级系统或审计结论；不宣称覆盖率、准确率
