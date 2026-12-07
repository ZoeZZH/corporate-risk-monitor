"""分层查询构造：控制 API 调用次数，不机械遍历别名 × 关键词。

层次：
1. 企业名称基础检索；
2. 风险类别组合检索（每类最多 3 个代表词，每查询最多 2 类）；
3. 特定来源检索（通过 API 的 include 站点过滤或查询词后缀实现）；
4. 补充检索由 pipeline 根据真实候选数量决定是否追加。
"""
from __future__ import annotations

from models import SearchRequest

MAX_QUERY_CHARS = 60
TERMS_PER_CATEGORY = 3
RISK_QUERIES = 2


def build_query_plan(request: SearchRequest) -> list[dict]:
    import config

    limit = min(request.max_queries, config.MAX_QUERIES_PER_SEARCH)
    categories = [c for c in request.risk_categories if c in config.RISK_CATEGORIES]
    selected = categories or ["财务风险", "持续经营风险", "劳动用工风险", "声誉风险"]
    aliases = [a for a in request.aliases if a and a != request.company]
    suffix = config.get_source_suffix(request.source)

    candidates: list[tuple[int, str]] = [(1, request.company)]

    for start, group_index in zip(range(0, len(selected), 2), range(RISK_QUERIES)):
        group = selected[start : start + 2]
        terms: list[str] = []
        for category in group:
            for term in config.RISK_CATEGORIES[category][:TERMS_PER_CATEGORY]:
                if term not in terms:
                    terms.append(term)
        candidates.append((2, f"{request.company} " + " ".join(terms[:6])))

    if aliases:
        candidates.append((1, f"{request.company} {'、'.join(aliases[:2])}"))
    if suffix:
        candidates.append((3, f"{request.company} {suffix}"))

    plan: list[dict] = []
    seen: set[str] = set()
    for layer, text in candidates:
        text = text.strip()[:MAX_QUERY_CHARS]
        if not text or text in seen:
            continue
        seen.add(text)
        plan.append({"text": text, "layer": layer, "supplement": False})
        if len(plan) >= limit:
            break
    return plan


def build_queries(request: SearchRequest) -> list[str]:
    """兼容旧调用：只返回查询文本。"""
    return [item["text"] for item in build_query_plan(request)]


def build_supplement_query(request: SearchRequest, used: set[str]) -> str | None:
    """结果过少时的补充查询：别名 + 风险同义词，不扩大时间范围。"""
    import config

    categories = [c for c in request.risk_categories if c in config.RISK_CATEGORIES]
    selected = categories or ["声誉风险", "财务风险"]
    aliases = [a for a in request.aliases if a and a != request.company]
    name = aliases[0] if aliases else request.company
    terms: list[str] = []
    for category in selected:
        for term in config.RISK_CATEGORIES[category][3:5]:
            if term not in terms:
                terms.append(term)
        if len(terms) >= 4:
            break
    query = f"{name} {' '.join(terms[:4]) or '风险 投诉'}"[:MAX_QUERY_CHARS]
    return None if query in used else query
