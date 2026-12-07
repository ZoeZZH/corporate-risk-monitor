"""基础相关性规则：为 AI 分析筛选候选，不冒充 AI 结论。

三级分类：
- high：标题/摘要明确出现目标企业全称并命中风险词；
- pending：有一定相关性（如仅命中简称、或只提到企业未提风险），保留待 AI 判断；
- low：明显无关（只有风险词没有企业、广告招聘推广、导航页等）。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from services.risk import matched_risk_terms
from utils.urls import normalize_text

AD_MARKERS = (
    "招聘", "薪资待遇", "立即申请", "投递简历", "优惠券", "促销",
    "限时折扣", "购买链接", "加盟代理", "课程报名", "广告投放",
)


@dataclass
class RelevanceResult:
    level: str
    score: int
    reason: str
    matched_terms: list[str] = field(default_factory=list)


def assess_relevance(
    company: str, aliases: list[str], title: str, snippet: str
) -> RelevanceResult:
    text = normalize_text(f"{title} {snippet}")
    names = [name for name in [company, *aliases] if name]
    name_hits = [name for name in names if normalize_text(name) in text]
    full_name_hit = bool(company and normalize_text(company) in text)
    terms = matched_risk_terms(f"{title} {snippet}")
    ad_hit = any(normalize_text(marker) in text for marker in AD_MARKERS)

    # 较长且具辨识度的别名（如品牌全称）也可作为明确证据；短别名仍需待确认。
    distinctive_alias = any(
        len(normalize_text(name)) >= 4 and name != company for name in name_hits
    )
    if name_hits and terms and (full_name_hit or distinctive_alias) and not ad_hit:
        evidence = f"企业全称「{company}」" if full_name_hit else f"辨识度较高的别名「{name_hits[0]}」"
        return RelevanceResult(
            "high", 3,
            f"标题/摘要同时命中{evidence}与风险词「{terms[0]}」；"
            "仅为规则判断，需 AI 核实风险是否属于该企业。",
            terms,
        )
    if name_hits and terms and not ad_hit:
        return RelevanceResult(
            "pending", 2,
            f"仅命中企业简称/别名「{name_hits[0]}」和风险词「{terms[0]}」；"
            "存在同名企业混淆可能，需 AI 核实。",
            terms,
        )
    if name_hits and not terms and not ad_hit:
        return RelevanceResult(
            "pending", 1,
            f"命中企业名称「{name_hits[0]}」但未发现明确风险词；"
            "可能是背景信息或间接线索，保留待 AI 判断。",
            [],
        )
    if ad_hit:
        return RelevanceResult("low", 0, "包含招聘/广告/促销等推广特征，按无关信息处理。", terms)
    if terms and not name_hits:
        return RelevanceResult("low", 0, "仅命中风险词，未出现目标企业或别名；可能属于其他企业。", terms)
    return RelevanceResult("low", 0, "未命中目标企业名称及风险词，明显无关。", [])
