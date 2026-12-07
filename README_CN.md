# 舆情监控小程序

[English version](README.md)

一个面向企业风险线索初筛的本地轻量化 Prototype。项目由会计学专业学生通过 AI 辅助编程完成，核心目标是展示如何把一个商业问题——「分散的公开信息能否支持初步风险识别与尽职调查准备？」——转化为可运行的技术方案。

> **重要边界**：网络舆情只是辅助性风险线索，不等同于已证实事实、充分适当的审计证据或正式审计结论。本项目不是商业级舆情系统，也不承诺完整覆盖抖音、小红书或整个互联网。

**当前状态：`v1.0.0` 正式轻量级 Prototype 发布，功能已冻结。** 用户已用真实业务案例测试并对 Prototype 效果表示满意。发布说明见 [`docs/releases/v1.0.0.md`](docs/releases/v1.0.0.md)。

仓库：`https://github.com/ZoeZZH/corporate-risk-monitor`。公开分发不包含本地密钥、数据库、日志、真实业务样本和旧版 Playwright 脚本。

## 业务痛点与解决方案

| 业务痛点 | Prototype 回应 |
|---|---|
| 公开信息分散在新闻、论坛和社交平台 | 使用搜索 API 与分层查询收集候选记录 |
| 搜索结果包含同名主体、导航页和无关内容 | URL 校验、内容页粗筛、三层去重、企业相关性规则 |
| 原始帖子难以转化为会计视角的风险线索 | 使用兼容 OpenAI 的接口生成结构化单条分析与综合报告 |
| 结论容易被过度解读 | 要求证据片段、`S01`/`S02` 追溯、核实状态和局限说明 |
| 展示时可能没有 API Key | 提供明确标记的虚构演示模式，不联网、不写入数据库 |

本项目强调的不只是代码，也包括业务抽象：定义风险类别、区分线索与证据、把会计关注事项转化为待索取资料清单，并保留证据追溯链。

## 核心功能

- **搜索与处理**：企业名、别名、时间范围、风险类别、来源选择、分层查询、URL 规范化、内容页粗筛、三层去重和时间解析。
- **规则初筛**：8 类风险主题、三级相关性、官方回应处理、同名主体排除；规则结果统一表述为候选线索。
- **AI 语义分析**：兼容 OpenAI 接口、结构化 JSON 校验、主体消歧、风险等级、证据充分度、会计关注事项、核实建议、缓存、失败降级和手动重新分析。
- **综合报告**：由用户按需生成企业风险简报，包含概述、重点事件、风险类别分布、会计/审计关注事项、尽调建议、分析局限和 `S01`/`S02` 证据引用。
- **工作台界面**：舆情监控、综合分析报告、历史记录、系统配置、关于项目五个区域，深海军蓝金融分析风格。
- **历史与导出**：SQLite 历史、AI 缓存、CSV/Excel/Markdown/HTML 导出；Excel 含「综合报告」「风险分布」「会计关注」「证据追溯」等工作表。
- **演示模式**：固定虚构企业「云澜智造科技有限公司」，13 条代表性虚构样本、11 条预置单条分析、一份预置综合报告，无需 API Key。

## 实际运行截图

以下截图均来自本地演示模式，仅包含虚构数据，不代表真实搜索结果或实时 AI 输出。

![演示 Dashboard](docs/portfolio/screenshots/02-demo-dashboard.png)

![演示综合报告](docs/portfolio/screenshots/03-demo-report.png)

![演示证据事件](docs/portfolio/screenshots/04-demo-report-event.png)

截图清单与重拍步骤见 [`docs/portfolio/screenshots/README.md`](docs/portfolio/screenshots/README.md)。

## 技术架构与业务流程

```mermaid
flowchart LR
    A[企业名称与筛选条件] --> B[搜索请求构造]
    B --> C{是否配置博查 API?}
    C -- 是 --> D[博查 Web Search 适配器]
    C -- 否 --> E[演示模式-虚构预置]
    D --> F[URL 校验与内容页粗筛]
    E --> F
    F --> G[三层去重]
    G --> H[时间解析与筛选]
    H --> I[规则相关性与风险打标]
    I --> J{是否启用并配置 AI?}
    J -- 是 --> K[单条 AI 分析与缓存]
    J -- 否 --> L[规则候选线索]
    K --> M[Streamlit 工作台]
    L --> M
    M --> N[用户按需生成综合报告]
    N --> O[SQLite 历史与导出]
```

详细 Mermaid 图见 [`docs/portfolio/architecture.md`](docs/portfolio/architecture.md)。

## 会计与尽职调查价值

项目不替代专业判断，其价值在于把审查过程结构化：

- 将舆情线索映射到应收账款、应付账款、职工薪酬、收入预测、存货减值、持续经营等可能受影响的会计领域。
- 把关注事项转化为具体资料请求，例如账龄表、银行流水、供应商对账单、合同、工资记录和停产记录。
- 明确区分未核实的网络说法、官方澄清、规则候选线索、AI 输出和人工核验结论。
- 形成可追溯的辅助简报，服务于尽职调查准备阶段，而不是形成结论本身。

## 开发迭代过程

1. **基础阶段**：Streamlit、数据模型、SQLite、时间解析、去重与测试。
2. **真实搜索阶段**：博查适配器、查询策略、字段映射、错误处理和搜索质量文档。
3. **AI 分析阶段**：兼容 OpenAI 的客户端、结构化校验、证据检查、缓存、界面与数据库接入。
4. **综合报告阶段**：事件归纳、`S01`/`S02` 证据编号、Pydantic 报告模型、历史报告、界面与导出。
5. **展示准备阶段**：金融工作台 UI、对比度与主题修复、完整虚构演示、专业报告排版、作品集材料与最终验收清单。

## 测试与验证情况

- `python -m pytest tests -q`：**82 passed，0 failed，0 skipped**。
- 测试使用合成数据、Mock 响应和明确标记的预置演示数据。
- AppTest 验证布局、批次隔离、演示模式隔离、Dashboard 口径、列表默认列和颜色 token。
- Streamlit 健康端点返回 `HTTP 200: ok`。
- API 连通性已验证：真实博查搜索返回 5 条结果，千问最小请求返回 HTTP 200、Token 17；这只证明接口可用，不代表业务输出正确。
- 用户已用真实业务案例测试并对 Prototype 效果满意，据此项目完成 **`v1.0.0` 正式发布**。
- API 连通性和整体使用体验在 Prototype 层面通过验收；逐项样本核验、真实导出文件检查和「欧洲宁德时代」「李宁」核验表属于可选后续核验，不宣称商业级或量化准确率。

完整验收状态与发布前检查见 [`docs/final-acceptance.md`](docs/final-acceptance.md)。

## 快速启动与演示模式

环境要求：Python 3.10+（推荐 3.11–3.13）。

```powershell
cd "path/to/corporate-risk-monitor"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Windows 用户也可双击 `start.bat`。

**无需 API Key 体验演示模式**：

1. 打开 `http://localhost:8501`。
2. 输入任意企业名。
3. 勾选「演示模式」。
4. 点击「开始搜索」。
5. 查看 Dashboard、筛选、预置单条分析、综合报告和文件导出。

演示模式不联网、不调用模型、不写入 SQLite、不污染 AI 缓存；所有链接指向 `example.com`。

如需真实搜索或 AI 分析，复制 `.env.example` 为 `.env`，填写密钥后重启。切勿提交 `.env`。

## 配置与常见问题

| 问题 | 原因 | 处理方法 |
|---|---|---|
| 演示模式正常，真实搜索提示未配置 API | 密钥只从 `.env` 读取 | 复制 `.env.example` 为 `.env`，填写 `BOCHA_API_KEY` 后重启 Streamlit |
| AI 分析未启用 | `.env` 未启用模型 | 设置 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL` 和 `AI_ANALYSIS_ENABLED=true`，然后重启 |
| 博查返回 HTTP 401 | `BOCHA_API_KEY` 缺失、过期或无效 | 更换 `.env` 中的密钥，并使用官方端点 `https://api.bocha.cn/v1/web-search` |
| 千问返回 HTTP 403 `AccessDenied.Unpurchased` | 账户未开通或未获得该模型使用资格 | 检查阿里云百炼余额和模型开通状态；无需更换端点或模型名 |
| 修改 `.env` 后页面仍使用旧配置 | 配置在 Streamlit 进程启动时加载；刷新页面只会重跑页面脚本 | 在终端按 `Ctrl+C` 停止 Streamlit；若用 `start.bat` 启动则关闭对应命令行窗口，再运行 `streamlit run app.py` |
| `8501` 端口被占用，或页面显示其他项目 | 默认端口已有 Streamlit 进程 | 停止旧进程，或运行 `streamlit run app.py --server.port 8502`，再打开 `http://localhost:8502` |
| PowerShell 禁止激活虚拟环境 | 执行策略限制本地脚本 | 当前会话运行 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`，或直接用 `.\.venv\Scripts\python.exe -m streamlit run app.py` |
| 依赖导入失败 | 虚拟环境或依赖缺失 | 运行 `python -m venv .venv`，激活后执行 `pip install -r requirements.txt` |

`scripts/check_provider.py` 和 `scripts/check_llm.py` 会发起真实 API 调用并可能产生费用；未获授权时不要运行。

## 已知局限

- Prototype 已通过用户整体业务验收，但逐项样本核验和发布前导出文件检查未在本轮完成。
- 抖音/小红书完整覆盖无法保证；历史测试发现导航页、登录墙与不可达链接。
- 曾观察到正常投资公告因“不构成关联交易”被误判；现已增加窄范围否定语境例外和回归测试，旧批次不自动重标，待新搜索复测。
- 风险类别仍是轻量化规则原型，可继续改进。
- 尚未实现企业整体风险评分和自动预警。
- `legacy/` 保留三个旧版 Playwright 脚本；公开发布前仍需单独审查。

## 未来可选优化方向

以下方向不属于当前功能冻结范围：

- 扩展数据源覆盖，改进登录墙、导航页和不可达链接的处理。
- 基于更多经人工核验的真实样本优化规则类别。
- 在形成可解释的评分方法后，再考虑企业整体风险评分与预警。
- 为指定案例和导出文件建立可复用的标准化人工核验表。
- 若 Prototype 需要分发到其他机器，再考虑固定虚拟环境或一键安装脚本。

## 文档入口

- [`README.md`](README.md) — 英文版本。
- [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — 当前状态，最重要的上下文文件。
- [`CHANGELOG.md`](CHANGELOG.md) — 版本变化。
- [`AGENTS.md`](AGENTS.md) — 开发规则。
- [`docs/final-acceptance.md`](docs/final-acceptance.md) — 最终验收清单。
- [`docs/portfolio/README.md`](docs/portfolio/README.md) — 作品集材料索引。
- [`docs/real-world-validation.md`](docs/real-world-validation.md) — 真实接口验证状态与预算。
- [`docs/summary-analysis.md`](docs/summary-analysis.md) — 综合报告设计。
