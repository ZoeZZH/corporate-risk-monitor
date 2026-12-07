# 第四阶段：AI 舆情总结与会计业务分析设计说明

日期：2026-12-07。本文描述综合报告的代码结构、证据追溯、展示增强与验证边界。当前项目为 `v1.0.0`：代码与自动化测试通过，真实综合报告已用于用户业务体验并通过 Prototype 验收；不宣称逐项审计核验或量化准确率。

## 1. 目标与边界

本阶段在已有单条 AI 语义分析基础上，增加一个**用户按需触发**的综合报告：

- 汇总某次搜索批次的舆情线索，形成综合舆情概述。
- 归纳重点风险事件，并关联会计、审计与尽职调查方向。
- 用 `S01`、`S02` 等编号建立证据追溯，所有证据编号都保留记录 id、标题、原文链接、发布时间与证据片段。
- 输出 Excel、Markdown、HTML 三种报告格式。

边界：报告只基于本次已收集的标题、搜索摘要和已有单条 AI 结果，未读取完整原文；网络舆情只是辅助性风险线索，不等同于已证实事实、充分适当的审计证据或正式审计结论。未配置 `LLM_API_KEY` 时不生成模拟 AI 报告。

## 2. 模块结构

```text
ai_analysis/
├── summary_prompts.py   # 综合报告系统 Prompt 与用户 Prompt 构造
└── summary.py           # 证据编号、规则层事件归纳、模型调用、校验、缓存
models.py                # SummaryEvidence / RiskEvent / AIReportResult / SummaryReport
database.py              # summary_reports 表与保存/读取/缓存函数
utils/report_export.py   # Markdown / HTML / Excel 导出与结构化表格
app.py                   # 「综合分析报告」Tab、报告展示与导出按钮
services/demo.py         # 虚构演示样本与预置综合报告
tests/test_summary_analysis.py  # 8 项合成样本测试
tests/test_demo_mode.py  # 4 项演示模式与隔离测试
```

配置（`config.py` / `.env`）：

| 变量 | 用途 | 默认 |
|---|---|---|
| `SUMMARY_PROMPT_VERSION` | 综合报告 Prompt 版本，不硬编码在 Prompt 文本里 | `v1` |
| `SUMMARY_MAX_RECORDS` | 进入综合报告的最大证据数 | `20` |
| `SUMMARY_MAX_TEXT_CHARS` | 用户 Prompt 中证据材料最大字符数 | `16000` |
| `SUMMARY_MAX_EVENTS` | 保留的重点风险事件上限 | `6` |

综合报告复用第三阶段 LLM 客户端与模型配置，不新增数据源，也不自动随每次搜索调用模型。

## 3. 运行流程

```text
选择搜索批次
→ 过滤低相关/已排除内容
→ 生成 S01/S02 证据清单（记录 id + 原文链接）
→ 规则层轻量事件归纳（E01/E02 候选）
→ 调用模型输出结构化 JSON
→ Pydantic 校验 + 证据编号校验
→ 保存 SQLite 历史报告
→ 界面展示 + Excel/Markdown/HTML 导出
```

规则层事件归纳只按主风险类别和事件文本前缀分组，不做情感推断，也不补造事实。它的作用是为模型提供“候选事件组织方式”，最终报告仍以模型返回的、经过校验的 JSON 为准。

## 4. 证据编号与追溯

`build_evidence()` 按风险等级、证据充分度和时间排序，最多选取 `SUMMARY_MAX_RECORDS` 条记录，并生成：

- `S01`、`S02`：报告内唯一编号，超出 99 条时自然扩展为 `S100` 等。
- `record_id`：对应 SQLite `opinions.id`。
- `url`：检索结果中的原文链接，不由模型生成。
- `published_at` / `published_at_raw`：保留时间未知状态，不把未知时间当作当前时间。
- `quote`：优先使用已通过逐字校验的证据片段，其次使用事件概括、标题或摘要。
- 风险类别、风险等级、证据充分度、主体匹配、核实状态和 AI 分组。

Prompt 明确要求模型只能引用证据清单中的 Sxx 编号。`_validate_report_result()` 会删除不存在的编号，移除没有任何有效证据编号的事件，并把事件引用并入报告的 `evidence_refs`。Excel 与 Markdown/HTML 中均保留编号到原文链接的映射。

## 5. 结构化报告字段

`AIReportResult` 要求模型返回：

- `overall_summary`：综合舆情概述。
- `overall_risk_level`：总体风险等级，内部值 `high/medium/low/none/unknown`。
- `key_events`：重点风险事件数组，每项必须有 `evidence_refs`。
- `risk_category_analysis`：按风险类别的汇总分析。
- `accounting_implications`：跨事件的会计与审计关注事项。
- `due_diligence_suggestions`：进一步调查建议。
- `data_limitations`：数据覆盖及分析局限。
- `confidence_note`：确定性提示。
- `evidence_refs`：本报告实际使用的全部证据编号。

中文枚举会在 Pydantic 校验阶段映射为内部代码。模型输出结构不合法时最多重试一次，仍失败则返回明确 `failed` 状态，不生成替代性结论。

## 6. 数据库与缓存

新增 `summary_reports` 表，字段包括：

- `id`、`cache_key`、`run_id`、`company`、`created_at`。
- `model`、`prompt_version`、`status`、`error`。
- `report_json`、`evidence_json`、`warnings_json`、`notes_json`、`usage_json`。
- `input_record_count`、`analyzed_count`、`cache_hit`、`is_demo`。

提供函数：

- `save_summary_report(report)`
- `get_summary_report(report_id)`
- `get_latest_summary_for_run(run_id)`
- `get_cached_summary(cache_key)`
- `list_summary_reports(limit)`
- `delete_summary_report(report_id)`

缓存键包含 `run_id`、企业档案、证据清单、模型名和 Prompt 版本。命中缓存时不调用模型；用户勾选强制重新生成时绕过缓存并创建新的历史报告。演示模式报告不写入数据库。

## 7. 界面与导出

Streamlit 从四区域扩展为五区域，新增「AI 综合报告」Tab：

- 选择当前会话批次、演示批次或历史批次。
- 未配置模型时禁用实时生成按钮并提示原因；演示批次自动展示预置综合报告。
- 报告按企业风险简报呈现：企业名称、分析范围、数据来源、报告性质、样本口径、综合概述、重点风险事件、风险类别分布、结构化会计关注表、尽职调查建议、分析局限和证据映射。
- 会计关注表按关联事件、证据编号、风险类别、潜在会计影响和建议核实资料展示；Markdown/HTML 导出使用相同表格结构。

历史与导出页的 Excel 在存在报告时增加：

- `综合报告` 工作表：报告元信息、各章节文本与业务边界。
- `风险分布` 工作表：风险类别、证据数、重点事件数与综合分析。
- `会计关注` 工作表：事件与会计影响、核实资料的对应关系。
- `证据追溯` 工作表：`Sxx` → 原文链接 → 证据片段。
- `舆情结果` 工作表：原有舆情明细。

HTML 导出使用 `html.escape()` 转义外部文本，只接受 `http://` / `https://` 链接，避免把网页摘要当作可执行内容。

## 8. 测试情况

新增 `tests/test_summary_analysis.py` 的 8 项合成样本测试，覆盖：

1. `S01`/`S02` 编号与原文链接。
2. 规则层事件归纳与证据引用。
3. Prompt 外部文本隔离与证据清单输入。
4. 生成报告并从 SQLite 读取。
5. 缓存命中避免第二次模型调用。
6. 不存在的证据编号被移除。
7. 未配置模型时返回 `skipped`，不写入报告。
8. Markdown、HTML 和 Excel 导出，包括 HTML 转义和工作表结构。

完整回归：`python -m pytest tests -q` → **82 passed，0 failed，0 skipped**。这些测试使用合成数据、人工构造的模型响应与明确标记的预置演示数据，不代表真实模型业务验收。

演示模式补充说明：`services/demo.py` 生成 13 条虚构样本与 11 条证据，预置综合报告的 `S01`/`S02` 引用、风险类别分布和会计关注表均来自同一批样本；演示报告标记为 `is_demo=True`，不调用模型、不写入 SQLite，也不污染 AI 缓存。

## 9. 当前局限

1. 模型 API 已配置且连通性验证通过，但真实综合报告输出质量未验证。
2. 报告只使用标题与搜索摘要，没有读取完整原文。
3. 风险事件归纳是轻量规则分组，不是复杂的事件聚类或知识图谱。
4. 证据充分度与核实状态来自已有单条 AI 结果或规则字段，仍需人工核验。
5. 无真实历史报告；SQLite 新表结构通过临时数据库测试，未在真实业务数据上验证。
6. 未做批量真实付费调用，也未创建正式验收版本标签。

## 10. 后续验证建议

配置模型并明确预算后，先用 `scripts/check_llm.py` 验证连通性；再选一个已经完成单条 AI 分析的历史批次生成一次真实综合报告，人工检查：

- Sxx 编号是否都能打开对应原文。
- 辟谣、传闻和历史事件是否被误写成已证实事实。
- 会计关注事项是否表述为“进一步调查方向”。
- 数据局限是否清楚说明样本覆盖和分析依据。

真实验收通过后再考虑正式版本标签和作品集展示。
