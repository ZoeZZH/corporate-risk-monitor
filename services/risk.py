"""基于关键词的规则打标：只生成候选标签，最终由 AI 语义分析确认。"""
from __future__ import annotations

from config import RISK_CATEGORIES
from utils.urls import normalize_text

# 仅对真实样本中已观察到的误判词做窄范围例外，不扩大到其他风险词。
NEGATION_WINDOW = 40
NEGATION_MARKERS = ("不构成", "不属于", "不存在", "未构成", "未涉及")
REGULATION_PREFIX = "交易与"
REGULATION_SUFFIXES = ("等法律法规", "等规定", "等规范性文件")


def _is_effective_occurrence(normalized: str, term: str, start: int, end: int) -> bool:
    if term != "关联交易":
        return True
    prefix = normalized[max(0, start - NEGATION_WINDOW):start]
    if any(marker in prefix for marker in NEGATION_MARKERS):
        return False
    suffix = normalized[end:end + 20]
    if normalized[max(0, start - len(REGULATION_PREFIX)):start] == REGULATION_PREFIX:
        if suffix.startswith(REGULATION_SUFFIXES):
            return False
    return True


def _matched_terms(normalized: str) -> list[str]:
    terms_found: list[str] = []
    for terms in RISK_CATEGORIES.values():
        for term in terms:
            needle = normalize_text(term)
            cursor = 0
            while True:
                index = normalized.find(needle, cursor)
                if index < 0:
                    break
                if _is_effective_occurrence(normalized, term, index, index + len(needle)):
                    terms_found.append(term)
                    break
                cursor = index + len(needle)
    return terms_found


def matched_risk_terms(text: str) -> list[str]:
    return _matched_terms(normalize_text(text))


def tag_risk_categories(text: str) -> list[str]:
    found = set(matched_risk_terms(text))
    tags: list[str] = []
    for category, terms in RISK_CATEGORIES.items():
        if any(term in found for term in terms):
            tags.append(category)
    return tags
