"""SQLite 历史记录：保存搜索批次与舆情记录，供总览、回看和导出使用。"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

import config
from models import AnalysisStatus, OpinionRecord, SearchRun, SummaryReport

SCHEMA = """
CREATE TABLE IF NOT EXISTS search_runs (
    id TEXT PRIMARY KEY,
    company TEXT NOT NULL,
    aliases TEXT NOT NULL,
    time_preset TEXT NOT NULL,
    custom_start TEXT,
    custom_end TEXT,
    risk_categories TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL,
    notes TEXT NOT NULL,
    provider_status TEXT NOT NULL,
    query_log TEXT NOT NULL DEFAULT '[]',
    metrics TEXT NOT NULL DEFAULT '{}',
    ai_log TEXT NOT NULL DEFAULT '[]',
    ai_status TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS ai_analysis_cache (
    cache_key TEXT PRIMARY KEY,
    model TEXT,
    prompt_version TEXT,
    result_json TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS summary_reports (
    id TEXT PRIMARY KEY,
    cache_key TEXT NOT NULL,
    run_id TEXT NOT NULL,
    company TEXT NOT NULL,
    created_at TEXT NOT NULL,
    model TEXT,
    prompt_version TEXT,
    status TEXT NOT NULL,
    error TEXT,
    report_json TEXT,
    evidence_json TEXT NOT NULL,
    warnings_json TEXT NOT NULL,
    notes_json TEXT NOT NULL,
    usage_json TEXT NOT NULL,
    input_record_count INTEGER NOT NULL DEFAULT 0,
    analyzed_count INTEGER NOT NULL DEFAULT 0,
    cache_hit INTEGER NOT NULL DEFAULT 0,
    is_demo INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_summary_reports_run_id ON summary_reports(run_id);
CREATE INDEX IF NOT EXISTS idx_summary_reports_cache_key ON summary_reports(cache_key);
CREATE TABLE IF NOT EXISTS opinions (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    company TEXT NOT NULL,
    title TEXT,
    summary TEXT,
    platform TEXT,
    url TEXT,
    published_at TEXT,
    published_at_raw TEXT,
    time_status TEXT,
    time_precision TEXT,
    time_source TEXT,
    time_note TEXT,
    discovered_at TEXT,
    channel TEXT,
    matched_query TEXT,
    matched_terms TEXT,
    link_status TEXT,
    normalized_url TEXT,
    risk_categories TEXT,
    sentiment TEXT,
    relevance_level TEXT,
    relevance_score REAL,
    relevance_reason TEXT,
    rule_relevance_level TEXT,
    risk_level TEXT,
    evidence_level TEXT,
    content_type TEXT,
    entity_match TEXT,
    matched_entity TEXT,
    verification_status TEXT,
    event_summary TEXT,
    ai_reason TEXT,
    evidence TEXT,
    evidence_quotes TEXT,
    accounting_implications TEXT,
    suggested_verification TEXT,
    ai_result TEXT,
    ai_error TEXT,
    ai_warnings TEXT,
    ai_model TEXT,
    ai_analyzed_at TEXT,
    ai_usage TEXT,
    ai_cache_hit INTEGER DEFAULT 0,
    review_group TEXT,
    analysis_status TEXT,
    provider TEXT,
    content_id TEXT,
    source_query TEXT,
    is_demo INTEGER DEFAULT 0,
    dedupe_group TEXT,
    FOREIGN KEY(run_id) REFERENCES search_runs(id)
);
CREATE INDEX IF NOT EXISTS idx_opinions_run_id ON opinions(run_id);
"""


def _connect() -> sqlite3.Connection:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(config.DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(SCHEMA)
        # 兼容第一阶段创建的旧表：缺列时就地补充，不删除历史数据。
        migrations = {
            "search_runs": {
                "query_log": "TEXT NOT NULL DEFAULT '[]'",
                "metrics": "TEXT NOT NULL DEFAULT '{}'",
                "ai_log": "TEXT NOT NULL DEFAULT '[]'",
                "ai_status": "TEXT NOT NULL DEFAULT '{}'",
            },
            "opinions": {
                "rule_relevance_level": "TEXT",
                "evidence_level": "TEXT",
                "content_type": "TEXT",
                "entity_match": "TEXT",
                "matched_entity": "TEXT",
                "event_summary": "TEXT",
                "evidence_quotes": "TEXT",
                "accounting_implications": "TEXT",
                "suggested_verification": "TEXT",
                "ai_result": "TEXT",
                "ai_error": "TEXT",
                "ai_warnings": "TEXT",
                "ai_model": "TEXT",
                "ai_analyzed_at": "TEXT",
                "ai_usage": "TEXT",
                "ai_cache_hit": "INTEGER DEFAULT 0",
                "review_group": "TEXT",
                "published_at_raw": "TEXT",
                "time_precision": "TEXT",
                "time_source": "TEXT",
                "time_note": "TEXT",
                "channel": "TEXT",
                "matched_query": "TEXT",
                "matched_terms": "TEXT",
                "link_status": "TEXT",
                "normalized_url": "TEXT",
                "relevance_reason": "TEXT",
            },
        }
        for table, columns in migrations.items():
            existing = {
                row["name"] for row in connection.execute(f"PRAGMA table_info({table})")
            }
            for name, definition in columns.items():
                if name not in existing:
                    connection.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _load(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def save_run(run: SearchRun) -> None:
    init_db()
    with _connect() as connection:
        connection.execute(
            """INSERT OR REPLACE INTO search_runs
               (id, company, aliases, time_preset, custom_start, custom_end,
                risk_categories, source, created_at, notes, provider_status,
                query_log, metrics, ai_log, ai_status)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                run.id,
                run.company,
                _dump(run.aliases),
                run.time_preset,
                run.custom_start.isoformat() if run.custom_start else None,
                run.custom_end.isoformat() if run.custom_end else None,
                _dump(run.risk_categories),
                run.source,
                run.created_at.isoformat(),
                _dump(run.notes),
                _dump(run.provider_status),
                _dump(run.query_log),
                _dump(run.metrics),
                _dump(run.ai_log),
                _dump(run.ai_status),
            ),
        )
        for record in run.records:
            connection.execute(
                """INSERT OR REPLACE INTO opinions
                   (id, run_id, company, title, summary, platform, url, published_at,
                    published_at_raw, time_status, time_precision, time_source, time_note,
                    discovered_at, channel, matched_query, matched_terms, link_status,
                    normalized_url, risk_categories, sentiment, relevance_level,
                    relevance_score, relevance_reason, rule_relevance_level, risk_level,
                    evidence_level, content_type, entity_match, matched_entity,
                    verification_status, event_summary, ai_reason, evidence,
                    evidence_quotes, accounting_implications, suggested_verification,
                    ai_result, ai_error, ai_warnings, ai_model, ai_analyzed_at,
                    ai_usage, ai_cache_hit, review_group, analysis_status, provider,
                    content_id, source_query, is_demo, dedupe_group)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    record.id,
                    run.id,
                    record.company,
                    record.title,
                    record.summary,
                    record.platform,
                    record.url,
                    record.published_at.isoformat() if record.published_at else None,
                    record.published_at_raw,
                    record.time_status,
                    record.time_precision,
                    record.time_source,
                    record.time_note,
                    record.discovered_at.isoformat(),
                    record.channel,
                    record.matched_query,
                    _dump(record.matched_terms),
                    record.link_status,
                    record.normalized_url,
                    _dump(record.risk_categories),
                    record.sentiment,
                    record.relevance_level,
                    record.relevance_score,
                    record.relevance_reason,
                    record.rule_relevance_level,
                    record.risk_level,
                    record.evidence_level,
                    record.content_type,
                    record.entity_match,
                    record.matched_entity,
                    record.verification_status,
                    record.event_summary,
                    record.ai_reason,
                    record.evidence,
                    _dump(record.evidence_quotes),
                    record.accounting_implications,
                    record.suggested_verification,
                    _dump(record.ai_result.model_dump(mode="json")) if record.ai_result else None,
                    record.ai_error,
                    _dump(record.ai_warnings),
                    record.ai_model,
                    record.ai_analyzed_at.isoformat() if record.ai_analyzed_at else None,
                    _dump(record.ai_usage),
                    int(record.ai_cache_hit),
                    record.review_group,
                    record.analysis_status.value,
                    record.provider,
                    record.content_id,
                    record.source_query,
                    int(record.is_demo),
                    record.dedupe_group,
                ),
            )


def _record_from_row(row: sqlite3.Row) -> OpinionRecord:
    return OpinionRecord(
        id=row["id"],
        company=row["company"],
        title=row["title"] or "",
        summary=row["summary"] or "",
        platform=row["platform"] or "web",
        url=row["url"],
        published_at=_parse_dt(row["published_at"]),
        published_at_raw=row["published_at_raw"] or "",
        time_status=row["time_status"] or "unknown",
        time_precision=row["time_precision"] or "unknown",
        time_source=row["time_source"] or "",
        time_note=row["time_note"] or "",
        discovered_at=_parse_dt(row["discovered_at"]) or datetime.now(),
        channel=row["channel"] or "",
        matched_query=row["matched_query"] or "",
        matched_terms=_load(row["matched_terms"], []),
        link_status=row["link_status"] or "unverified",
        normalized_url=row["normalized_url"] or "",
        risk_categories=_load(row["risk_categories"], []),
        sentiment=row["sentiment"] or "unknown",
        relevance_level=row["relevance_level"] or "unknown",
        relevance_score=row["relevance_score"],
        relevance_reason=row["relevance_reason"] or "",
        rule_relevance_level=row["rule_relevance_level"] or "unknown",
        risk_level=row["risk_level"] or "unknown",
        evidence_level=row["evidence_level"] or "unknown",
        content_type=row["content_type"] or "other",
        entity_match=row["entity_match"] or "unknown",
        matched_entity=row["matched_entity"] or "",
        verification_status=row["verification_status"] or "unknown",
        event_summary=row["event_summary"] or "",
        ai_reason=row["ai_reason"] or "",
        evidence=row["evidence"] or "",
        evidence_quotes=_load(row["evidence_quotes"], []),
        accounting_implications=row["accounting_implications"] or "",
        suggested_verification=row["suggested_verification"] or "",
        ai_result=_load(row["ai_result"], None),
        ai_error=row["ai_error"] or "",
        ai_warnings=_load(row["ai_warnings"], []),
        ai_model=row["ai_model"] or "",
        ai_analyzed_at=_parse_dt(row["ai_analyzed_at"]),
        ai_usage=_load(row["ai_usage"], {}),
        ai_cache_hit=bool(row["ai_cache_hit"]),
        review_group=row["review_group"] or "尚未完成AI分析",
        analysis_status=AnalysisStatus(row["analysis_status"] or "pending"),
        provider=row["provider"] or "",
        content_id=row["content_id"] or "",
        source_query=row["source_query"] or "",
        is_demo=bool(row["is_demo"]),
        dedupe_group=row["dedupe_group"] or "",
    )


def _run_from_rows(run_row: sqlite3.Row, record_rows: list[sqlite3.Row]) -> SearchRun:
    return SearchRun(
        id=run_row["id"],
        company=run_row["company"],
        aliases=_load(run_row["aliases"], []),
        time_preset=run_row["time_preset"] or "",
        custom_start=date.fromisoformat(run_row["custom_start"]) if run_row["custom_start"] else None,
        custom_end=date.fromisoformat(run_row["custom_end"]) if run_row["custom_end"] else None,
        risk_categories=_load(run_row["risk_categories"], []),
        source=run_row["source"] or "综合网页",
        created_at=_parse_dt(run_row["created_at"]) or datetime.now(),
        records=[_record_from_row(row) for row in record_rows],
        notes=_load(run_row["notes"], []),
        provider_status=_load(run_row["provider_status"], {}),
        query_log=_load(run_row["query_log"], []),
        metrics=_load(run_row["metrics"], {}),
        ai_log=_load(run_row["ai_log"], []),
        ai_status=_load(run_row["ai_status"], {}),
        is_demo=False,
    )


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    """返回历史批次摘要，供界面下拉选择。"""
    init_db()
    with _connect() as connection:
        rows = connection.execute(
            """SELECT r.id, r.company, r.created_at, r.source, r.time_preset,
                      COUNT(o.id) AS record_count
               FROM search_runs r LEFT JOIN opinions o ON o.run_id = r.id
               GROUP BY r.id ORDER BY r.created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "company": row["company"],
            "created_at": _parse_dt(row["created_at"]),
            "source": row["source"],
            "time_preset": row["time_preset"],
            "record_count": row["record_count"],
        }
        for row in rows
    ]


def get_run(run_id: str) -> SearchRun | None:
    init_db()
    with _connect() as connection:
        run_row = connection.execute(
            "SELECT * FROM search_runs WHERE id = ?", (run_id,)
        ).fetchone()
        if run_row is None:
            return None
        record_rows = connection.execute(
            "SELECT * FROM opinions WHERE run_id = ? ORDER BY published_at DESC", (run_id,)
        ).fetchall()
    return _run_from_rows(run_row, record_rows)


def latest_records(limit: int = 500) -> list[OpinionRecord]:
    init_db()
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM opinions ORDER BY discovered_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_record_from_row(row) for row in rows]


def delete_run(run_id: str) -> None:
    init_db()
    with _connect() as connection:
        connection.execute("DELETE FROM opinions WHERE run_id = ?", (run_id,))
        connection.execute("DELETE FROM search_runs WHERE id = ?", (run_id,))


def get_cached_analysis(cache_key: str) -> dict | None:
    init_db()
    with _connect() as connection:
        row = connection.execute(
            "SELECT result_json FROM ai_analysis_cache WHERE cache_key = ?", (cache_key,)
        ).fetchone()
    return _load(row["result_json"], None) if row else None


def save_cached_analysis(
    cache_key: str, model: str, prompt_version: str, result: dict
) -> None:
    init_db()
    with _connect() as connection:
        connection.execute(
            """INSERT OR REPLACE INTO ai_analysis_cache
               (cache_key, model, prompt_version, result_json, created_at)
               VALUES (?,?,?,?,?)""",
            (cache_key, model, prompt_version, _dump(result), datetime.now().isoformat()),
        )


def save_summary_report(report: SummaryReport) -> None:
    """保存综合报告；同一报告 id 重复保存时覆盖，历史报告不会被自动删除。"""
    init_db()
    with _connect() as connection:
        connection.execute(
            """INSERT OR REPLACE INTO summary_reports
               (id, cache_key, run_id, company, created_at, model, prompt_version,
                status, error, report_json, evidence_json, warnings_json, notes_json,
                usage_json, input_record_count, analyzed_count, cache_hit, is_demo)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                report.id,
                report.cache_key,
                report.run_id,
                report.company,
                report.created_at.isoformat(),
                report.model,
                report.prompt_version,
                report.status,
                report.error,
                _dump(report.report.model_dump(mode="json")) if report.report else None,
                _dump([item.model_dump(mode="json") for item in report.evidence]),
                _dump(report.warnings),
                _dump(report.notes),
                _dump(report.usage),
                report.input_record_count,
                report.analyzed_count,
                int(report.cache_hit),
                int(report.is_demo),
            ),
        )


def _summary_from_row(row: sqlite3.Row) -> SummaryReport:
    return SummaryReport(
        id=row["id"],
        cache_key=row["cache_key"] or "",
        run_id=row["run_id"] or "",
        company=row["company"],
        created_at=_parse_dt(row["created_at"]) or datetime.now(),
        model=row["model"] or "",
        prompt_version=row["prompt_version"] or "",
        status=row["status"] or "success",
        error=row["error"] or "",
        report=_load(row["report_json"], None),
        evidence=_load(row["evidence_json"], []),
        warnings=_load(row["warnings_json"], []),
        notes=_load(row["notes_json"], []),
        usage=_load(row["usage_json"], {}),
        input_record_count=row["input_record_count"] or 0,
        analyzed_count=row["analyzed_count"] or 0,
        cache_hit=bool(row["cache_hit"]),
        is_demo=bool(row["is_demo"]),
    )


def get_summary_report(report_id: str) -> SummaryReport | None:
    init_db()
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM summary_reports WHERE id = ?", (report_id,)
        ).fetchone()
    return _summary_from_row(row) if row else None


def get_latest_summary_for_run(run_id: str) -> SummaryReport | None:
    init_db()
    with _connect() as connection:
        row = connection.execute(
            """SELECT * FROM summary_reports
               WHERE run_id = ? AND status = 'success'
               ORDER BY created_at DESC LIMIT 1""",
            (run_id,),
        ).fetchone()
    return _summary_from_row(row) if row else None


def get_cached_summary(cache_key: str) -> SummaryReport | None:
    init_db()
    with _connect() as connection:
        row = connection.execute(
            """SELECT * FROM summary_reports
               WHERE cache_key = ? AND status = 'success'
               ORDER BY created_at DESC LIMIT 1""",
            (cache_key,),
        ).fetchone()
    return _summary_from_row(row) if row else None


def list_summary_reports(limit: int = 50) -> list[dict[str, Any]]:
    init_db()
    with _connect() as connection:
        rows = connection.execute(
            """SELECT id, run_id, company, created_at, status, model,
                      input_record_count, analyzed_count
               FROM summary_reports ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "run_id": row["run_id"],
            "company": row["company"],
            "created_at": _parse_dt(row["created_at"]),
            "status": row["status"],
            "model": row["model"] or "",
            "input_record_count": row["input_record_count"] or 0,
            "analyzed_count": row["analyzed_count"] or 0,
        }
        for row in rows
    ]


def delete_summary_report(report_id: str) -> None:
    init_db()
    with _connect() as connection:
        connection.execute("DELETE FROM summary_reports WHERE id = ?", (report_id,))


def db_path() -> Path:
    return config.DB_PATH
