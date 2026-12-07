# 简历项目描述 / Resume Descriptions

以下描述用于简历或面试自我介绍。所有数字仅来自当前代码和测试状态，不包含未经真实业务验证的准确率、效率提升或审计结论。

## 中文：简洁版

**舆情监控小程序 / Corporate Risk Monitor**｜个人项目，AI 辅助开发
Python · Streamlit · Pydantic · SQLite · Plotly · OpenAI 兼容接口 · pytest

- 面向企业风险线索初筛，将分散公开信息转化为可追溯的风险候选线索与尽职调查准备材料。
- 设计搜索、清洗、去重、时间解析、规则打标、AI 语义分析和综合报告的端到端流程。
- 建立 `S01`/`S02` 证据编号机制，将重点风险事件与原文链接、证据片段和核实状态对应。
- 将会计关注事项映射为潜在会计影响与建议核实资料，明确区分网络线索、AI 输出与审计结论。
- 实现无 API Key 可运行的虚构演示模式；82 项自动化测试通过，真实 API 已验证，按 Prototype 口径完成业务验收。

## 中文：详细版

**舆情监控小程序 / Corporate Risk Monitor**｜个人项目，会计场景 × AI 辅助编程
2026

- 从会计与尽职调查需求出发，设计企业风险线索初筛工具：输入企业名后，通过分层搜索、内容页粗筛、三层去重、时间解析和规则相关性，将原始公开信息整理为结构化候选线索。
- 使用 Pydantic 定义数据模型，接入 OpenAI 兼容接口完成单条语义分析，包括主体消歧、风险等级、证据充分度、会计关注事项和建议核实问题；通过结构化校验、证据片段校验和缓存提高可控性。
- 设计综合舆情报告模块，将重点风险事件、风险类别分布、会计/审计关注事项、尽调建议和分析局限整合为企业风险简报，并支持 Excel、Markdown、HTML 导出。
- 构建 Streamlit 五区域工作台，使用颜色 token 和浅色主题提升可读性；实现筛选、排序、详情折叠、状态提示和历史回看，避免页面切换重复触发 API 请求。
- 设计完整虚构演示案例：固定企业、13 条代表性样本、11 条预置单条分析和预置综合报告；演示模式不联网、不写库、不调用模型。
- 编写 82 项自动化测试，覆盖搜索数据处理、AI Mock、证据编号、演示隔离、界面布局和导出；真实搜索与模型接口已验证，按轻量化 Prototype 口径完成业务验收，不宣称量化准确率。

## English: Short Version

**Corporate Risk Monitor** | Personal project, AI-assisted development
Python · Streamlit · Pydantic · SQLite · Plotly · OpenAI-compatible API · pytest

- Built a lightweight prototype for preliminary corporate risk clue screening from public online information.
- Designed an end-to-end workflow covering search, cleaning, deduplication, time parsing, rule-based tagging, AI analysis, and comprehensive reporting.
- Implemented `S01`/`S02` evidence references linking risk events to original URLs, excerpts, and verification status.
- Mapped possible accounting concerns to requested verification materials while separating clues, AI output, and audit conclusions.
- Added a fully labelled fictional demo mode requiring no API key; 82 automated tests pass, real APIs are verified, and prototype-level business acceptance is complete.

## English: Detailed Version

**Corporate Risk Monitor** | Accounting use case × AI-assisted coding | 2026

- Translated an accounting due-diligence problem into a working prototype: enterprise-name input, layered web search, content-page filtering, three-layer deduplication, time parsing, rule-based relevance, and structured risk clues.
- Defined Pydantic models and integrated an OpenAI-compatible API for single-record semantic analysis, including entity disambiguation, risk classification, evidence sufficiency, accounting implications, and verification suggestions.
- Built a comprehensive reporting module that converts key risk events, risk-category distribution, accounting/audit concerns, due-diligence suggestions, and limitations into a professional brief with Excel, Markdown, and HTML exports.
- Developed a five-area Streamlit workbench with stable colour tokens, contrast fixes, filters, sorting, collapsed details, status messages, and history review without repeated API calls on page switches.
- Created a complete fictional demonstration case with a fixed company, 13 representative samples, 11 preset single-record analyses, and a preset report; demo mode makes no network calls, database writes, or model calls.
- Wrote 82 automated tests covering data processing, mocked AI analysis, evidence references, demo isolation, UI layout, and exports. Real APIs are verified and prototype-level business acceptance is complete; no quantified accuracy claim is made.
