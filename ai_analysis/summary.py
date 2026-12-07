"""AI 综合舆情报告：证据编号、规则层事件归纳、结构化模型输出与缓存。"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from typing import Callable

from pydantic import ValidationError

import config
from ai_analysis.client import LLMClient, LLMError
from ai_analysis.summary_prompts import SUMMARY_SYSTEM_PROMPT, build_summary_user_prompt
from database import get_cached_summary, save_summary_report
from models import (
    AIReportResult,
    AnalysisStatus,
    CompanyProfile,
    RiskEvent,
    SearchRun,
    SummaryEvidence,
    SummaryReport,
)

logger = logging.getLogger("yqjk")

RISK_RANK = {"high": 0, "medium": 1, "low": 2, "none": 3, "unknown": 4}
EVIDENCE_RANK = {"sufficient": 0, "partial": 1, "insufficient": 2, "unknown": 3}
VERIFICATION_RANK = {
    "debunked": 0,
    "historical": 1,
    "unverified": 2,
    "partially_verified": 3,
    "verified": 4,
}
DEFAULT_LIMITATION = (
    "本报告仅基于本次已收集的标题、搜索摘要与已有单条分析结果，未读取完整原文，"
    "也不代表完整互联网舆情；样本数量、平台覆盖、时间未知和内容核实状态均会限制结论可靠性。"
)


def _shorten(value: object, limit: int = 300) -> str:
    return " ".join(str(value or "").split())[:limit]


def _evidence_quote(record) -> str:
    for quote in record.evidence_quotes:
        if quote and str(quote).strip():
            return _shorten(quote, 300)
    if record.evidence:
        return _shorten(record.evidence.splitlines()[0], 300)
    for value in (record.event_summary, record.title, record.summary):
        if value and str(value).strip():
            return _shorten(value, 300)
    return ""


def _published_label(record) -> str:
    if record.published_at:
        return record.published_at.strftime("%Y-%m-%d %H:%M")
    return record.published_at_raw or "时间未知"


def _analysis_status_value(record) -> str:
    value = record.analysis_status
    return getattr(value, "value", str(value))


def _record_priority(record) -> tuple:
    risk = RISK_RANK.get(record.risk_level, 4)
    evidence = EVIDENCE_RANK.get(record.evidence_level, 3)
    recency = record.published_at.timestamp() if record.published_at else 0
    return (risk, evidence, -recency)


def build_evidence(records: list, max_records: int | None = None) -> list[SummaryEvidence]:
    """把本次结果映射为 S01/S02 证据，保留原文链接与记录 id。"""
    limit = max(1, min(max_records or config.SUMMARY_MAX_RECORDS, 50))
    candidates = [
        record for record in records
        if record.relevance_level != "low" and record.review_group != "已排除的无关内容"
    ]
    if not candidates:
        candidates = [record for record in records if record.relevance_level != "low"]
    candidates.sort(key=_record_priority)
    selected = candidates[:limit]

    evidence: list[SummaryEvidence] = []
    for index, record in enumerate(selected, start=1):
        evidence.append(
            SummaryEvidence(
                evidence_id=f"S{index:02d}",
                record_id=record.id,
                title=_shorten(record.title, 200),
                url=record.url,
                published_at=_published_label(record),
                platform=record.platform,
                risk_categories=list(record.risk_categories),
                risk_level=record.risk_level,
                evidence_level=record.evidence_level,
                entity_match=record.entity_match,
                verification_status=record.verification_status,
                review_group=record.review_group,
                quote=_evidence_quote(record),
                relevance_score=record.relevance_score,
            )
        )
    return evidence


def _conservative_verification(statuses: list[str]) -> str:
    valid = [status for status in statuses if status in VERIFICATION_RANK]
    if not valid:
        return "unknown"
    return min(valid, key=lambda status: VERIFICATION_RANK[status])


def build_candidate_events(
    evidence: list[SummaryEvidence], records: list, max_events: int | None = None
) -> list[RiskEvent]:
    """轻量规则层事件归纳：按主风险类别与事件文本前缀分组，不生成新事实。"""
    record_map = {record.id: record for record in records}
    groups: dict[tuple[str, str], list[tuple[SummaryEvidence, object]]] = {}
    for item in evidence:
        record = record_map.get(item.record_id)
        categories = list(record.risk_categories) if record else []
        category = categories[0] if categories else "其他风险线索"
        text = _shorten(
            (record.event_summary if record else "")
            or item.title
            or item.quote,
            24,
        )
        prefix = re.sub(r"\W+", "", text)[:16] or "无标题"
        groups.setdefault((category, prefix), []).append((item, record))

    def group_sort(entry):
        items = entry[1]
        risks = [
            RISK_RANK.get(getattr(record, "risk_level", "unknown"), 4)
            for _, record in items
        ]
        return (min(risks), -len(items))

    ordered = sorted(groups.items(), key=group_sort)
    limit = max(1, min(max_events or config.SUMMARY_MAX_EVENTS, 20))
    events: list[RiskEvent] = []
    for index, ((category, _), items) in enumerate(ordered[:limit], start=1):
        summaries: list[str] = []
        accounting: list[str] = []
        verification: list[str] = []
        suggestions: list[str] = []
        for item, record in items:
            if record is None:
                continue
            text = (
                record.event_summary
                or record.title
                or record.summary
                or item.quote
            )
            if text:
                summaries.append(_shorten(text, 180))
            if record.accounting_implications:
                accounting.append(_shorten(record.accounting_implications, 300))
            if record.suggested_verification:
                suggestions.append(_shorten(record.suggested_verification, 300))
            verification.append(record.verification_status)
        risks = [getattr(record, "risk_level", "unknown") for _, record in items]
        evidence_levels = [
            getattr(record, "evidence_level", "unknown") for _, record in items
        ]
        categories = sorted({
            tag
            for _, record in items
            for tag in getattr(record, "risk_categories", [])
            if tag in config.RISK_CATEGORIES
        })
        events.append(
            RiskEvent(
                event_id=f"E{index:02d}",
                title=f"{category}相关线索（{len(items)}条）",
                summary="；".join(summaries[:3]) or "证据材料未提供事件描述。",
                risk_categories=categories or [category] if category in config.RISK_CATEGORIES else [],
                risk_level=min(risks, key=lambda level: RISK_RANK.get(level, 4)),
                evidence_level=min(
                    evidence_levels, key=lambda level: EVIDENCE_RANK.get(level, 3)
                ),
                evidence_refs=[item.evidence_id for item, _ in items[:5]],
                verification_status=_conservative_verification(verification),
                accounting_implications="；".join(dict.fromkeys(accounting[:3])),
                suggested_verification="；".join(dict.fromkeys(suggestions[:3])),
            )
        )
    return events


def summary_cache_key(
    run: SearchRun,
    profile: CompanyProfile | None,
    evidence: list[SummaryEvidence],
    model: str | None = None,
) -> str:
    profile = profile or CompanyProfile(name=run.company, aliases=run.aliases)
    payload = {
        "run_id": run.id,
        "company": run.company,
        "profile": profile.model_dump(mode="json"),
        "evidence": [item.model_dump(mode="json") for item in evidence],
        "model": model or config.LLM_MODEL,
        "prompt_version": config.SUMMARY_PROMPT_VERSION,
    }
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def _ref_sort_key(evidence_id: str) -> tuple:
    match = re.fullmatch(r"S(\d+)", evidence_id or "")
    return (0, int(match.group(1))) if match else (1, evidence_id)


def _validate_report_result(
    result: AIReportResult, evidence: list[SummaryEvidence], warnings: list[str]
) -> AIReportResult:
    valid_ids = {item.evidence_id for item in evidence}

    refs: list[str] = []
    for ref in result.evidence_refs:
        if ref in valid_ids and ref not in refs:
            refs.append(ref)
        elif ref and ref not in valid_ids:
            warnings.append(f"报告引用了不存在的证据编号「{ref}」，已移除。")

    valid_events: list[RiskEvent] = []
    for event in result.key_events:
        filtered: list[str] = []
        for ref in event.evidence_refs:
            if ref in valid_ids and ref not in filtered:
                filtered.append(ref)
            elif ref and ref not in valid_ids:
                warnings.append(
                    f"事件「{event.title or event.event_id}」引用了不存在的证据编号「{ref}」，已移除。"
                )
        event.evidence_refs = filtered
        event.risk_categories = [
            tag for tag in event.risk_categories if tag in config.RISK_CATEGORIES
        ]
        if not event.evidence_refs:
            warnings.append(
                f"事件「{event.title or event.event_id}」没有有效证据编号，已移除。"
            )
            continue
        valid_events.append(event)

    if len(valid_events) > config.SUMMARY_MAX_EVENTS:
        warnings.append(
            f"模型返回重点事件 {len(valid_events)} 项，超过配置上限 {config.SUMMARY_MAX_EVENTS} 项，"
            "已按返回顺序截断。"
        )
        valid_events = valid_events[: config.SUMMARY_MAX_EVENTS]

    for index, event in enumerate(valid_events, start=1):
        if not event.event_id:
            event.event_id = f"E{index:02d}"
    result.key_events = valid_events

    event_refs = {ref for event in valid_events for ref in event.evidence_refs}
    if not refs:
        refs = sorted(event_refs, key=_ref_sort_key)
    else:
        refs = sorted(set(refs) | event_refs, key=_ref_sort_key)
    result.evidence_refs = refs

    allowed_categories = set(config.RISK_CATEGORIES)
    result.risk_category_analysis = {
        str(category): _shorten(text, 1200)
        for category, text in result.risk_category_analysis.items()
        if str(category) in allowed_categories
    }
    result.due_diligence_suggestions = [
        _shorten(item, 600)
        for item in result.due_diligence_suggestions
        if str(item).strip()
    ][:12]
    if not result.data_limitations:
        result.data_limitations = DEFAULT_LIMITATION
    if not result.confidence_note:
        result.confidence_note = "本报告为辅助性风险线索归纳，不是审计结论。"
    return result


def generate_summary_report(
    run: SearchRun,
    profile: CompanyProfile | None = None,
    *,
    client: LLMClient | None = None,
    force: bool = False,
    persist: bool = True,
    max_records: int | None = None,
    progress: Callable[[str], None] | None = None,
) -> SummaryReport:
    """生成结构化综合报告；失败或无配置时返回明确状态，不生成虚构结论。"""
    profile = profile or CompanyProfile(name=run.company, aliases=run.aliases)
    evidence = build_evidence(run.records, max_records=max_records)
    analyzed_count = sum(
        1 for item in run.records if _analysis_status_value(item) == AnalysisStatus.ANALYZED.value
    )
    base = SummaryReport(
        run_id=run.id,
        company=run.company,
        model=config.LLM_MODEL,
        prompt_version=config.SUMMARY_PROMPT_VERSION,
        evidence=evidence,
        input_record_count=len(run.records),
        analyzed_count=analyzed_count,
        is_demo=run.is_demo,
    )
    if not evidence:
        base.status = "no_data"
        base.error = "本次结果没有可用于综合报告的证据记录。"
        return base

    candidate_events = build_candidate_events(evidence, run.records)
    key = summary_cache_key(run, profile, evidence)
    if not force:
        cached = get_cached_summary(key)
        if cached:
            cached.cache_hit = True
            return cached

    client = client or LLMClient()
    if not client.is_configured:
        base.status = "skipped"
        base.error = "未配置 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL，未调用模型。"
        return base

    if progress:
        progress("正在生成综合报告…")
    messages = [
        {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": build_summary_user_prompt(run, profile, evidence, candidate_events),
        },
    ]
    result: AIReportResult | None = None
    usage: dict = {}
    calls = 0
    error = ""
    while calls < 2:
        try:
            payload, usage = client.chat(messages)
            calls += 1
            result = AIReportResult.model_validate(payload)
            break
        except LLMError as exc:
            base.status = "failed"
            base.error = str(exc)
            base.usage = {"summary_calls": calls}
            return base
        except ValidationError as exc:
            calls += 1
            error = (
                f"综合报告输出不符合数据结构："
                f"{exc.errors()[0].get('msg', '格式错误') if exc.errors() else '格式错误'}"
            )
            if calls >= 2:
                break
            messages.append(
                {
                    "role": "user",
                    "content": f"上次输出不符合要求（{error[:200]}）。请仅重新输出合法 JSON。",
                }
            )

    if result is None:
        base.status = "failed"
        base.error = error or "模型未返回有效综合报告"
        base.usage = {"summary_calls": calls}
        return base

    warnings: list[str] = []
    result = _validate_report_result(result, evidence, warnings)
    report = SummaryReport(
        cache_key=key,
        run_id=run.id,
        company=run.company,
        model=config.LLM_MODEL,
        prompt_version=config.SUMMARY_PROMPT_VERSION,
        status="success",
        report=result,
        evidence=evidence,
        warnings=warnings,
        notes=[
            "综合报告仅描述本次已收集样本，不代表完整互联网舆情。",
            "证据编号 S01/S02 仅在本报告内有效；原文链接来自检索结果，未由模型生成。",
        ],
        usage={
            **usage,
            "summary_calls": calls,
            "analysis_scope": (
                f"{run.company}｜{run.time_preset or '未记录时间范围'}｜"
                f"{len(run.records)} 条有效记录"
            ),
            "data_sources": [
                run.source or "本次搜索结果",
                *[name for name in run.provider_status if name != "演示模式（虚构）"],
            ],
        },
        input_record_count=len(run.records),
        analyzed_count=analyzed_count,
        is_demo=run.is_demo,
    )
    if persist and not run.is_demo:
        save_summary_report(report)
    elif run.is_demo:
        report.notes.append("演示模式报告不写入数据库，且不得作为真实舆情结论。")
    return report
