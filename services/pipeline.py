"""搜索编排：分层查询 -> 检索 -> 链接粗筛 -> 去重 -> 时间/相关性筛选 -> 入库。

AI 语义分析尚未接入，所有记录均标记为 pending；相关性字段只来自规则判断。
"""
from __future__ import annotations

import logging
import time
from typing import Callable

import config
from ai_analysis.service import analyze_records, sort_records
from database import save_run
from models import AnalysisStatus, OpinionRecord, ProviderStatus, SearchRequest, SearchRun
from providers import get_provider
from services.dedupe import dedupe_results
from services.link_check import check_link
from services.query_builder import build_query_plan, build_supplement_query
from services.relevance import assess_relevance
from services.risk import tag_risk_categories
from utils.dates import is_within_window, resolve_time_window
from utils.urls import identity_key, looks_like_content_url

logger = logging.getLogger("yqjk")


def run_search(
    request: SearchRequest,
    *,
    persist: bool = True,
    ai_progress: Callable[[int, int], None] | None = None,
) -> SearchRun:
    started = time.monotonic()
    config.configure_logging()
    window = resolve_time_window(
        request.time_preset, custom_start=request.custom_start, custom_end=request.custom_end
    )
    plan = build_query_plan(request)
    run = SearchRun(
        company=request.company,
        aliases=request.aliases,
        time_preset=request.time_preset,
        custom_start=request.custom_start,
        custom_end=request.custom_end,
        risk_categories=request.risk_categories,
        source=request.source,
    )

    provider = get_provider(request.source)
    raw_results = []
    used_queries: set[str] = set()
    provider_statuses: list[str] = []
    for spec in plan:
        query = spec["text"]
        used_queries.add(query)
        query_started = time.monotonic()
        try:
            response = provider.search(
                query, window=window, source=request.source, count=request.max_results
            )
        except Exception as exc:  # 单一查询失败不影响其他查询
            logger.exception("搜索执行异常")
            run.notes.append(f"搜索「{query}」异常：{type(exc).__name__}")
            response = None
        elapsed = int((time.monotonic() - query_started) * 1000)
        status = response.status.value if response else "error"
        provider_statuses.append(status)
        count = len(response.results) if response else 0
        run.query_log.append(
            {
                "text": query,
                "layer": spec["layer"],
                "supplement": spec["supplement"],
                "status": status,
                "result_count": count,
                "elapsed_ms": elapsed,
            }
        )
        run.provider_status[provider.name] = status
        if response is None:
            continue
        if response.status == ProviderStatus.NOT_CONFIGURED:
            run.notes.append(response.message)
            break
        if response.status in {ProviderStatus.FAILED, ProviderStatus.CAPTCHA_REQUIRED}:
            run.notes.append(f"搜索「{query}」失败：{response.message}")
            continue
        raw_results.extend(response.results)

    # 第四层：候选过少时补充检索；不扩大时间范围，不降低相关性要求。
    if len(raw_results) < config.SUPPLEMENT_THRESHOLD and len(run.query_log) < min(
        request.max_queries, config.MAX_QUERIES_PER_SEARCH
    ):
        supplement = build_supplement_query(request, used_queries)
        if supplement:
            used_queries.add(supplement)
            query_started = time.monotonic()
            try:
                response = provider.search(
                    supplement, window=window, source=request.source, count=request.max_results
                )
            except Exception as exc:
                logger.exception("补充搜索异常")
                run.notes.append(f"补充搜索「{supplement}」异常：{type(exc).__name__}")
                response = None
            status = response.status.value if response else "error"
            provider_statuses.append(status)
            count = len(response.results) if response else 0
            run.query_log.append(
                {
                    "text": supplement,
                    "layer": 4,
                    "supplement": True,
                    "status": status,
                    "result_count": count,
                    "elapsed_ms": int((time.monotonic() - query_started) * 1000),
                }
            )
            if response and response.status not in {
                ProviderStatus.NOT_CONFIGURED,
                ProviderStatus.FAILED,
                ProviderStatus.CAPTCHA_REQUIRED,
            }:
                raw_results.extend(response.results)
            elif response and response.status == ProviderStatus.FAILED:
                run.notes.append(f"补充搜索失败：{response.message}")

    if provider_statuses:
        run.provider_status[provider.name] = (
            "failed"
            if any(status in {"failed", "error", "captcha_required", "not_configured"}
                   for status in provider_statuses)
            else "ok"
        )

    deduped = dedupe_results(raw_results)
    if any(deduped.stats.__dict__.values()):
        run.notes.append(
            f"去重移除：URL {deduped.stats.by_url} 条，内容ID {deduped.stats.by_identity} 条，"
            f"相似文本 {deduped.stats.by_text} 条。"
        )

    non_content = 0
    low_relevance = 0
    out_of_range = 0
    unknown_excluded = 0
    unknown_kept = 0
    for item in deduped.kept:
        is_content, _ = looks_like_content_url(
            item.url, item.content_id, is_navigational=item.is_navigational
        )
        if not is_content:
            non_content += 1
            continue

        relevance = assess_relevance(
            request.company, request.aliases, item.title, item.snippet
        )
        if relevance.level == "low":
            low_relevance += 1
            continue

        if item.published_at is None:
            if window.preset != "不限时间" and not request.include_unknown_time:
                unknown_excluded += 1
                continue
            unknown_kept += 1
        elif not is_within_window(item.published_at, window):
            out_of_range += 1
            continue

        run.records.append(
            OpinionRecord(
                company=request.company,
                title=item.title,
                summary=item.snippet,
                platform=item.platform,
                channel=item.provider,
                url=item.url,
                normalized_url=item.normalized_url,
                published_at=item.published_at,
                published_at_raw=item.published_at_raw,
                time_status="known" if item.published_at else "unknown",
                time_precision=item.time_precision,
                time_source=item.published_at_source,
                time_note=item.time_note,
                risk_categories=tag_risk_categories(f"{item.title} {item.snippet}"),
                rule_relevance_level=relevance.level,
                relevance_level=relevance.level,
                relevance_score=float(relevance.score),
                relevance_reason=relevance.reason,
                matched_query=item.source_query,
                matched_terms=relevance.matched_terms,
                analysis_status=AnalysisStatus.PENDING,
                provider=item.provider,
                content_id=item.content_id,
                source_query=item.source_query,
                dedupe_group=identity_key(item.url, item.content_id),
            )
        )

    if request.verify_links:
        for record in run.records[: config.LINK_CHECK_MAX]:
            record.link_status = check_link(record.url)

    if request.enable_ai and run.records:
        profile = request.profile
        try:
            batch = analyze_records(
                run.records,
                profile,
                force=request.force_reanalyze,
                max_items=request.max_ai_items,
                progress=ai_progress,
            )
            run.ai_status = {"enabled": True, **batch.stats}
            run.ai_log = [
                {
                    "id": outcome.record_id,
                    "status": outcome.status,
                    "error": outcome.error,
                    "cache_hit": outcome.cache_hit,
                    "calls": outcome.calls,
                    "warnings": outcome.warnings,
                }
                for outcome in batch.outcomes
            ]
            run.notes.append(
                f"AI 分析：成功 {batch.stats['analyzed']} 条，失败 {batch.stats['failed']} 条，"
                f"缓存命中 {batch.stats['cache_hits']} 条，未分析 {batch.stats['deferred']} 条，"
                f"实际调用 {batch.stats['calls']} 次。"
            )
            if batch.stats["failed"]:
                run.notes.append("部分内容 AI 分析失败，原始搜索结果已保留，可手动重新分析。")
            if batch.stats["estimated_cost"] is not None:
                run.notes.append(
                    f"按已配置价格估算 AI 费用约 ¥{batch.stats['estimated_cost']:.6f}；"
                    "该数字仅基于模型返回的 token 与用户配置单价。"
                )
        except Exception as exc:
            logger.exception("AI 分析阶段异常")
            run.ai_status = {"enabled": True, "error": type(exc).__name__}
            run.notes.append(f"AI 分析阶段异常：{type(exc).__name__}；原始搜索结果已保留。")
    else:
        run.ai_status = {"enabled": False}

    run.records = sort_records(run.records)

    if non_content:
        run.notes.append(f"过滤搜索首页/非具体内容页面 {non_content} 条。")
    if low_relevance:
        run.notes.append(f"规则判定为低相关并排除 {low_relevance} 条（保留计数，不混入有效结果）。")
    if out_of_range:
        run.notes.append(f"按发布时间范围排除 {out_of_range} 条。")
    if unknown_excluded:
        run.notes.append(
            f"严格时间筛选排除发布时间未知 {unknown_excluded} 条；"
            "如需查看，请勾选「包含时间未知的内容」。"
        )
    if unknown_kept:
        run.notes.append(f"保留 {unknown_kept} 条「时间未知」记录，未将其当作当前时间处理。")
    if not run.records and not run.notes:
        run.notes.append("本次检索没有获得有效结果；不通过虚构数据补数。")

    run.metrics = {
        "raw_candidates": len(raw_results),
        "after_dedupe": len(deduped.kept),
        "non_content_removed": non_content,
        "low_relevance_removed": low_relevance,
        "out_of_range": out_of_range,
        "unknown_excluded": unknown_excluded,
        "unknown_kept": unknown_kept,
        "high_relevance": sum(1 for r in run.records if r.relevance_level == "high"),
        "pending_relevance": sum(1 for r in run.records if r.relevance_level == "pending"),
        "api_calls": len(run.query_log),
        "elapsed_ms": int((time.monotonic() - started) * 1000),
        "ai_analyzed": run.ai_status.get("analyzed", 0),
        "ai_failed": run.ai_status.get("failed", 0),
        "ai_calls": run.ai_status.get("calls", 0),
        "ai_cache_hits": run.ai_status.get("cache_hits", 0),
    }

    if persist and (run.records or run.notes):
        save_run(run)
    return run
