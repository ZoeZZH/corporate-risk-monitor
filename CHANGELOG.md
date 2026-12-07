# 更新日志

> 版本号仅用于项目管理，不代表对应阶段已通过真实业务验收。
>
> 下方各历史版本条目保留当时状态；当前状态以文件顶部「当前版本」和最新 Unreleased 条目为准。
>
> 当前版本：**v1.0.0** — 轻量化 Prototype 正式发布，功能冻结；MIT 许可证。

## v1.0.0 — 2026-12-07（第七阶段 2/2：正式发布）

**Added**
- `LICENSE`：MIT 许可证。
- `docs/releases/v1.0.0.md`：英文 Release Notes，概述核心功能、业务价值、架构、验证状态与已知限制。

**Changed**
- `app.py`：界面版本从 `v1.0.0-rc` 正式标记为 `v1.0.0`。
- `README.md`、`README_CN.md`、`PROJECT_STATUS.md`、`docs/final-acceptance.md`：统一正式发布状态。
- 用户确认的公开策略：保留本地完整历史；首次公开仓库排除 `legacy/` 脚本，使用 GitHub noreply 作者信息，不重写本地历史。

**Validation**
- `python -m pytest tests -q`：82 passed，0 failed，0 skipped。
- 全部 185 个 Git blob：API Key、Token、Cookie、邮箱和本地绝对路径命中均为 0。
- 工作区密钥模式仅命中本地 `.env`；`.env` 未被跟踪。
- GitHub 仓库 `https://github.com/ZoeZZH/corporate-risk-monitor` 可只读访问，发布推送由本轮授权执行。

## 第七阶段 1/2 — 2026-12-07（GitHub 发布前安全审查）

**Changed**
- `docs/final-acceptance.md`：记录完整安全审查结论、依赖许可证、个人邮箱与 `legacy/` 发布建议。
- `PROJECT_STATUS.md`：新增第七阶段 1/2 状态与用户发布决策事项。
- `docs/portfolio/`：同步 `v1.0.0-rc`、82 项测试与验收状态；更新 `legacy/` 审查结论；说明历史截图版本标记。

**Validation**
- 工作区扫描：仅本地 `.env` 命中密钥模式；`.env` 被忽略且从未被跟踪。
- 全部 176 个 Git blob（含 2 个不可达 blob）：API Key、Token、Cookie、邮箱、本地绝对路径命中均为 0。
- 全部 11 次提交作者/提交者均使用同一个个人 Gmail；Git blob 内容中没有邮箱。
- `legacy/`：未发现凭证或验证码绕过代码；存在平台条款与误用风险，建议首次公开仓库排除脚本。
- Git 远程：未配置 `origin`；当前分支 `main` 无上游；未推送。

**User decisions（已在 v1.0.0 中确认）**
- 是否接受个人 Gmail 出现在完整历史中。
- 首次公开是否排除 `legacy/` 脚本并保留私有完整历史。
- 选择 MIT、Apache-2.0 等许可证；本轮未选择、未创建 `LICENSE`。

## v1.0.0-rc — 2026-12-07（第六阶段 3/3：最终业务验收与功能冻结）

**Accepted**
- 根据用户真实业务案例测试反馈和已有自动化、真实 API 验证记录，按轻量化 Prototype 口径完成最终业务验收。
- 当前未发现阻断性问题，项目进入 `v1.0.0-rc` 功能冻结；不创建正式 Release/Git Tag。

**Changed**
- `app.py`：界面版本从 `v0.5.1-dev` 同步为 `v1.0.0-rc`，关于项目页标明发布候选与功能冻结状态。
- `README.md`、`README_CN.md`、`docs/final-acceptance.md`、`PROJECT_STATUS.md`、`CODEBUDDY.md`、`docs/开发路线.md`、`docs/summary-analysis.md`、`docs/real-world-validation.md`：统一发布候选状态，并明确区分代码、测试、真实 API、用户人工体验与未验证事项。
- `README.md`、`README_CN.md`：新增安装启动、API 配置、修改 `.env` 后重启、端口占用、虚拟环境执行策略与付费脚本常见问题说明，并记录未来可选优化方向。
- `AGENTS.md`：同步当前项目边界与功能冻结状态。

**Remaining / Optional**
- C-01/C-02 与 6 条历史样本的逐项人工核验表、真实导出文件逐项检查、正常投资公告的新搜索复测均为发布前可选核验项，不构成本 RC 的代码阻断问题。
- 本轮未新增付费 API 请求，未推送 GitHub，未创建正式 Release/Git Tag。

## Unreleased — 2026-12-07（第六阶段 2/3：最终质量检查与必要修复）

**Fixed**
- `services/risk.py`：修复“本次投资不构成关联交易”及法规名称“交易与关联交易”导致的正常投资公告误判；仅对“关联交易”做窄范围否定/引用例外。
- `services/pipeline.py`：部分查询失败时汇总数据源状态为 `failed`，不再被后续成功查询覆盖；补充查询异常同步写入用户可见说明。
- `utils/report_export.py`：缓存命中的综合报告导出时标记为“缓存报告”，不再误标为模型新生成。

**Validation**
- 真实历史样本验证：对本地 39 条真实记录逐条比较新旧规则函数，只有“宁德时代全资子公司参与投资产业投资基金”公告从 `公司治理风险` 变为无风险标签；未修改真实数据库。
- `python -m pytest tests -q`：82 passed，0 failed，0 skipped；新增关联交易否定语境、法规名称引用、真实关联交易保留、部分失败状态与缓存报告性质回归测试。
- 未新增付费 API 请求，未修改 `.env` 或真实数据库。

**Known Issues**
- 旧真实批次中已保存的错误标签不自动重标，需后续新搜索复测。
- HTTP/LLM 内部重试未被计入界面“API 调用次数”，不影响业务结果但可能低估实际请求次数。
- 指定案例与导出文件的人工逐项核验表仍待用户填写；不创建正式验收标签。

## Unreleased — 2026-12-07（第六阶段 1/3 收尾：真实 API 连通性验证）

**Added**
- `tests/test_llm_client_params.py`：3 项请求体测试，验证千问兼容参数关闭思考/联网搜索且不影响其他模型服务。
- `docs/real-world-validation.md`：新增 API 接入问题表，记录旧博查密钥失效、端点误填、千问只填 Key、模型未开通等问题、原因与解决方法。
- `data/real_sample_investment.json`：用户本地真实博查样本，不纳入 Git；包含 5 条结果和正常投资公告案例。

**Changed**
- `config.py`：新增千问 OpenAI 兼容接口扩展参数配置；默认自动识别 `qwen` 模型或百炼域名。
- `ai_analysis/client.py`：HTTP 请求体顶层发送 `enable_thinking=false`、`enable_search=false` 以控制成本；其他模型可通过配置禁用这些字段。
- `.env.example`：补充千问扩展参数与综合报告输入上限模板，使用当前已验证的 DashScope 兼容地址与 `qwen3.7-flash` 示例。
- `PROJECT_STATUS.md`、`README.md`、`README_CN.md`、`docs/final-acceptance.md`、`docs/real-world-validation.md`、`docs/ai-analysis.md`、`docs/summary-analysis.md`、`docs/开发路线.md`、`CODEBUDDY.md`：同步区分 API 已配置、连通性验证成功和完整业务验收成功。

**Resolved**
- 博查旧密钥 HTTP 401 Invalid API KEY：用户更换有效密钥。
- 博查端点误填为 API Key 管理页：修正为 `https://api.bocha.cn/v1/web-search` 后真实搜索成功。
- 千问仅填 API Key 导致接口地址和模型名仍为 OpenAI 默认值：补齐 DashScope 兼容地址、`qwen3.7-flash` 与 `AI_ANALYSIS_ENABLED=true`。
- 千问 HTTP 403 `AccessDenied.Unpurchased`：阿里云账户充值/开通模型后，最小请求返回 HTTP 200。

**Known Issues**
- 真实 AI 单条分析、综合报告、历史保存、导出和人工核验尚未执行。
- 正常投资公告误判案例仍未进行真实 AI 对照，不得宣称已修复。
- 不创建正式验收标签，不推送 GitHub。

**Validation**
- `python -m pytest tests -q`：79 passed，0 failed，0 skipped。
- 真实 API：博查 2 次（第 1 次旧密钥 401，第 2 次修正后 `ok`、5 条结果）；千问 3 次（前 2 次模型未开通 403，账户开通后最小请求 200）。
- 千问成功请求：模型 `qwen3.7-flash`，返回 `ok`，输入 16、输出 1、合计 17 Token；未配置单价，不估算具体金额。
- 授权预算：博查 2/2 次、千问 3/5 次，未超用户授权上限；本轮收尾未重复付费调用。

## v0.5.3-dev

### 2026-12-07（第五阶段 3/3：GitHub 作品集与项目展示材料）

**Added**
- `README.md`：英文版项目说明，面向 GitHub 展示，突出会计背景、AI 辅助编程、业务痛点、功能、截图、架构、会计价值、迭代过程和验证边界。
- `README_CN.md`：中文版项目说明，与英文 README 互相链接。
- `docs/portfolio/`：作品集材料索引、实际演示模式截图清单、Mermaid 架构图、旧版 Playwright 与新版 AI 工具对比、设计取舍、60–90 秒视频脚本、中英文简历描述。
- `docs/portfolio/screenshots/`：4 张由 Playwright 从本地演示模式自动采集并人工查看的真实运行截图。
- `scripts/capture_portfolio_screenshots.py`：可复现的演示截图采集脚本，不触发真实 API。
- `docs/final-acceptance.md`：真实 API、案例验证、人工核验、端到端验收和 GitHub 公开发布前检查清单。

**Changed**
- 项目状态、更新日志、开发路线、AGENTS 与 CODEBUDDY 同步到第五阶段 3/3 完成状态。
- README 入口改为英文主 README + 中文 README_CN 双版本。
- 明确区分用户初步查看、自动化测试通过和真实业务验收。

**Known Issues**
- 真实 API、真实模型、指定案例和人工核验仍未完成，不得标记正式 v1.0.0。
- 正常投资公告被误判为公司治理风险的问题仍记录为待修复案例。
- Git 提交作者邮箱与 `legacy/` 旧脚本公开前需用户确认；未推送、未公开仓库。

**Validation**
- `python -m pytest tests -q`：76 passed，0 failed，0 skipped。
- Playwright 自动截图成功，截图内容已人工查看，均包含虚构/预置演示标记。
- 当前文件未发现硬编码密钥；Git 历史未发现 `sk-`/Bearer 模式；`.env`、数据库和真实样本未被 Git 跟踪。
- Streamlit 健康端点 `HTTP 200: ok`。

## v0.5.2-dev

### 2026-12-07（第五阶段 2/3：演示模式与报告展示优化）

**Added**
- `services/demo.py`：固定虚构企业「云澜智造科技有限公司」、13 条代表性虚构样本、11 条预置单条语义分析示例和 `build_demo_summary_report()`。
- `start.bat`：Windows 一键启动脚本，检查依赖后打开本地页面。
- `tests/test_demo_mode.py`：4 项演示模式测试，覆盖样本构成、证据/事件一致性、无 API/无数据库写入和导出内容一致性。
- 综合报告新增「分析范围」「数据来源」「报告性质」元信息，以及结构化「风险类别分布」「会计及审计关注事项」表格。

**Changed**
- 演示模式无需 API Key 即可完整体验搜索结果展示、筛选、单条分析详情、综合报告与文件导出。
- 综合报告界面改为企业风险简报式阅读体验；会计关注事项按关联事件、证据编号、风险类别、潜在会计影响和建议核实资料展示。
- Excel 导出新增「风险分布」「会计关注」工作表；Markdown/HTML 与界面保持一致的章节和表格结构。
- README 增加无密钥演示操作流程与 `start.bat` 使用说明；`.env.example` 增加演示模式提示。

**Fixed**
- 演示样本补充稳定 `demo-<key>` 记录 ID，确保 `S01`/`S02` 证据编号、重点事件引用和会计关注表一致。
- 演示查询日志补齐 `layer/text/status/result_count/elapsed_ms` 字段，避免界面渲染异常。

**Known Issues**
- 演示内容全部为虚构示例，`example.com` 链接不可用于事实核验。
- 未执行真实付费 API 测试和真实业务样本人工核验。
- 第五阶段 3/3 作品集材料尚未开始。

**Validation**
- `python -m pytest tests -q`：76 passed，0 failed，0 skipped。
- AppTest 实际运行演示模式：13 条样本、11 条预置分析、11 条证据、5 个重点事件；真实搜索和实时综合报告函数均未被调用。
- 临时数据库检查：`search_runs`、`opinions`、`summary_reports`、`ai_analysis_cache` 均为 0 行。
- Streamlit 健康端点：`HTTP 200: ok`，并在 IDE 内置浏览器打开预览。

## v0.5.1-dev

### 2026-12-07（5.1 补充修复：文字对比度与主题适配）

**Root Cause**
- 上一轮自定义 CSS 固定了白色/浅色背景，但没有显式覆盖所有 Streamlit 组件的前景色；侧边栏、说明文字、标签、占位数、状态提示等仍继承系统/Streamlit 主题色。
- 操作系统或浏览器深色模式会让部分组件使用浅色文字，叠加在自定义浅色面板上，造成「浅字贴浅底」。
- 图表颜色分散硬编码，坐标轴与图例未统一指定可读颜色。

**Added**
- `.streamlit/config.toml`：默认强制浅色主题，固定主色、背景色、次级背景色和正文颜色。
- `tests/test_app_ui.py`：新增 2 项主题与可读性回归测试，验证浅色主题配置和颜色 token 声明。

**Changed**
- `app.py` 建立统一 `COLOR_TOKENS`，涵盖 primary/secondary/muted text、panel background、border、风险红、警告橙、语义状态色与图表序列色。
- 显式设置侧边栏、标题、说明文字、表单标签、占位提示、指标卡、折叠面板、Tabs、按钮、状态提示、DataFrame 和图表容器的前景色。
- Plotly 图表统一使用主题 token 设置标题、正文、坐标轴、刻度和图例颜色；饼图颜色序列改为统一 token。
- `.gitignore` 允许提交 `.streamlit/config.toml`，继续忽略 `.streamlit/secrets.toml`。

**Fixed**
- 修复深色系统环境下浅色面板继承浅色文字导致的低对比度问题。
- 修复辅助说明、标签、占位提示和状态提示颜色过浅的问题。
- 修复图表标题、图例和坐标轴在不同主题下可读性不一致的问题。

**Known Issues**
- 应用默认采用稳定浅色主题，不跟随系统深色模式自动切换；这是为保证作品展示可读性作出的取舍。
- 浏览器截图 CLI 仍不可用，本轮通过 AppTest、Streamlit 配置检查、健康端点和 IDE 预览完成验证。

**Validation**
- `python -m pytest tests -q`：72 passed，0 failed，0 skipped。
- `python -m streamlit config show`：确认 `base = "light"`、`textColor = "#172B4D"`、`backgroundColor = "#F4F6F8"`。
- Streamlit 健康端点：`HTTP 200: ok`，并在 IDE 内置浏览器打开预览。

### 2026-12-07（第五阶段 1/3：UI/UX 界面与交互优化）

**Added**
- `tests/test_app_ui.py`：4 项界面回归测试，覆盖五个主区域、高级设置折叠、当前批次数据隔离、Dashboard 候选线索口径和舆情列表默认列。

**Changed**
- `app.py`：重排为「舆情监控 / 综合分析报告 / 历史记录 / 系统配置 / 关于项目」五个主区域，采用深海军蓝、白色和浅灰色的金融工作台样式。
- 舆情监控区域整合搜索表单、Dashboard 指标、风险主题/来源/时间图表与舆情列表；高级搜索设置默认折叠。
- Dashboard 增加原始搜索结果、去重后候选、高相关、风险候选线索、AI 已分析、待分析、待核实等口径；规则匹配结果统一表述为候选线索。
- 舆情列表默认仅展示标题、来源、发布时间、简短摘要、风险标签、分析状态和原文链接；AI 详情默认折叠。
- 无当前批次时只读取最近一次历史批次，避免不同搜索任务的数据混合；筛选、排序和页面切换不触发 API 请求。
- 系统配置页集中展示搜索 API、LLM API、模型、数据路径和风险主题体系；关于项目页展示项目背景、业务价值与版本边界。

**Fixed**
- 搜索 API 未配置、数据源失败、正常无结果、规则候选与 AI 分析状态在界面中分别提示。
- 移除跨批次混合读取旧逻辑，避免 Dashboard 与列表显示不同搜索任务的数据。

**Known Issues**
- 未执行真实付费 API 测试和真实业务样本人工核验。
- 浏览器截图 CLI 未安装，本轮通过 AppTest、Streamlit 健康端点和 IDE 预览完成界面检查。
- 第五阶段 2/3 案例测试与 3/3 作品集材料尚未开始。

**Validation**
- `python -m pytest tests -q`：70 passed，0 failed，0 skipped。
- Streamlit 健康端点：UI 优化后重启返回 `HTTP 200: ok`，并在 IDE 内置浏览器打开预览。
- AppTest：四个界面回归测试通过；无真实 API 请求。

## v0.4.0-dev

### 2026-12-07（第四阶段：AI 舆情总结与会计业务分析）

**Added**
- `ai_analysis/summary.py`、`ai_analysis/summary_prompts.py`：证据编号、轻量事件归纳、结构化综合报告 Prompt、模型调用与校验。
- `models.py`：新增 `SummaryEvidence`、`RiskEvent`、`AIReportResult`、`SummaryReport`。
- `database.py`：新增 `summary_reports` 表与保存、读取、按批次查询、缓存查询函数。
- `utils/report_export.py`：综合报告 Excel / Markdown / HTML 导出。
- `app.py`：新增「AI 综合报告」Tab、报告生成按钮、报告展示与下载入口；历史 Excel 增加报告工作表。
- `tests/test_summary_analysis.py`：8 项合成样本测试。
- `docs/summary-analysis.md`：第四阶段设计与验证边界说明。

**Changed**
- 综合报告按需生成，不随每次搜索自动调用模型；复用现有 LLM 客户端和模型配置。
- Excel 导出在存在报告时包含「综合报告」「证据追溯」工作表。
- `PROJECT_STATUS.md`、`README.md`、`docs/开发路线.md`、`.env.example` 同步更新第四阶段状态与可选输入上限配置。

**Fixed**
- 无既有业务功能重构；报告引用不存在的 `Sxx` 编号或无证据事件会在校验阶段被移除并记录告警。

**Known Issues**
- `LLM_API_KEY` 仍未配置，真实模型输出质量未验证。
- 未执行真实搜索 → AI 分析 → AI 综合报告 → 导出的端到端验收。
- 报告只基于标题、搜索摘要和已有单条 AI 结果，未读取完整原文。
- 未创建正式验收版本标签；GitHub 远端仍未配置，未推送代码。

**Validation**
- `python -m pytest tests -q`：66 passed，0 failed，0 skipped；全部为合成/Mock 测试。
- Streamlit 健康端点：第四阶段代码修改后返回 `HTTP 200: ok`。
- 导出测试：Excel 工作表、Markdown/HTML 内容、`S01` 证据编号和 HTML 转义均通过合成样本验证。
- 真实 API：未执行付费请求；`LLM_CONFIGURED=False` 继续记录为待验证事项。

## v0.3.0-dev

### 2026-12-07（真实业务验证准备，受阻）

**Added**
- `docs/real-world-validation.md`：记录真实接口预算、授权边界、端到端验收矩阵、规则/AI 对照表、人工核验清单与 GitHub 展示规划。

**Changed**
- 更新 `PROJECT_STATUS.md`：明确第三阶段尚未通过真实业务验收，继续使用 `v0.3.0-dev`。
- 更新 `README.md`、`docs/开发路线.md` 的文档入口与阶段状态说明。

**Fixed**
- 无核心业务代码修复。

**Known Issues**
- `LLM_API_KEY` 未配置；真实 AI 模型调用受阻。
- 用户尚未明确授权本轮付费 API 请求，因此未执行真实搜索或 AI 调用。
- 博查 API Key 曾暴露，建议轮换后验证。
- 「欧洲宁德时代」「李宁」样本尚未完成真实 AI 分析。
- 6 条样本人工核验仍待用户完成。
- GitHub 远端尚未配置，未推送代码。

**Validation**
- `python -m pytest tests -q`：58 passed，0 failed，0 skipped。
- `python scripts/check_llm.py`：退出码 2，提示未配置模型密钥。
- `python scripts/check_provider.py --help`：参数与预算控制选项正常。
- Git 历史扫描：未发现真实密钥进入提交；`.env` 与 `data/` 未被跟踪。
- 真实 API 测试：未执行，标记为受阻。

### 2026-12-07（项目维护）

**Added**
- `PROJECT_STATUS.md`：项目上下文恢复与状态跟踪文档。
- `AGENTS.md`：不依赖特定 AI 工具的通用开发指南。
- `.codebuddy/rules/project-workflow.md`：CodeBuddy 项目级开发规则。
- `CHANGELOG.md`：重要版本变化记录。
- 本地 Git 仓库与基准版本标签（提交信息见 Git 历史）。

**Changed**
- 更新 `README.md`，补充项目管理文档入口与 Git 使用说明。
- 更新 `docs/开发路线.md`，使阶段状态与实际代码一致。
- 完善 `.gitignore`，排除密钥、数据库、日志、缓存、浏览器数据与本地导出文件。

**Fixed**
- 无核心业务代码修复。

**Known Issues**
- `LLM_API_KEY` 未配置，真实 AI 分析尚未验证。
- 博查 API Key 曾暴露，建议轮换后重新验证。
- 数据库为空，真实端到端流程和人工核验尚未完成。
- AI 舆情总结与企业整体风险评分尚未实现。

**Validation**
- `python -m pytest tests -q`：58 passed，0 failed，0 skipped。
- Streamlit 健康端点：`HTTP 200 ok`。
- AppTest 演示模式：0 异常，演示数据未入库。
- 临时数据库导出验证：CSV/Excel 下载按钮正常，0 异常。

### 2026-11-28（历史记录补录；来源：docs/ai-analysis.md 与代码文件日期）

**Added**
- `ai_analysis/` 模块：独立 Prompt、OpenAI 兼容客户端、结构化 JSON 校验、证据片段校验、缓存与失败降级。
- AI 分析字段写入 `models.py`、`database.py`、`services/pipeline.py`、`app.py` 与导出流程。
- `scripts/check_llm.py`：模型接口连通性测试脚本。
- `tests/test_ai_analysis.py`：19 项 AI 合成样本测试。
- `docs/ai-analysis.md`：AI 模块设计说明。

**Changed**
- 搜索流程在规则筛选后增加 AI 语义分析层。
- 结果按 AI 分组、风险等级、相关性与时间排序。
- 界面增加 AI 开关、企业档案输入、分析进度、分组筛选与单条重新分析。

**Fixed**
- 高潜在风险但证据不足的内容不再直接标为重点线索，改为「待人工确认」。
- 修正趋势图中时间状态标签不一致的问题。

**Known Issues**
- 真实模型调用未验证。
- 「欧洲宁德时代」「李宁」样本尚未进行 AI 分析。
- 人工核验仍未完成。

**Validation**
- 当时报告：58 passed，0 failed，0 skipped。
- 全部为合成/Mock 测试，未调用真实模型。

## v0.2.0

### 日期：历史记录补录（约 2026-11-28，未见 Git 提交记录，日期无法进一步确认）

**Added**
- 博查 Web Search API 真实适配器，含超时、有限重试、错误码识别。
- 分层查询构造、补充检索与 API 调用预算控制。
- 平台内容 ID / 规范化 URL / 相似文本三层去重。
- URL 内容页粗筛与链接状态尽力检查。
- 相对时间、Unix 时间戳、仅月日等时间解析能力。
- 原始来源平台与获取渠道分字段保存。
- `scripts/check_provider.py`、`docs/search-quality.md`。

**Changed**
- 根据真实 API 响应将字段映射修正为 `data.webPages.value`。
- 微博、知乎、微信公众号、新闻媒体等平台按域名正确标记。
- 时间未知内容默认不混入严格时间范围。
- 相关性规则改为高相关 / 待确认 / 低相关三级。

**Fixed**
- 旧解析器无法读取真实响应导致零结果的问题。
- 401/403/429 等业务码被误判为成功的问题。
- 小红书首页、商品页等非具体内容被当作舆情的问题。

**Known Issues**
- 知乎公开索引覆盖不足；小红书、抖音覆盖不稳定。
- 部分原文需要登录或本地无法访问。
- 6 条搜索样本待人工核验。

**Validation**
- 当时报告：39 passed，0 failed，0 skipped。
- 历史文档记录曾完成真实 API 连通性测试与平台覆盖测试；本轮未重复调用。

## v0.1.0

### 日期：历史记录补录（约 2026-11-28，未见 Git 提交记录，日期无法进一步确认）

**Added**
- Python + Streamlit 轻量化项目骨架。
- `config.py`、`models.py`、`database.py`、`app.py`。
- HTTP 搜索适配器接口、时间窗口解析、查询构造。
- 8 类风险规则词表、三层去重、SQLite 历史记录。
- CSV/Excel 导出、演示模式、日志与 Pytest 测试。
- 旧版 Playwright 脚本归档到 `legacy/`。

**Changed**
- 从旧版单文件 Playwright 脚本重建为模块化 Prototype。

**Fixed**
- 旧项目强依赖登录、页面结构易变、强制每条取 3 条、无时间字段等问题。

**Known Issues**
- 尚未接入真实搜索 API 与 AI 语义分析。
- 搜索准确性仍依赖规则。

**Validation**
- 当时报告：22 passed，0 failed，0 skipped。
- Streamlit 可正常启动。
