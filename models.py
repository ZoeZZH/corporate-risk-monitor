"""统一数据模型：所有数据源和后续分析模块都使用这里的结构。"""
from __future__ import annotations

import re
from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


class ProviderStatus(str, Enum):
    OK = "ok"
    NO_RESULTS = "no_results"
    NOT_CONFIGURED = "not_configured"
    FAILED = "failed"
    CAPTCHA_REQUIRED = "captcha_required"
    SKIPPED = "skipped"


class AnalysisStatus(str, Enum):
    PENDING = "pending"
    ANALYZED = "analyzed"
    FAILED = "failed"


class RawSearchResult(BaseModel):
    """搜索数据源返回的原始候选，尚未经过清洗和 AI 分析。"""

    provider: str
    platform: str = "web"
    title: str = ""
    url: str
    snippet: str = ""
    site_name: str = ""
    published_at: datetime | None = None
    published_at_raw: str = ""
    published_at_source: str = ""
    time_precision: str = "unknown"
    time_note: str = ""
    is_navigational: bool = False
    normalized_url: str = ""
    content_id: str = ""
    source_query: str = ""
    rank: int = 0

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str) -> str:
        value = (value or "").strip()
        if not value.startswith(("http://", "https://")):
            raise ValueError("原始链接必须是 http/https URL")
        return value


class ProviderResponse(BaseModel):
    provider: str
    status: ProviderStatus
    message: str = ""
    results: list[RawSearchResult] = Field(default_factory=list)
    elapsed_ms: int = 0


class CompanyProfile(BaseModel):
    """用于 AI 企业主体消歧的档案；全部字段均可为空。"""

    name: str = ""
    aliases: list[str] = Field(default_factory=list)
    industry: str = ""
    region: str = ""
    main_business: str = ""
    subsidiaries: list[str] = Field(default_factory=list)
    brands: list[str] = Field(default_factory=list)
    excluded_terms: list[str] = Field(default_factory=list)


class AIAnalysisResult(BaseModel):
    """AI 对单条舆情的语义分析结果。未知信息允许为空或 unknown。"""

    entity_match: str = "unknown"  # matched / affiliated / mismatched / unknown
    matched_entity: str = ""
    relevance_score: int = Field(default=0, ge=0, le=100)
    relevance_level: str = "pending"  # high / pending / low
    risk_categories: list[str] = Field(default_factory=list)
    sentiment: str = "unknown"  # positive / neutral / negative / mixed / unknown
    risk_level: str = "unknown"  # high / medium / low / none / unknown
    evidence_level: str = "unknown"  # sufficient / partial / insufficient / unknown
    content_type: str = "other"  # news / official / leak / complaint / rumor / debunk / retrospective / other
    verification_status: str = "unverified"  # unverified / partially_verified / verified / debunked / historical
    event_summary: str = ""
    analysis_reason: str = ""
    evidence_quotes: list[str] = Field(default_factory=list)
    accounting_implications: str = ""
    suggested_verification: str = ""
    analysis_status: str = "analyzed"

    @field_validator("relevance_level", mode="before")
    @classmethod
    def normalize_relevance(cls, value: Any) -> str:
        mapping = {"高相关": "high", "待确认": "pending", "低相关": "low"}
        return mapping.get(str(value), str(value))

    @field_validator("risk_level", mode="before")
    @classmethod
    def normalize_risk(cls, value: Any) -> str:
        mapping = {
            "高": "high", "中": "medium", "低": "low",
            "无明显风险": "none", "无法判断": "unknown",
        }
        return mapping.get(str(value), str(value))

    @field_validator("evidence_level", mode="before")
    @classmethod
    def normalize_evidence(cls, value: Any) -> str:
        mapping = {
            "证据较充分": "sufficient", "部分证据": "partial",
            "证据不足": "insufficient", "无法判断": "unknown",
        }
        return mapping.get(str(value), str(value))

    @field_validator("entity_match", mode="before")
    @classmethod
    def normalize_entity(cls, value: Any) -> str:
        mapping = {
            "匹配": "matched", "关联企业": "affiliated",
            "不匹配": "mismatched", "无法确定": "unknown",
        }
        return mapping.get(str(value), str(value))

    @field_validator("sentiment", mode="before")
    @classmethod
    def normalize_sentiment(cls, value: Any) -> str:
        mapping = {
            "正面": "positive", "中性": "neutral", "负面": "negative",
            "混合": "mixed", "未知": "unknown",
        }
        return mapping.get(str(value), str(value))

    @field_validator("verification_status", mode="before")
    @classmethod
    def normalize_verification(cls, value: Any) -> str:
        mapping = {
            "未经核实": "unverified", "部分核实": "partially_verified",
            "已核实": "verified", "已辟谣": "debunked",
            "历史事件": "historical", "未知": "unknown",
        }
        return mapping.get(str(value), str(value))

    @field_validator("content_type", mode="before")
    @classmethod
    def normalize_content_type(cls, value: Any) -> str:
        mapping = {
            "新闻报道": "news", "官方公告": "official", "个人爆料": "leak",
            "消费者投诉": "complaint", "传闻": "rumor", "辟谣": "debunk",
            "历史回顾": "retrospective", "其他": "other",
        }
        return mapping.get(str(value), str(value))


class SummaryEvidence(BaseModel):
    """综合报告中的一条可追溯证据；S01/S02 编号只在本次报告内有效。"""

    evidence_id: str
    record_id: str
    title: str = ""
    url: str
    published_at: str = ""
    platform: str = ""
    risk_categories: list[str] = Field(default_factory=list)
    risk_level: str = "unknown"
    evidence_level: str = "unknown"
    entity_match: str = "unknown"
    verification_status: str = "unknown"
    review_group: str = ""
    quote: str = ""
    relevance_score: float | None = None


class RiskEvent(BaseModel):
    """综合报告中的重点风险事件；必须至少引用一个 Sxx 证据编号。"""

    event_id: str = ""
    title: str = ""
    summary: str = ""
    risk_categories: list[str] = Field(default_factory=list)
    risk_level: str = "unknown"
    evidence_level: str = "unknown"
    evidence_refs: list[str] = Field(default_factory=list)
    verification_status: str = "unknown"
    accounting_implications: str = ""
    suggested_verification: str = ""

    @field_validator("risk_level", mode="before")
    @classmethod
    def normalize_risk(cls, value: Any) -> str:
        mapping = {
            "高": "high", "中": "medium", "低": "low",
            "无明显风险": "none", "无法判断": "unknown",
        }
        return mapping.get(str(value), str(value)) if value is not None else "unknown"

    @field_validator("evidence_level", mode="before")
    @classmethod
    def normalize_evidence(cls, value: Any) -> str:
        mapping = {
            "证据较充分": "sufficient", "部分证据": "partial",
            "证据不足": "insufficient", "无法判断": "unknown",
        }
        return mapping.get(str(value), str(value)) if value is not None else "unknown"

    @field_validator("verification_status", mode="before")
    @classmethod
    def normalize_verification(cls, value: Any) -> str:
        mapping = {
            "未经核实": "unverified", "部分核实": "partially_verified",
            "已核实": "verified", "已辟谣": "debunked",
            "历史事件": "historical", "未知": "unknown",
        }
        return mapping.get(str(value), str(value)) if value is not None else "unknown"


class AIReportResult(BaseModel):
    """大模型输出的结构化综合分析结果。"""

    overall_summary: str = ""
    overall_risk_level: str = "unknown"
    key_events: list[RiskEvent] = Field(default_factory=list)
    risk_category_analysis: dict[str, str] = Field(default_factory=dict)
    accounting_implications: str = ""
    due_diligence_suggestions: list[str] = Field(default_factory=list)
    data_limitations: str = ""
    confidence_note: str = ""
    evidence_refs: list[str] = Field(default_factory=list)

    @field_validator("overall_risk_level", mode="before")
    @classmethod
    def normalize_overall_risk(cls, value: Any) -> str:
        mapping = {
            "高": "high", "中": "medium", "低": "low",
            "无明显风险": "none", "无法判断": "unknown",
        }
        return mapping.get(str(value), str(value)) if value is not None else "unknown"

    @field_validator("risk_category_analysis", mode="before")
    @classmethod
    def normalize_category_analysis(cls, value: Any) -> Any:
        if isinstance(value, list):
            normalized: dict[str, str] = {}
            for item in value:
                if not isinstance(item, dict):
                    continue
                category = str(item.get("category") or item.get("风险类别") or "").strip()
                analysis = str(
                    item.get("analysis") or item.get("分析") or item.get("summary") or ""
                ).strip()
                if category:
                    normalized[category] = analysis
            return normalized
        return value or {}

    @field_validator("due_diligence_suggestions", mode="before")
    @classmethod
    def normalize_suggestions(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [part.strip() for part in re.split(r"[\n；;]+", value) if part.strip()]
        return value or []


class SummaryReport(BaseModel):
    """一次综合报告生成结果；成功报告会保存到 SQLite 供历史回看。"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    cache_key: str = ""
    run_id: str = ""
    company: str
    created_at: datetime = Field(default_factory=datetime.now)
    model: str = ""
    prompt_version: str = ""
    status: str = "success"  # success / skipped / failed / no_data
    error: str = ""
    report: AIReportResult | None = None
    evidence: list[SummaryEvidence] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    usage: dict = Field(default_factory=dict)
    input_record_count: int = 0
    analyzed_count: int = 0
    cache_hit: bool = False
    is_demo: bool = False


class SearchRequest(BaseModel):
    """一次舆情搜索的输入参数。"""

    company: str = Field(min_length=1)
    aliases: list[str] = Field(default_factory=list)
    time_preset: str = "最近30天"
    custom_start: date | None = None
    custom_end: date | None = None
    risk_categories: list[str] = Field(default_factory=list)
    source: str = "综合网页"
    max_queries: int = 4
    max_results: int = 20
    include_unknown_time: bool = False
    verify_links: bool = False
    enable_ai: bool = False
    max_ai_items: int = 10
    force_reanalyze: bool = False
    profile: CompanyProfile | None = None

    @field_validator("company", mode="before")
    @classmethod
    def strip_company(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @field_validator("aliases", "risk_categories", mode="before")
    @classmethod
    def split_terms(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = re.split(r"[,，、\s]+", value)
        if isinstance(value, list):
            return [item.strip() for item in value if isinstance(item, str) and item.strip()]
        return value

    @model_validator(mode="after")
    def validate_dates(self) -> SearchRequest:
        if self.time_preset == "自定义" and (not self.custom_start or not self.custom_end):
            raise ValueError("自定义时间范围需要同时提供开始和结束日期")
        if self.max_queries < 1:
            raise ValueError("max_queries 至少为 1")
        if not 1 <= self.max_results <= 50:
            raise ValueError("max_results 需在 1 到 50 之间")
        if not 1 <= self.max_ai_items <= 50:
            raise ValueError("max_ai_items 需在 1 到 50 之间")
        return self


class OpinionRecord(BaseModel):
    """统一舆情记录。未知信息保持为空，不虚构补齐。"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    company: str
    title: str = ""
    summary: str = ""
    platform: str = "web"
    url: str
    published_at: datetime | None = None
    published_at_raw: str = ""
    time_status: str = "unknown"  # known / unknown
    time_precision: str = "unknown"  # minute / day / month_day / relative / unknown
    time_source: str = ""
    time_note: str = ""
    discovered_at: datetime = Field(default_factory=datetime.now)
    channel: str = ""  # 数据获取渠道，如「博查 Web Search」；platform 是原始来源平台
    matched_query: str = ""
    matched_terms: list[str] = Field(default_factory=list)
    link_status: str = "unverified"  # verified/login_required/restricted/deleted/unverified
    normalized_url: str = ""
    risk_categories: list[str] = Field(default_factory=list)
    rule_relevance_level: str = "unknown"  # 规则判断结果，AI 分析后仍保留
    relevance_level: str = "unknown"  # high / pending / low，AI 分析成功后更新
    relevance_reason: str = ""  # 规则判断依据，不是 AI 分析结论
    sentiment: str = "unknown"
    relevance_score: float | None = None
    risk_level: str = "unknown"
    evidence_level: str = "unknown"
    content_type: str = "other"
    verification_status: str = "unknown"
    entity_match: str = "unknown"
    matched_entity: str = ""
    event_summary: str = ""
    ai_reason: str = ""
    evidence: str = ""
    evidence_quotes: list[str] = Field(default_factory=list)
    accounting_implications: str = ""
    suggested_verification: str = ""
    review_group: str = "尚未完成AI分析"
    ai_result: AIAnalysisResult | None = None
    ai_error: str = ""
    ai_warnings: list[str] = Field(default_factory=list)
    ai_model: str = ""
    ai_analyzed_at: datetime | None = None
    ai_usage: dict = Field(default_factory=dict)
    ai_cache_hit: bool = False
    analysis_status: AnalysisStatus = AnalysisStatus.PENDING
    provider: str = ""
    content_id: str = ""
    source_query: str = ""
    is_demo: bool = False
    dedupe_group: str = ""


class SearchRun(BaseModel):
    """一次搜索的完整结果，便于历史回看与导出。"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    company: str
    aliases: list[str] = Field(default_factory=list)
    time_preset: str = ""
    custom_start: date | None = None
    custom_end: date | None = None
    risk_categories: list[str] = Field(default_factory=list)
    source: str = "综合网页"
    created_at: datetime = Field(default_factory=datetime.now)
    records: list[OpinionRecord] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    provider_status: dict[str, str] = Field(default_factory=dict)
    query_log: list[dict] = Field(default_factory=list)
    metrics: dict = Field(default_factory=dict)
    ai_log: list[dict] = Field(default_factory=list)
    ai_status: dict = Field(default_factory=dict)
    is_demo: bool = False
