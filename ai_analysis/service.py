"""单条舆情的 AI 语义分析、证据校验、缓存与结果应用。"""
from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from pydantic import ValidationError

import config
from ai_analysis.client import LLMClient, LLMError, LLMNotConfigured
from ai_analysis.prompts import SYSTEM_PROMPT, build_user_prompt
from database import get_cached_analysis, save_cached_analysis
from models import AIAnalysisResult, AnalysisStatus, CompanyProfile, OpinionRecord
from utils.urls import normalize_text

logger = logging.getLogger("yqjk")

REVIEW_ORDER = {
    "重点风险线索": 0,
    "一般相关舆情": 1,
    "待人工确认": 2,
    "尚未完成AI分析": 3,
    "已排除的无关内容": 4,
}


@dataclass
class AnalysisOutcome:
    record_id: str
    status: str  # analyzed / failed / skipped
    result: AIAnalysisResult | None = None
    error: str = ""
    warnings: list[str] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    cache_hit: bool = False
    calls: int = 0


@dataclass
class BatchResult:
    outcomes: list[AnalysisOutcome]
    stats: dict


def analysis_cache_key(
    record: OpinionRecord, profile: CompanyProfile | None, model: str | None = None
) -> str:
    profile = profile or CompanyProfile(name=record.company)
    payload = {
        "company": record.company,
        "profile": profile.model_dump(mode="json"),
        "title": record.title,
        "summary": record.summary,
        "url": record.url,
        "published": record.published_at_raw,
        "model": model or config.LLM_MODEL,
        "prompt_version": config.AI_PROMPT_VERSION,
    }
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def compute_review_group(result: AIAnalysisResult) -> str:
    if result.entity_match == "mismatched" or result.relevance_level == "low":
        return "已排除的无关内容"
    # 高潜在风险但证据不足时，不应直接标为重点线索，应提示优先核实。
    if (
        result.evidence_level in {"insufficient", "unknown"}
        or result.entity_match in {"affiliated", "unknown"}
        or result.relevance_level == "pending"
    ):
        return "待人工确认"
    if result.risk_level in {"high", "medium"}:
        return "重点风险线索"
    return "一般相关舆情"


def _validate_evidence(quotes: list[str], record: OpinionRecord) -> tuple[list[str], list[str]]:
    source = normalize_text(f"{record.title} {record.summary}")
    valid: list[str] = []
    warnings: list[str] = []
    for quote in quotes:
        text = str(quote).strip()
        if text and normalize_text(text) in source:
            valid.append(text[:300])
        elif text:
            warnings.append(f"证据片段「{text[:40]}」未在已获取文本中找到，已移除并标记待复核。")
    return valid, warnings


def _validate_risk_categories(categories: list[str]) -> list[str]:
    allowed = set(config.RISK_CATEGORIES)
    return [item for item in categories if item in allowed]


def analyze_record(
    record: OpinionRecord,
    profile: CompanyProfile | None = None,
    *,
    client: LLMClient | None = None,
    force: bool = False,
) -> AnalysisOutcome:
    """分析单条候选；失败时返回明确错误，不生成任何虚构分析内容。"""
    client = client or LLMClient()
    if not client.is_configured:
        return AnalysisOutcome(
            record_id=record.id, status="skipped",
            error="未配置 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL，未调用模型。",
        )

    key = analysis_cache_key(record, profile)
    if not force:
        cached = get_cached_analysis(key)
        if cached:
            try:
                result = AIAnalysisResult.model_validate(cached)
                return AnalysisOutcome(
                    record_id=record.id, status="analyzed", result=result,
                    cache_hit=True, warnings=[],
                )
            except ValidationError:
                logger.warning("缓存内容无法解析，重新分析")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(record, profile)},
    ]
    calls = 0
    result: AIAnalysisResult | None = None
    error = ""
    while calls < 2:
        try:
            payload, usage = client.chat(messages)
            calls += 1
            result = AIAnalysisResult.model_validate(payload)
            break
        except LLMError as exc:
            return AnalysisOutcome(record_id=record.id, status="failed", error=str(exc), calls=calls)
        except ValidationError as exc:
            calls += 1
            error = f"模型输出不符合数据结构：{exc.errors()[0].get('msg', '格式错误') if exc.errors() else '格式错误'}"
            if calls >= 2:
                break
            messages.append(
                {
                    "role": "user",
                    "content": f"上次输出不符合要求的 JSON 结构（{error[:200]}）。请仅重新输出合法 JSON。",
                }
            )

    if result is None:
        return AnalysisOutcome(
            record_id=record.id, status="failed", error=error or "模型未返回有效结果", calls=calls
        )

    quotes, warnings = _validate_evidence(result.evidence_quotes, record)
    result.evidence_quotes = quotes
    result.risk_categories = _validate_risk_categories(result.risk_categories)
    save_cached_analysis(key, config.LLM_MODEL, config.AI_PROMPT_VERSION, result.model_dump(mode="json"))
    return AnalysisOutcome(
        record_id=record.id,
        status="analyzed",
        result=result,
        warnings=warnings,
        usage=usage if "usage" in locals() else {},
        calls=calls,
    )


def apply_outcome(record: OpinionRecord, outcome: AnalysisOutcome) -> None:
    """只更新分析字段，绝不修改原始标题、链接、发布时间等真实数据。"""
    if outcome.status == "analyzed" and outcome.result:
        result = outcome.result
        record.ai_result = result
        record.analysis_status = AnalysisStatus.ANALYZED
        record.entity_match = result.entity_match
        record.matched_entity = result.matched_entity
        record.relevance_level = result.relevance_level
        record.relevance_score = float(result.relevance_score)
        record.risk_categories = result.risk_categories
        record.sentiment = result.sentiment
        record.risk_level = result.risk_level
        record.evidence_level = result.evidence_level
        record.content_type = result.content_type
        record.verification_status = result.verification_status
        record.event_summary = result.event_summary
        record.ai_reason = result.analysis_reason
        record.evidence = "\n".join(result.evidence_quotes)
        record.evidence_quotes = result.evidence_quotes
        record.accounting_implications = result.accounting_implications
        record.suggested_verification = result.suggested_verification
        record.ai_model = config.LLM_MODEL
        record.ai_analyzed_at = datetime.now()
        record.ai_usage = outcome.usage
        record.ai_cache_hit = outcome.cache_hit
        record.ai_warnings = outcome.warnings
        record.ai_error = ""
        record.review_group = compute_review_group(result)
        return

    record.analysis_status = (
        AnalysisStatus.FAILED if outcome.status == "failed" else AnalysisStatus.PENDING
    )
    record.ai_error = outcome.error
    record.ai_warnings = outcome.warnings
    record.review_group = "尚未完成AI分析"


def sort_records(records: list[OpinionRecord]) -> list[OpinionRecord]:
    """按 AI 分组、相关性与时间排序；不改变原始记录内容。"""
    def key(record: OpinionRecord) -> tuple:
        group = REVIEW_ORDER.get(record.review_group, 3)
        risk = {"high": 0, "medium": 1, "low": 2, "unknown": 3, "none": 4}.get(record.risk_level, 3)
        score = -(record.relevance_score or 0)
        recency = -(record.published_at.timestamp() if record.published_at else 0)
        return (group, risk, score, recency)

    return sorted(records, key=key)


def _priority(record: OpinionRecord) -> tuple:
    level = {"high": 0, "pending": 1, "low": 2}.get(record.rule_relevance_level or record.relevance_level, 3)
    recency = record.published_at.timestamp() if record.published_at else 0
    return (level, -(record.relevance_score or 0), -recency)


def analyze_records(
    records: list[OpinionRecord],
    profile: CompanyProfile | None,
    *,
    client: LLMClient | None = None,
    force: bool = False,
    max_items: int | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> BatchResult:
    """按优先级分析有限数量的候选；超限内容保留为待分析，不静默丢弃。"""
    client = client or LLMClient()
    limit = min(max_items or config.LLM_MAX_ITEMS_PER_SEARCH, 50)
    targets = [
        record for record in records
        if record.relevance_level in {"high", "pending"}
        and (force or record.analysis_status != AnalysisStatus.ANALYZED)
    ]
    targets.sort(key=_priority, reverse=False)
    selected = targets[:limit]
    deferred = targets[limit:]

    outcomes: list[AnalysisOutcome] = []
    for index, record in enumerate(selected, start=1):
        outcome = analyze_record(record, profile, client=client, force=force)
        apply_outcome(record, outcome)
        outcomes.append(outcome)
        if progress:
            progress(index, len(selected))

    for record in deferred:
        record.ai_error = f"超出本次分析上限（{limit} 条），保留为待分析。"
        record.review_group = "尚未完成AI分析"
        outcomes.append(
            AnalysisOutcome(record_id=record.id, status="skipped", error=record.ai_error)
        )

    input_tokens = sum(o.usage.get("prompt_tokens", 0) for o in outcomes)
    output_tokens = sum(o.usage.get("completion_tokens", 0) for o in outcomes)
    estimated_cost = None
    if config.LLM_PRICE_INPUT_PER_1K > 0 or config.LLM_PRICE_OUTPUT_PER_1K > 0:
        estimated_cost = round(
            input_tokens / 1000 * config.LLM_PRICE_INPUT_PER_1K
            + output_tokens / 1000 * config.LLM_PRICE_OUTPUT_PER_1K,
            6,
        )

    return BatchResult(
        outcomes=outcomes,
        stats={
            "selected": len(selected),
            "deferred": len(deferred),
            "analyzed": sum(1 for o in outcomes if o.status == "analyzed"),
            "failed": sum(1 for o in outcomes if o.status == "failed"),
            "skipped": sum(1 for o in outcomes if o.status == "skipped"),
            "cache_hits": sum(1 for o in outcomes if o.cache_hit),
            "calls": sum(o.calls for o in outcomes),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost": estimated_cost,
        },
    )
