# Corporate Risk Monitor

[中文版本](README_CN.md)

A lightweight local prototype for **public-opinion-based corporate risk clue screening**. It helps an accounting student demonstrate how a business question — *“Can scattered online information support preliminary risk identification and due diligence preparation?”* — can be translated into a working technical solution with AI-assisted coding.

> **Important boundary**: Online public opinion is only an auxiliary risk clue. It is not verified fact, sufficient appropriate audit evidence, or a formal audit conclusion. This project is not a commercial monitoring system and does not claim complete coverage of Douyin, Xiaohongshu, or the whole internet.

**Current status: `v1.0.0` — final lightweight Prototype release, feature frozen.** The user has tested real business cases and reported satisfaction with the prototype. See [`docs/releases/v1.0.0.md`](docs/releases/v1.0.0.md) for release notes.

Repository: `https://github.com/ZoeZZH/corporate-risk-monitor`. The public distribution excludes local keys, databases, logs, real business samples, and legacy Playwright scripts.

## Why this project exists

| Business pain point | Prototype response |
|---|---|
| Public information is scattered across news, forums, and social platforms | Uses a web-search API and a layered query strategy to collect candidate records |
| Search results contain homonyms, navigation pages, and irrelevant content | Applies URL checks, content-page filtering, three-layer deduplication, and enterprise relevance rules |
| Raw posts are hard to interpret from an accounting perspective | Uses an LLM-compatible interface to produce structured single-record analysis and a comprehensive risk brief |
| Conclusions can easily be overstated | Requires evidence excerpts, `S01`/`S02` traceability, verification status, and explicit limitations |
| A real API may be unavailable during a demo | Provides a fully labelled fictional demo mode that makes no network calls and writes no database rows |

The project was developed iteratively by an accounting-major student using AI-assisted programming. The focus is not only the code, but also the reasoning: defining risk categories, distinguishing clues from evidence, mapping possible audit concerns to documents to request, and preserving traceability.

## Core features

- **Search and processing**: enterprise name, aliases, time presets, risk categories, source selection, layered queries, result limits, URL normalization, content-page filtering, deduplication, and time parsing.
- **Rule-based screening**: eight risk categories, three-level relevance, official-response handling, homonym exclusion, and candidate-clue wording instead of confirmed-fact wording.
- **AI semantic analysis**: OpenAI-compatible client, structured JSON validation, entity disambiguation, risk level, evidence sufficiency, accounting implications, verification suggestions, caching, failure degradation, and manual re-analysis.
- **Comprehensive report**: user-triggered enterprise risk brief with overview, key events, risk-category distribution, accounting/audit concerns, due-diligence suggestions, limitations, and `S01`/`S02` evidence references.
- **Workbench UI**: five areas — monitoring, comprehensive report, history, system configuration, and about — in a navy/white/light-grey financial analysis style.
- **History and export**: SQLite history, AI cache, CSV/Excel/Markdown/HTML exports. Report Excel contains `综合报告`, `风险分布`, `会计关注`, `证据追溯`, and record sheets.
- **Demo mode**: fixed fictional company `云澜智造科技有限公司`, 13 representative fictional samples, 11 preset single-record analyses, and one preset comprehensive report. No API key required.

## Actual running screenshots

All screenshots below were captured from the local demo mode. They contain **fictional samples only**, not real search results or real-time AI output.

![Demo dashboard](docs/portfolio/screenshots/02-demo-dashboard.png)

![Demo risk brief](docs/portfolio/screenshots/03-demo-report.png)

![Demo evidence event](docs/portfolio/screenshots/04-demo-report-event.png)

Screenshot inventory and recapture instructions: [`docs/portfolio/screenshots/README.md`](docs/portfolio/screenshots/README.md).

## Architecture and workflow

```mermaid
flowchart LR
    A[Enterprise name and filters] --> B[Search request builder]
    B --> C{Bocha API configured?}
    C -- Yes --> D[Bocha Web Search adapter]
    C -- No --> E[Demo mode - fictional preset]
    D --> F[URL validation and content-page filter]
    E --> F
    F --> G[Three-layer deduplication]
    G --> H[Time parsing and time filter]
    H --> I[Rule relevance and risk tagging]
    I --> J{AI enabled and configured?}
    J -- Yes --> K[Single-record AI analysis and cache]
    J -- No --> L[Rule candidate clues]
    K --> M[Streamlit workbench]
    L --> M
    M --> N[User-triggered comprehensive report]
    N --> O[SQLite history and exports]
```

Detailed Mermaid diagrams: [`docs/portfolio/architecture.md`](docs/portfolio/architecture.md).

## Accounting and due-diligence value

The prototype does not replace professional judgement. Its value is in structuring a review process:

- Maps online clues to possible accounting areas such as receivables, payables, employee compensation, revenue forecasts, inventory impairment, and going-concern indicators.
- Turns each concern into a concrete request list, such as ageing reports, bank payment records, supplier statements, contracts, time sheets, or production logs.
- Keeps a separation between unverified internet claims, official clarifications, rule-based candidate clues, AI-generated analysis, and manual verification.
- Produces a traceable brief that can support the preparation phase of due diligence, not the conclusion itself.

## Development iterations

1. **Baseline**: Streamlit interface, data models, SQLite, time parsing, deduplication, and tests.
2. **Real search**: Bocha adapter, query strategy, field mapping, error handling, and search-quality documentation.
3. **AI analysis**: OpenAI-compatible client, structured output validation, evidence checks, cache, UI and database integration.
4. **Comprehensive report**: event induction, `S01`/`S02` evidence IDs, Pydantic report model, SQLite history, workbench report view, and exports.
5. **Presentation readiness**: financial workbench UI, contrast/theme fixes, complete fictional demo, professional report layout, portfolio documentation, and final acceptance checklist.

## Testing and verification status

- `python -m pytest tests -q`: **82 passed, 0 failed, 0 skipped**.
- Tests use synthetic data, mock responses, and explicitly labelled preset demo data.
- AppTest validates layout, batch isolation, demo-mode isolation, dashboard wording, default list columns, and theme tokens.
- Streamlit health endpoint returned `HTTP 200: ok`.
- API connectivity is verified: a real Bocha search returned 5 results, and a minimal Qwen request returned HTTP 200 with 17 tokens. These checks prove endpoint availability, not business correctness.
- The user has tested real business cases and reported satisfaction with the prototype. On that basis, the prototype has reached its **final `v1.0.0` release**.
- API connectivity and overall user experience are accepted at the prototype level. Itemized manual sample verification, real export-file review, and the `欧洲宁德时代` / `李宁` checklist remain optional follow-ups; no commercial-grade or quantified accuracy claim is made.

See [`docs/final-acceptance.md`](docs/final-acceptance.md) for the complete acceptance status and publication checklist.

## Quick start and demo mode

Requirements: Python 3.10+ (3.11–3.13 recommended).

```powershell
cd "path/to/corporate-risk-monitor"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

On Windows, you can also double-click `start.bat`.

To use the **demo without any API key**:

1. Open `http://localhost:8501`.
2. Enter any company name.
3. Tick **演示模式 / Demo mode**.
4. Click **开始搜索 / Start search**.
5. Inspect the dashboard, filters, preset single-record analysis, comprehensive report, and exports.

Demo mode does not access the network, call an LLM, write to SQLite, or populate the AI cache. All links point to `example.com`.

For real search or AI analysis, copy `.env.example` to `.env`, add credentials, and restart the app. Never commit `.env`.

## Configuration and troubleshooting

| Issue | Cause | Resolution |
|---|---|---|
| Demo mode works, but real search says the API is not configured | API keys are only read from `.env` | Copy `.env.example` to `.env`, fill in `BOCHA_API_KEY`, then restart Streamlit |
| AI analysis is disabled | The LLM is not enabled in `.env` | Set `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, and `AI_ANALYSIS_ENABLED=true`; restart |
| Bocha returns HTTP 401 | Missing, expired, or invalid `BOCHA_API_KEY` | Replace the key in `.env`; use the official endpoint `https://api.bocha.cn/v1/web-search` |
| Qwen returns HTTP 403 `AccessDenied.Unpurchased` | The model is not available or activated for the account | Check Alibaba Cloud balance and model activation; the endpoint/model do not need to change |
| The app still uses the old key after `.env` is edited | Config is loaded when the Streamlit process starts; a browser refresh only reruns the page script | Stop Streamlit with `Ctrl+C`, close the `start.bat` window if applicable, then run `streamlit run app.py` again |
| Port `8501` is occupied or the page belongs to another project | Another Streamlit process is listening on the default port | Stop the old process, or run `streamlit run app.py --server.port 8502` and open `http://localhost:8502` |
| PowerShell blocks virtual-environment activation | Execution policy blocks local scripts | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current session, or use `.\.venv\Scripts\python.exe -m streamlit run app.py` |
| Dependency import fails | Virtual environment or packages are missing | Run `python -m venv .venv`, activate it, then `pip install -r requirements.txt` |

The paid connectivity scripts `scripts/check_provider.py` and `scripts/check_llm.py` make real API calls. Do not run them unless API access and the cost are authorized.

## Known limitations

- The prototype has passed overall user business acceptance, but itemized sample verification and published export-file review were not completed before feature freeze.
- Full coverage of Douyin/Xiaohongshu is not guaranteed; historical tests found navigation pages, login walls, and inaccessible links.
- A normal investment announcement was previously misclassified because of a negated "related-party transaction" phrase. A narrow rule exception and regression tests are now in place; old saved runs are not relabeled and need a fresh search to verify.
- Risk categories are rule-based prototypes and can be improved.
- No overall enterprise risk score or automated alerting is implemented.
- `legacy/` contains three old Playwright scripts retained as an archive; they require review before any public release.

## Future optional improvements

These are not part of the frozen scope:

- Broaden source coverage and improve handling of login walls, navigation pages, and inaccessible links.
- Refine rule categories with more real, manually verified samples.
- Add an overall enterprise risk score and alerting only after a defensible scoring method is defined.
- Formalize a reusable manual-verification worksheet for priority cases and exported reports.
- Add a pinned virtual environment or one-command installer if the prototype is distributed beyond this machine.

## Documentation

- [`README_CN.md`](README_CN.md) — Chinese version.
- [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — current project state, most important context file.
- [`CHANGELOG.md`](CHANGELOG.md) — version history.
- [`AGENTS.md`](AGENTS.md) — development rules.
- [`docs/final-acceptance.md`](docs/final-acceptance.md) — final acceptance checklist.
- [`docs/portfolio/README.md`](docs/portfolio/README.md) — portfolio materials index.
- [`docs/real-world-validation.md`](docs/real-world-validation.md) — real API validation status and budget.
- [`docs/summary-analysis.md`](docs/summary-analysis.md) — comprehensive report design.
