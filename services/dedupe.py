"""三层去重：平台内容 ID、规范化 URL、同平台高度重复文本。"""
from __future__ import annotations

from dataclasses import dataclass, field

import config
from models import RawSearchResult
from utils.urls import identity_key, normalize_url, text_similarity


@dataclass
class DedupeStats:
    by_identity: int = 0
    by_url: int = 0
    by_text: int = 0


@dataclass
class DedupeResult:
    kept: list[RawSearchResult]
    stats: DedupeStats = field(default_factory=DedupeStats)


def dedupe_results(results: list[RawSearchResult]) -> DedupeResult:
    kept: list[RawSearchResult] = []
    identities: set[str] = set()
    urls: set[str] = set()
    stats = DedupeStats()

    for item in sorted(results, key=lambda row: (row.rank, row.source_query)):
        normalized = normalize_url(item.url)
        if normalized and normalized in urls:
            stats.by_url += 1
            continue
        if normalized:
            urls.add(normalized)

        key = identity_key(item.url, item.content_id)
        if key in identities:
            stats.by_identity += 1
            continue
        identities.add(key)

        # 不同来源报道同一事件时保留各自链接，因此只在同平台内做文本去重。
        duplicate = False
        for existing in kept:
            if existing.platform != item.platform:
                continue
            if text_similarity(f"{existing.title}{existing.snippet}", f"{item.title}{item.snippet}") >= config.MIN_TEXT_SIMILARITY:
                stats.by_text += 1
                duplicate = True
                break
        if duplicate:
            continue
        kept.append(item)

    return DedupeResult(kept=kept, stats=stats)
