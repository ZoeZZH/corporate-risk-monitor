"""演示模式：固定虚构企业与预置分析，不联网、不入库、不调用模型。"""
from __future__ import annotations

from datetime import datetime, timedelta

from ai_analysis.summary import build_evidence
from models import (
    AIAnalysisResult,
    AIReportResult,
    AnalysisStatus,
    OpinionRecord,
    RiskEvent,
    SearchRequest,
    SearchRun,
    SummaryReport,
)

DEMO_COMPANY = "云澜智造科技有限公司"
DEMO_ALIASES = ["云澜智造", "云澜科技"]
DEMO_NOTICE = (
    "演示模式固定展示虚构企业「云澜智造科技有限公司」；示例与用户填写的企业名无关，"
    "不联网检索、不调用模型、不写入数据库。"
)

DEMO_SAMPLES: list[dict] = [
    {
        "key": "normal_announcement",
        "title": "【演示数据·虚构】云澜智造发布三季度经营公告，订单交付正常",
        "summary": "虚构公告称三季度订单交付稳定，未披露重大异常事项。",
        "platform": "news",
        "content_type": "official",
        "relevance_level": "high",
        "relevance_score": 92.0,
        "risk_categories": [],
        "risk_level": "none",
        "evidence_level": "sufficient",
        "verification_status": "verified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "一般相关舆情",
        "event_summary": "虚构经营公告显示订单交付稳定。",
        "quote": "三季度订单交付稳定，未披露重大异常事项。",
        "accounting_implications": "无明确会计关注事项。",
        "suggested_verification": "正式尽调应核对公告原文与交易所披露文件。",
    },
    {
        "key": "financial_ar",
        "title": "【演示数据·虚构】分析文章称云澜智造应收账款周转放缓",
        "summary": "虚构分析文章称回款周期延长，尚未提供原始财务数据。",
        "platform": "weibo",
        "content_type": "news",
        "relevance_level": "high",
        "relevance_score": 88.0,
        "risk_categories": ["财务风险"],
        "risk_level": "medium",
        "evidence_level": "partial",
        "verification_status": "unverified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "重点风险线索",
        "event_summary": "有虚构文章提示应收账款周转放缓。",
        "quote": "文章称回款周期较上年同期延长，但未披露数据来源。",
        "accounting_implications": "可能涉及应收账款可收回性与预期信用损失评估。",
        "suggested_verification": "核查应收账款账龄表、期后回款记录及主要客户函证。",
    },
    {
        "key": "labor_dispute",
        "title": "【演示数据·虚构】员工反映工资发放延迟，企业称正在核实",
        "summary": "虚构帖子称部分员工工资延迟发放，另有虚构企业回应。",
        "platform": "xiaohongshu",
        "content_type": "leak",
        "relevance_level": "high",
        "relevance_score": 86.0,
        "risk_categories": ["劳动用工风险"],
        "risk_level": "medium",
        "evidence_level": "partial",
        "verification_status": "partially_verified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "待人工确认",
        "event_summary": "虚构员工反映工资延迟，企业回应正在核实。",
        "quote": "有员工称上月工资延迟发放，企业称正在核实。",
        "accounting_implications": "可能涉及应付职工薪酬、短期薪酬确认与现金流安排。",
        "suggested_verification": "核查工资发放银行流水、社保缴纳明细及劳动纠纷台账。",
    },
    {
        "key": "consumer_complaint",
        "title": "【演示数据·虚构】消费者投诉智能设备售后响应慢",
        "summary": "虚构消费者称售后响应滞后，暂未涉及批量质量问题。",
        "platform": "complaint",
        "content_type": "complaint",
        "relevance_level": "high",
        "relevance_score": 78.0,
        "risk_categories": ["声誉风险"],
        "risk_level": "low",
        "evidence_level": "insufficient",
        "verification_status": "unverified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "待人工确认",
        "event_summary": "虚构消费者投诉售后响应效率。",
        "quote": "售后工单超过一周未得到明确答复。",
        "accounting_implications": "单独投诉通常不直接形成会计影响；如批量出现，需关注预计负债与收入退回。",
        "suggested_verification": "核查售后投诉台账、退换货记录与产品质量检测报告。",
    },
    {
        "key": "official_clarification",
        "title": "【演示数据·虚构】云澜智造澄清大规模裁员传闻不实",
        "summary": "虚构官方声明称网传大规模裁员与事实不符。",
        "platform": "news",
        "content_type": "debunk",
        "relevance_level": "high",
        "relevance_score": 90.0,
        "risk_categories": ["官方回应"],
        "risk_level": "none",
        "evidence_level": "sufficient",
        "verification_status": "debunked",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "一般相关舆情",
        "event_summary": "虚构官方声明澄清大规模裁员传闻。",
        "quote": "公司声明网传大规模裁员与事实不符。",
        "accounting_implications": "辟谣信息不作为负面会计事项；应保留与原始传闻并列展示。",
        "suggested_verification": "核对官方公告原文、发布时间和媒体转载链。",
    },
    {
        "key": "supplier_payment",
        "title": "【演示数据·虚构】供应商称部分货款结算周期延长",
        "summary": "虚构供应商反馈结算周期延长，未提供合同或发票。",
        "platform": "zhihu",
        "content_type": "leak",
        "relevance_level": "high",
        "relevance_score": 82.0,
        "risk_categories": ["财务风险"],
        "risk_level": "medium",
        "evidence_level": "insufficient",
        "verification_status": "unverified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "待人工确认",
        "event_summary": "虚构供应商反馈货款结算周期延长。",
        "quote": "部分供应商称结算周期由三十天延长至六十天。",
        "accounting_implications": "可能涉及应付账款账期、现金流量安排与流动性披露。",
        "suggested_verification": "抽查采购合同、发票、付款审批单及供应商对账单。",
    },
    {
        "key": "major_customer",
        "title": "【演示数据·虚构】传闻称核心客户削减下半年订单",
        "summary": "虚构账号称核心客户削减订单，未披露客户名称。",
        "platform": "weibo",
        "content_type": "rumor",
        "relevance_level": "pending",
        "relevance_score": 68.0,
        "risk_categories": ["持续经营风险"],
        "risk_level": "medium",
        "evidence_level": "insufficient",
        "verification_status": "unverified",
        "entity_match": "unknown",
        "matched_entity": "",
        "review_group": "待人工确认",
        "event_summary": "虚构传闻称核心客户订单减少。",
        "quote": "有账号称某核心客户削减下半年订单。",
        "accounting_implications": "如属实，可能影响收入预测、存货跌价测试与资产减值评估。",
        "suggested_verification": "核查重大客户合同、订单台账及期后销售数据。",
    },
    {
        "key": "regulatory_history",
        "title": "【演示数据·虚构】历史回顾：两年前一次行政处罚被重新提及",
        "summary": "虚构历史处罚回顾，与当前报告期无直接对应关系。",
        "platform": "news",
        "content_type": "retrospective",
        "relevance_level": "pending",
        "relevance_score": 61.0,
        "risk_categories": ["法律合规风险"],
        "risk_level": "low",
        "evidence_level": "partial",
        "verification_status": "historical",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "待人工确认",
        "event_summary": "虚构历史行政处罚被重新提及。",
        "quote": "文章回顾两年前的一次行政处罚。",
        "accounting_implications": "历史事项不直接构成本期负债；应关注是否仍存在未决事项。",
        "suggested_verification": "核查处罚决定书、整改完成证明与当期未决诉讼清单。",
    },
    {
        "key": "management_change",
        "title": "【演示数据·虚构】云澜智造发布高管变动公告",
        "summary": "虚构公告称一名非核心高管因个人原因离职。",
        "platform": "news",
        "content_type": "official",
        "relevance_level": "high",
        "relevance_score": 74.0,
        "risk_categories": ["公司治理风险"],
        "risk_level": "low",
        "evidence_level": "sufficient",
        "verification_status": "verified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "一般相关舆情",
        "event_summary": "虚构公告披露一名非核心高管离职。",
        "quote": "因个人原因，一名高级管理人员辞任。",
        "accounting_implications": "通常不形成直接会计影响；如涉及关键管理人员，应关注治理稳定性。",
        "suggested_verification": "核对公告原文、岗位职责与授权审批矩阵。",
    },
    {
        "key": "quality_praise",
        "title": "【演示数据·虚构】行业媒体称云澜智造新品交付稳定",
        "summary": "虚构行业媒体正面报道，可作为正常经营信息背景。",
        "platform": "news",
        "content_type": "news",
        "relevance_level": "high",
        "relevance_score": 70.0,
        "risk_categories": [],
        "risk_level": "none",
        "evidence_level": "partial",
        "verification_status": "unverified",
        "entity_match": "exact",
        "matched_entity": DEMO_COMPANY,
        "review_group": "一般相关舆情",
        "event_summary": "虚构行业媒体报道新品交付稳定。",
        "quote": "报道称新品交付节奏稳定。",
        "accounting_implications": "正面消息不能替代财务证据。",
        "suggested_verification": "如用于尽调，核对客户验收单与收入确认政策。",
    },
    {
        "key": "same_name",
        "title": "【演示数据·虚构】同名“云澜商贸”开展促销活动",
        "summary": "虚构同名不同主体信息，用于演示主体消歧。",
        "platform": "web",
        "content_type": "other",
        "relevance_level": "low",
        "relevance_score": 12.0,
        "risk_categories": [],
        "risk_level": "none",
        "evidence_level": "unknown",
        "verification_status": "unknown",
        "entity_match": "mismatch",
        "matched_entity": "云澜商贸有限公司（虚构）",
        "review_group": "已排除的无关内容",
        "analysis_status": AnalysisStatus.PENDING,
        "event_summary": "同名主体信息，已排除。",
        "quote": "同名主体促销信息。",
        "accounting_implications": "",
        "suggested_verification": "",
    },
    {
        "key": "unrelated",
        "title": "【演示数据·虚构·无关】某餐饮品牌发布周末优惠活动",
        "summary": "虚构无关信息，用于演示低相关内容过滤。",
        "platform": "weibo",
        "content_type": "other",
        "relevance_level": "low",
        "relevance_score": 4.0,
        "risk_categories": [],
        "risk_level": "none",
        "evidence_level": "unknown",
        "verification_status": "unknown",
        "entity_match": "mismatch",
        "matched_entity": "无关餐饮品牌（虚构）",
        "review_group": "已排除的无关内容",
        "analysis_status": AnalysisStatus.PENDING,
        "event_summary": "无关信息，已排除。",
        "quote": "周末优惠活动。",
        "accounting_implications": "",
        "suggested_verification": "",
    },
    {
        "key": "factory_rumor",
        "title": "【演示数据·虚构】网帖称部分产线临时停工",
        "summary": "虚构网帖称产线临时停工，未给出可验证地点与时间。",
        "platform": "douyin",
        "content_type": "leak",
        "relevance_level": "pending",
        "relevance_score": 65.0,
        "risk_categories": ["持续经营风险"],
        "risk_level": "medium",
        "evidence_level": "insufficient",
        "verification_status": "unverified",
        "entity_match": "unknown",
        "matched_entity": "",
        "review_group": "待人工确认",
        "event_summary": "虚构网帖称部分产线临时停工。",
        "quote": "网帖称部分产线临时停工。",
        "accounting_implications": "如属实，可能涉及停工损失、存货成本与固定资产减值迹象。",
        "suggested_verification": "核查生产日报、停工记录、维修工单与资产减值测试底稿。",
    },
]


def _demo_record(spec: dict, index: int, now: datetime) -> OpinionRecord:
    analyzed = spec.get("analysis_status", AnalysisStatus.ANALYZED) == AnalysisStatus.ANALYZED
    quote = spec.get("quote", "虚构摘要片段。")
    risk_categories = list(spec.get("risk_categories", []))
    ai_result = None
    if analyzed:
        ai_result = AIAnalysisResult(
            entity_match=spec.get("entity_match", "unknown"),
            relevance_score=int(spec.get("relevance_score", 0)),
            risk_categories=risk_categories,
            risk_level=spec.get("risk_level", "unknown"),
            evidence_level=spec.get("evidence_level", "unknown"),
            accounting_implications=spec.get("accounting_implications", "无明确会计关注事项。"),
            suggested_verification=spec.get("suggested_verification", "需人工核验。"),
        )
    return OpinionRecord(
        id=f"demo-{spec['key']}",
        company=DEMO_COMPANY,
        title=spec["title"],
        summary=spec["summary"],
        url=f"https://example.com/demo/{spec['key']}",
        published_at=now - timedelta(days=index),
        published_at_raw=(now - timedelta(days=index)).strftime("%Y-%m-%d %H:%M"),
        time_status="known",
        time_precision="day",
        time_source="演示预置",
        discovered_at=now,
        platform=spec["platform"],
        channel="演示模式（虚构）",
        provider="演示模式（虚构）",
        source_query="预置演示样本",
        risk_categories=risk_categories,
        relevance_level=spec.get("relevance_level", "pending"),
        relevance_score=spec.get("relevance_score"),
        relevance_reason="虚构演示样本的预置相关性判断，不代表真实检索评分。",
        rule_relevance_level=spec.get("relevance_level", "pending"),
        risk_level=spec.get("risk_level", "unknown"),
        evidence_level=spec.get("evidence_level", "unknown"),
        content_type=spec.get("content_type", "other"),
        entity_match=spec.get("entity_match", "unknown"),
        matched_entity=spec.get("matched_entity", ""),
        verification_status=spec.get("verification_status", "unknown"),
        event_summary=spec.get("event_summary", ""),
        ai_reason=(
            "预置单条语义分析示例：仅用于展示主体消歧、证据充分度与会计关注事项字段，"
            "不是实时模型输出。"
            if analyzed else "该虚构样本未配置单条语义分析示例。"
        ),
        evidence=f"虚构摘要片段：{quote}",
        evidence_quotes=[quote],
        accounting_implications=spec.get("accounting_implications", ""),
        suggested_verification=spec.get("suggested_verification", ""),
        ai_result=ai_result,
        ai_model="demo-preset-analysis" if analyzed else "",
        ai_analyzed_at=now if analyzed else None,
        ai_usage={"source": "preset_demo"} if analyzed else {},
        review_group=spec.get("review_group", "尚未完成AI分析"),
        analysis_status=spec.get("analysis_status", AnalysisStatus.ANALYZED),
        link_status="unverified",
        is_demo=True,
    )


def build_demo_run(request: SearchRequest) -> SearchRun:
    now = datetime.now()
    run = SearchRun(
        company=DEMO_COMPANY,
        aliases=DEMO_ALIASES,
        time_preset=f"演示范围（{request.time_preset}）",
        source="预置虚构样本（不联网）",
        is_demo=True,
    )
    run.records = [_demo_record(spec, index, now) for index, spec in enumerate(DEMO_SAMPLES, start=1)]
    analyzed_count = sum(
        1 for item in run.records if item.analysis_status == AnalysisStatus.ANALYZED
    )
    run.metrics = {
        "raw_candidates": 18,
        "after_dedupe": len(run.records),
        "api_calls": 0,
        "high_relevance": sum(1 for item in run.records if item.relevance_level == "high"),
        "pending_relevance": sum(1 for item in run.records if item.relevance_level == "pending"),
        "excluded": sum(1 for item in run.records if item.review_group == "已排除的无关内容"),
        "unknown_kept": 0,
        "ai_analyzed": analyzed_count,
        "source": "preset_demo",
    }
    run.provider_status = {"演示模式（虚构）": "preset_demo"}
    run.query_log = [
        {
            "layer": "D",
            "text": "预置虚构样本（不联网）",
            "status": "preset_demo",
            "result_count": len(run.records),
            "elapsed_ms": 0,
            "provider": "演示模式（虚构）",
            "supplement": False,
        }
    ]
    run.ai_status = {"mode": "preset_demo", "analyzed": analyzed_count}
    run.notes = [
        DEMO_NOTICE,
        f"共 {len(run.records)} 条虚构样本，其中 {analyzed_count} 条带预置单条语义分析示例。",
        "所有链接均为 example.com 示例地址，不可用于事实核验。",
    ]
    return run


def build_demo_summary_report(run: SearchRun) -> SummaryReport:
    """基于同一批虚构样本生成预置综合报告；不调用 LLM、不写数据库。"""
    evidence = build_evidence(run.records, max_records=15)
    ref_map = {item.record_id: item.evidence_id for item in evidence}

    def refs(*keys: str) -> list[str]:
        return [ref_map[f"demo-{key}"] for key in keys if f"demo-{key}" in ref_map]

    events = [
        RiskEvent(
            event_id="E01",
            title="财务风险线索：回款周期与供应商账期",
            summary="虚构文章与供应商反馈指向回款和结算周期变化，但均未提供原始凭证，需作为候选线索核验。",
            risk_categories=["财务风险"],
            risk_level="medium",
            evidence_level="insufficient",
            evidence_refs=refs("financial_ar", "supplier_payment"),
            verification_status="unverified",
            accounting_implications="可能涉及应收账款预期信用损失、应付账款账期与现金流量披露。",
            suggested_verification="核查应收账款账龄表、期后回款记录、采购合同、发票及供应商对账单。",
        ),
        RiskEvent(
            event_id="E02",
            title="劳动用工争议：工资发放延迟说法",
            summary="虚构员工反映工资延迟发放，另有虚构企业回应正在核实，证据仍不充分。",
            risk_categories=["劳动用工风险"],
            risk_level="medium",
            evidence_level="partial",
            evidence_refs=refs("labor_dispute"),
            verification_status="partially_verified",
            accounting_implications="可能涉及应付职工薪酬确认时点、短期薪酬余额及现金流安排。",
            suggested_verification="核查工资发放银行流水、社保缴纳明细、劳动纠纷台账和管理层说明。",
        ),
        RiskEvent(
            event_id="E03",
            title="声誉与消费者投诉线索",
            summary="虚构消费者投诉售后响应慢，当前仅为单条投诉，不能推断为批量质量问题。",
            risk_categories=["声誉风险"],
            risk_level="low",
            evidence_level="insufficient",
            evidence_refs=refs("consumer_complaint"),
            verification_status="unverified",
            accounting_implications="单条投诉无直接会计影响；批量投诉时需关注预计负债、退换货与收入冲回。",
            suggested_verification="核查售后投诉台账、退换货记录、产品质量检测报告及客户沟通记录。",
        ),
        RiskEvent(
            event_id="E04",
            title="持续经营线索：订单与产线传闻",
            summary="虚构核心客户削减订单及产线临时停工说法均缺少可验证细节，需谨慎对待。",
            risk_categories=["持续经营风险"],
            risk_level="medium",
            evidence_level="insufficient",
            evidence_refs=refs("major_customer", "factory_rumor"),
            verification_status="unverified",
            accounting_implications="如属实，可能影响收入预测、存货跌价测试、停工损失与资产减值迹象判断。",
            suggested_verification="核查重大客户合同、订单台账、生产日报、停工记录及减值测试底稿。",
        ),
        RiskEvent(
            event_id="E05",
            title="官方澄清与治理信息",
            summary="虚构官方声明澄清大规模裁员传闻；另有虚构高管变动公告，均未被识别为负面事实。",
            risk_categories=["官方回应", "公司治理风险"],
            risk_level="none",
            evidence_level="sufficient",
            evidence_refs=refs("official_clarification", "management_change"),
            verification_status="verified",
            accounting_implications="澄清与常规治理信息不直接形成会计调整事项。",
            suggested_verification="核对官方公告原文、发布时间、岗位职责与授权审批矩阵。",
        ),
    ]
    events = [event for event in events if event.evidence_refs]
    for index, event in enumerate(events, start=1):
        event.event_id = f"E{index:02d}"

    result = AIReportResult(
        overall_summary=(
            "本演示批次围绕虚构企业云澜智造科技有限公司，共展示 13 条预置舆情样本，"
            "其中 11 条进入证据清单，2 条同名或无关信息被排除。样本呈现财务回款、劳动用工、"
            "消费者投诉和持续经营等候选线索，同时包含官方澄清与正常经营公告。"
            "以上均为虚构示例，不构成对企业真实状况的判断。"
        ),
        overall_risk_level="medium",
        key_events=events,
        risk_category_analysis={
            "财务风险": "2 条虚构线索指向回款与账期变化，但缺少原始凭证。",
            "劳动用工风险": "1 条虚构员工反馈并配套虚构企业回应，仍需人工核实。",
            "声誉风险": "1 条虚构消费者投诉，当前证据不足以推断批量质量问题。",
            "持续经营风险": "2 条虚构传闻涉及订单与产线，缺少可验证地点、客户和时间。",
            "官方回应": "1 条虚构澄清信息，应与原始传闻并列展示。",
            "公司治理风险": "1 条虚构高管变动公告，未形成直接会计影响。",
            "法律合规风险": "1 条虚构历史处罚回顾，与当前报告期无直接对应关系。",
        },
        accounting_implications=(
            "演示报告将会计关注事项限定为进一步调查方向：应收账款和可收回性、应付职工薪酬、"
            "应付账款账期、收入预测与存货减值迹象等；不认定重大错报、财务造假或持续经营重大不确定性。"
        ),
        due_diligence_suggestions=[
            "取得应收账款账龄表、期后回款流水和主要客户函证。",
            "抽查工资发放银行流水、社保缴纳明细和劳动纠纷台账。",
            "核查售后投诉台账、退换货记录和产品质量检测报告。",
            "核对重大客户合同、订单台账、生产日报和停工记录。",
            "将官方澄清与原始传闻并列留档，不单独采信任一方。",
        ],
        data_limitations=(
            "本报告为预置演示分析，使用 13 条虚构样本和 example.com 示例链接，"
            "未调用真实搜索 API 或实时模型；未读取完整原文，证据充分度与核实状态均为教学展示。"
            "同名主体与无关信息已被排除，不代表真实互联网舆情总体。"
        ),
        confidence_note="所有结论均为演示性风险线索归纳，不是审计结论，也不得用于事实判断。",
        evidence_refs=sorted({ref for event in events for ref in event.evidence_refs}),
    )
    analyzed_count = sum(
        1 for item in run.records if item.analysis_status == AnalysisStatus.ANALYZED
    )
    return SummaryReport(
        run_id=run.id,
        company=DEMO_COMPANY,
        model="demo-preset-analysis",
        prompt_version="demo-v1",
        status="success",
        report=result,
        evidence=evidence,
        warnings=[],
        notes=[
            "预置演示分析：非实时 AI 模型输出，非真实搜索结果。",
            "所有样本和证据链接均为虚构示例（example.com）。",
            "会计关注事项仅用于展示报表项目与核查资料之间的对应关系，不构成审计结论。",
        ],
        usage={
            "source": "preset_demo",
            "summary_calls": 0,
            "analysis_scope": f"虚构样本 {len(run.records)} 条；演示范围；未联网检索",
            "data_sources": ["预置虚构样本", "example.com 示例链接", "无真实 API 调用"],
        },
        input_record_count=len(run.records),
        analyzed_count=analyzed_count,
        is_demo=True,
    )
