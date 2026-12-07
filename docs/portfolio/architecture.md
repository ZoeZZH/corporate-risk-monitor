# Architecture Diagrams / 架构图

以下 Mermaid 图基于当前仓库真实代码结构，不包含未实现模块。

## 1. 端到端业务流程

```mermaid
flowchart LR
    A[用户输入: 企业名/别名/时间/风险/来源] --> B[SearchRequest]
    B --> C[services/query_builder.py 分层查询]
    C --> D[providers/bocha.py Web Search API]
    D --> E[services/cleaner.py URL 与内容页粗筛]
    E --> F[services/dedupe.py 三层去重]
    F --> G[utils/date_parser.py 时间解析与筛选]
    G --> H[services/relevance.py 规则相关性与风险打标]
    H --> I{AI 开关与密钥?}
    I -- 是 --> J[ai_analysis/service.py 单条分析]
    J --> K[ai_analysis/client.py OpenAI 兼容接口]
    J --> L[(SQLite ai_analysis_cache)]
    I -- 否 --> M[保留规则候选线索]
    J --> N[models.SearchRun]
    M --> N
    N --> O[app.py Streamlit 工作台]
    O --> P[ai_analysis/summary.py 综合报告]
    P --> Q[(SQLite summary_reports)]
    O --> R[utils/report_export.py CSV/Excel/Markdown/HTML]
```

## 2. 演示模式隔离路径

```mermaid
flowchart TD
    A[演示模式勾选] --> B[services/demo.py build_demo_run]
    B --> C[13 条虚构样本]
    C --> D[11 条预置单条语义分析]
    D --> E[界面展示/筛选/导出]
    C --> F[build_demo_summary_report]
    F --> G[11 条 Sxx 证据]
    G --> H[5 个重点风险事件]
    H --> I[风险分布与会计关注表]
    I --> E
    B -.不调用.-> X[providers/bocha.py]
    F -.不调用.-> Y[ai_analysis/client.py]
    B -.不写入.-> Z[(SQLite)]
```

## 3. 综合报告数据结构

```mermaid
classDiagram
    class SearchRun {
        +id
        +company
        +records
        +metrics
        +provider_status
        +notes
        +is_demo
    }
    class OpinionRecord {
        +id
        +title
        +url
        +risk_categories
        +analysis_status
        +evidence_quotes
        +accounting_implications
    }
    class SummaryReport {
        +id
        +run_id
        +company
        +status
        +is_demo
        +usage
        +notes
    }
    class AIReportResult {
        +overall_summary
        +overall_risk_level
        +key_events
        +risk_category_analysis
        +accounting_implications
        +due_diligence_suggestions
        +data_limitations
    }
    class SummaryEvidence {
        +evidence_id
        +record_id
        +url
        +quote
        +risk_level
        +verification_status
    }
    class RiskEvent {
        +event_id
        +title
        +evidence_refs
        +risk_level
        +accounting_implications
        +suggested_verification
    }
    SearchRun "1" *-- "many" OpinionRecord
    SummaryReport "1" *-- "1" AIReportResult
    SummaryReport "1" *-- "many" SummaryEvidence
    AIReportResult "1" *-- "many" RiskEvent
    RiskEvent "many" --> "many" SummaryEvidence : Sxx evidence_refs
```

## 4. 导出一致性

```mermaid
flowchart LR
    A[SummaryReport] --> B[report_summary_frame]
    A --> C[report_risk_frame]
    A --> D[report_accounting_frame]
    A --> E[report_evidence_frame]
    B --> F[Excel 综合报告]
    C --> G[Excel 风险分布]
    D --> H[Excel 会计关注]
    E --> I[Excel 证据追溯]
    A --> J[Markdown 简报]
    A --> K[HTML 简报]
```
