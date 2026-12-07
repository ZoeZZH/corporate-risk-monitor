"""舆情监控小程序 — Streamlit 本地界面。

运行：streamlit run app.py
"""
from __future__ import annotations

import io
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

import config
from ai_analysis.service import analyze_record, apply_outcome
from ai_analysis.summary import generate_summary_report
from config import DISCLAIMER, PLATFORM_SITE_FILTERS, RISK_CATEGORIES, TIME_PRESETS
from database import (
    get_latest_summary_for_run,
    get_run,
    init_db,
    list_runs,
    save_run,
)
from models import CompanyProfile, SearchRequest
from services.demo import build_demo_run, build_demo_summary_report
from services.pipeline import run_search
from utils.report_export import (
    report_accounting_frame,
    report_data_sources,
    report_evidence_frame,
    report_nature,
    report_risk_frame,
    report_scope,
    report_to_excel_bytes,
    report_to_html,
    report_to_markdown,
)

st.set_page_config(page_title="舆情监控小程序", layout="wide")
config.configure_logging()
init_db()

PLATFORM_LABELS = {
    "xiaohongshu": "小红书",
    "douyin": "抖音",
    "weibo": "微博",
    "zhihu": "知乎",
    "weixin": "微信公众号",
    "news": "新闻媒体",
    "government": "政府网站",
    "web": "网页/其他",
}
ANALYSIS_LABELS = {
    "pending": "待分析",
    "analyzed": "已分析",
    "failed": "分析失败",
}
DEFAULT_CATEGORIES = ["财务风险", "持续经营风险", "劳动用工风险", "声誉风险"]
APP_VERSION = "v1.0.0"

COLOR_TOKENS = {
    "navy": "#0B2545",
    "steel": "#1F4E79",
    "bg": "#F4F6F8",
    "surface": "#FFFFFF",
    "surface_alt": "#EAF0F6",
    "border": "#C7D3E0",
    "chart_grid": "#E4EAF0",
    "chart_3": "#3F6F97",
    "chart_4": "#6B8FA8",
    "chart_5": "#93A9BA",
    "text_primary": "#172B4D",
    "text_secondary": "#34495E",
    "text_muted": "#4A5B6F",
    "white": "#FFFFFF",
    "risk_red": "#B3261E",
    "warning_orange": "#A85B00",
    "info_blue": "#1F4E79",
    "success_green": "#1B6E3C",
    "warning_bg": "#FFF4E5",
    "warning_text": "#6B3F00",
    "warning_border": "#D99A2B",
    "info_bg": "#EAF2FB",
    "info_text": "#17365D",
    "info_border": "#8FB8DE",
    "success_bg": "#E8F5E9",
    "success_text": "#1B5E20",
    "success_border": "#79C287",
    "error_bg": "#FDECEA",
    "error_text": "#8C1D18",
    "error_border": "#E28A82",
}
NAVY = COLOR_TOKENS["navy"]
STEEL = COLOR_TOKENS["steel"]
RED = COLOR_TOKENS["risk_red"]
ORANGE = COLOR_TOKENS["warning_orange"]
CHART_COLORS = [
    COLOR_TOKENS["navy"],
    COLOR_TOKENS["steel"],
    COLOR_TOKENS["chart_3"],
    COLOR_TOKENS["chart_4"],
    COLOR_TOKENS["chart_5"],
]


def _css_variables() -> str:
    return "\n".join(
        f"--{name.replace('_', '-')}: {value};" for name, value in COLOR_TOKENS.items()
    )


def _apply_workbench_style() -> None:
    st.markdown(
        f"""
        <style>
        :root {{
            {_css_variables()}
            --ink: var(--text-primary);
            --muted: var(--text-secondary);
        }}
        .stApp, [data-testid="stAppViewContainer"] {{
            background: var(--bg);
            color: var(--text-primary);
            font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
        }}
        [data-testid="stHeader"] {{ background: var(--navy); color: var(--white); }}
        [data-testid="stHeader"] * {{ color: var(--white); }}
        [data-testid="stSidebar"] {{
            background: var(--surface);
            color: var(--text-primary);
            border-right: 1px solid var(--border);
        }}
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {{ color: var(--navy) !important; }}
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
            color: var(--text-secondary) !important;
        }}
        h1, h2, h3, h4 {{ color: var(--navy) !important; }}
        .stCaption p, [data-testid="stCaptionContainer"] p {{
            color: var(--text-secondary) !important;
        }}
        [data-testid="stWidgetLabel"] p,
        [data-testid="stForm"] label,
        .stTextInput label,
        .stSelectbox label,
        .stMultiselect label {{ color: var(--text-primary) !important; }}
        input::placeholder, textarea::placeholder {{
            color: var(--text-muted) !important;
            opacity: 1;
        }}
        [data-testid="stTooltipIcon"] {{ color: var(--text-secondary) !important; }}
        [data-testid="stMetric"] {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 1px 2px rgba(11, 37, 69, 0.06);
            color: var(--text-primary);
        }}
        [data-testid="stMetricLabel"] p,
        [data-testid="stMetricHelp"] {{ color: var(--text-secondary) !important; font-size: 0.82rem; }}
        [data-testid="stMetricValue"] {{ color: var(--navy) !important; font-weight: 700; }}
        [data-testid="stTabs"] [role="tab"] {{
            color: var(--text-secondary) !important;
            font-weight: 600;
            padding: 0.65rem 1rem;
            border-radius: 8px 8px 0 0;
        }}
        [data-testid="stTabs"] [aria-selected="true"] {{
            color: var(--navy) !important;
            border-bottom: 3px solid var(--steel);
            background: var(--surface);
        }}
        div[data-testid="stExpander"] {{
            border: 1px solid var(--border);
            border-radius: 10px;
            background: var(--surface);
            color: var(--text-primary);
        }}
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] [data-testid="stExpanderHeader"] {{
            color: var(--navy) !important;
        }}
        div[data-testid="stExpander"] p,
        div[data-testid="stExpander"] label {{ color: var(--text-secondary) !important; }}
        .stButton > button {{
            background: var(--navy);
            color: var(--white);
            border: 1px solid var(--navy);
            border-radius: 8px;
        }}
        .stButton > button:hover {{ background: var(--steel); }}
        .stButton > button:disabled {{
            background: var(--surface-alt);
            color: var(--text-muted);
            border-color: var(--border);
        }}
        .stDownloadButton > button {{
            background: var(--surface);
            color: var(--navy) !important;
            border: 1px solid var(--steel);
            border-radius: 8px;
        }}
        .stAlert {{ border-radius: 8px; border: 1px solid var(--border); }}
        .stAlert p, .stAlert li {{ color: inherit !important; }}
        .stInfo {{
            background: var(--info-bg) !important;
            color: var(--info-text) !important;
            border-color: var(--info-border) !important;
        }}
        .stWarning {{
            background: var(--warning-bg) !important;
            color: var(--warning-text) !important;
            border-color: var(--warning-border) !important;
        }}
        .stSuccess {{
            background: var(--success-bg) !important;
            color: var(--success-text) !important;
            border-color: var(--success-border) !important;
        }}
        .stError {{
            background: var(--error-bg) !important;
            color: var(--error-text) !important;
            border-color: var(--error-border) !important;
        }}
        [data-testid="stDataFrame"] {{
            background: var(--surface);
            color: var(--text-primary);
            border: 1px solid var(--border);
            border-radius: 10px;
        }}
        [data-testid="stDataFrame"] * {{ color: var(--text-primary); }}
        [data-testid="stDataFrame"] a {{ color: var(--steel); }}
        [data-testid="stPlotlyChart"] {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
        }}
        hr {{ border-color: var(--border); }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _active_run():
    run = st.session_state.get("current_run")
    if run is not None:
        return run
    runs = list_runs(limit=1)
    return get_run(runs[0]["id"]) if runs else None


def _active_records() -> tuple[list, bool]:
    run = _active_run()
    if run is not None:
        return run.records, bool(run.is_demo)
    return [], False


def _records_to_frame(records) -> pd.DataFrame:
    rows = []
    for item in records:
        rows.append(
            {
                "标题": item.title or "（无标题）",
                "来源平台": PLATFORM_LABELS.get(item.platform, item.platform),
                "发布时间": item.published_at.strftime("%Y-%m-%d %H:%M") if item.published_at else "时间未知",
                "时间状态": "时间未知" if item.time_status == "unknown" else "已确认",
                "时间精度": item.time_precision,
                "获取渠道": item.channel or item.provider,
                "风险类别": "、".join(item.risk_categories) if item.risk_categories else "待确认",
                "风险等级": item.risk_level,
                "相关性": {"high": "高相关", "pending": "待确认", "low": "低相关"}.get(
                    item.relevance_level, item.relevance_level
                ),
                "规则依据": item.relevance_reason,
                "命中词": "、".join(item.matched_terms),
                "链接状态": {
                    "verified": "已验证可访问", "login_required": "需要登录",
                    "restricted": "访问受限", "deleted": "内容可能已删除",
                    "unverified": "尚未验证",
                }.get(item.link_status, item.link_status),
                "分析状态": ANALYSIS_LABELS.get(
                    item.analysis_status.value
                    if hasattr(item.analysis_status, "value")
                    else item.analysis_status,
                    str(item.analysis_status),
                ),
                "AI 分组": item.review_group,
                "主体匹配": {
                    "matched": "目标企业", "affiliated": "关联企业",
                    "mismatched": "不匹配", "unknown": "无法确定",
                }.get(item.entity_match, item.entity_match),
                "实际主体": item.matched_entity,
                "相关性评分": item.relevance_score,
                "证据充分度": {
                    "sufficient": "证据较充分", "partial": "部分证据",
                    "insufficient": "证据不足", "unknown": "无法判断",
                }.get(item.evidence_level, item.evidence_level),
                "核实状态": {
                    "unverified": "未经核实", "partially_verified": "部分核实",
                    "verified": "已核实", "debunked": "已辟谣",
                    "historical": "历史事件", "unknown": "未知",
                }.get(item.verification_status, item.verification_status),
                "原文链接": item.url,
                "内容摘要": item.summary,
                "事件概括": item.event_summary,
                "AI 分析理由": item.ai_reason or "尚未完成 AI 分析，本条仅为原始检索线索。",
                "证据片段": item.evidence or "",
                "会计关注": item.accounting_implications,
                "核实建议": item.suggested_verification,
                "AI 异常": "；".join(
                    [item.ai_error] + list(item.ai_warnings)
                ).strip("；"),
            }
        )
    return pd.DataFrame(rows)


def _demo_report_for_run(run):
    reports = st.session_state.setdefault("demo_summary_reports", {})
    if run.id not in reports:
        reports[run.id] = build_demo_summary_report(run)
    return reports[run.id]


def _short_text(value: object, limit: int = 120) -> str:
    text = " ".join(str(value or "").split())
    return text[:limit] + ("…" if len(text) > limit else "")


def _analysis_value(record) -> str:
    value = record.analysis_status
    return getattr(value, "value", str(value))


def _dashboard_values(run, records: list) -> dict:
    metrics = run.metrics if run is not None else {}
    analyzed = sum(1 for item in records if _analysis_value(item) == "analyzed")
    pending_analysis = len(records) - analyzed
    high_relevance = sum(1 for item in records if item.relevance_level == "high")
    risk_candidates = sum(
        1 for item in records
        if item.review_group != "已排除的无关内容"
        and item.relevance_level in {"high", "pending"}
        and any(category != "官方回应" for category in item.risk_categories)
    )
    to_verify = sum(
        1 for item in records
        if item.evidence_level in {"insufficient", "unknown"}
        or item.verification_status in {"unverified", "partially_verified"}
    )
    return {
        "raw": metrics.get("raw_candidates", "—"),
        "deduped": metrics.get("after_dedupe", "—"),
        "high_relevance": high_relevance,
        "risk_candidates": risk_candidates,
        "analyzed": analyzed,
        "pending_analysis": pending_analysis,
        "to_verify": to_verify,
    }


def _style_figure(fig):
    fig.update_layout(
        paper_bgcolor=COLOR_TOKENS["surface"],
        plot_bgcolor=COLOR_TOKENS["surface"],
        font={
            "family": "Microsoft YaHei, PingFang SC, Segoe UI",
            "color": COLOR_TOKENS["text_primary"],
            "size": 12,
        },
        title={"font": {"color": COLOR_TOKENS["navy"], "size": 16}},
        margin={"l": 24, "r": 24, "t": 56, "b": 24},
        height=320,
        legend={
            "orientation": "h",
            "y": -0.15,
            "font": {"color": COLOR_TOKENS["text_secondary"]},
        },
    )
    fig.update_xaxes(
        gridcolor=COLOR_TOKENS["chart_grid"],
        zeroline=False,
        color=COLOR_TOKENS["text_secondary"],
        title_font={"color": COLOR_TOKENS["text_secondary"]},
        tickfont={"color": COLOR_TOKENS["text_secondary"]},
    )
    fig.update_yaxes(
        gridcolor=COLOR_TOKENS["chart_grid"],
        zeroline=False,
        color=COLOR_TOKENS["text_secondary"],
        title_font={"color": COLOR_TOKENS["text_secondary"]},
        tickfont={"color": COLOR_TOKENS["text_secondary"]},
    )
    return fig


def _render_dashboard(run, records: list, is_demo: bool) -> None:
    st.subheader("数据概览")
    if is_demo:
        st.warning("当前展示的是演示模式虚构数据，仅用于界面检查，不能作为真实舆情结论。")
    if not records:
        st.info("当前批次暂无舆情记录。请先执行检索，或在历史记录中选择已有批次。")
        return

    values = _dashboard_values(run, records)
    row1 = st.columns(3)
    row2 = st.columns(3)
    row1[0].metric("原始搜索结果", values["raw"])
    row1[1].metric("去重后候选", values["deduped"])
    row1[2].metric("高相关舆情", values["high_relevance"])
    row2[0].metric("风险候选线索", values["risk_candidates"])
    row2[1].metric("AI 已分析", values["analyzed"])
    row2[2].metric("待分析", values["pending_analysis"])
    st.caption(
        f"另有 {values['to_verify']} 条信息待核实。统计仅基于当前批次："
        "规则匹配只生成候选线索，不等同于已证实风险事件；AI 结果需人工复核。"
    )

    frame = _records_to_frame(records)
    exploded = frame.assign(风险类别=frame["风险类别"].str.split("、")).explode("风险类别")
    exploded = exploded[exploded["风险类别"].notna() & (exploded["风险类别"] != "待确认")]
    chart_col1, chart_col2 = st.columns(2)
    if not exploded.empty:
        risk_counts = (
            exploded["风险类别"].value_counts().rename_axis("主题").reset_index(name="数量")
        )
        fig = px.bar(
            risk_counts,
            x="主题",
            y="数量",
            title="风险主题候选分布（已收集样本）",
            color_discrete_sequence=[STEEL],
        )
        chart_col1.plotly_chart(_style_figure(fig), width="stretch")
    else:
        chart_col1.info("当前样本没有可统计的风险主题标签。")

    platform_counts = frame["来源平台"].value_counts().rename_axis("平台").reset_index(name="数量")
    if not platform_counts.empty:
        fig = px.pie(
            platform_counts,
            names="平台",
            values="数量",
            title="信息来源分布（已收集样本）",
            color_discrete_sequence=CHART_COLORS,
        )
        chart_col2.plotly_chart(_style_figure(fig), width="stretch")
    else:
        chart_col2.info("当前样本没有可统计的来源信息。")

    dated = frame[frame["时间状态"] == "已确认"].copy()
    if not dated.empty:
        dated["日期"] = pd.to_datetime(dated["发布时间"], errors="coerce").dt.date
        trend = dated.dropna(subset=["日期"]).groupby("日期").size().reset_index(name="数量")
    else:
        trend = pd.DataFrame(columns=["日期", "数量"])
    if not trend.empty:
        fig = px.line(
            trend,
            x="日期",
            y="数量",
            markers=True,
            title="发布时间分布（已确认时间）",
            color_discrete_sequence=[NAVY],
        )
        st.plotly_chart(_style_figure(fig), width="stretch")
    else:
        st.info("当前样本没有已确认发布时间，未生成时间趋势图。")
    st.caption("图表仅反映本次已收集样本，不代表完整互联网舆情总体趋势。")


def _sort_records(records: list, option: str) -> list:
    if option == "发布时间（新→旧）":
        return sorted(records, key=lambda item: item.published_at or datetime.min, reverse=True)
    if option == "相关性评分（高→低）":
        return sorted(records, key=lambda item: item.relevance_score or -1, reverse=True)
    if option == "风险等级（高→低）":
        order = {"high": 0, "medium": 1, "low": 2, "none": 3, "unknown": 4}
        return sorted(records, key=lambda item: order.get(item.risk_level, 4))
    return list(records)


def _list_frame(records: list) -> pd.DataFrame:
    rows = []
    for item in records:
        rows.append(
            {
                "标题": item.title or "（无标题）",
                "来源平台": PLATFORM_LABELS.get(item.platform, item.platform),
                "发布时间": item.published_at.strftime("%Y-%m-%d %H:%M") if item.published_at else "时间未知",
                "简短摘要": _short_text(item.summary or item.event_summary, 100),
                "风险标签": "、".join(item.risk_categories) or "规则候选（未标注主题）",
                "分析状态": ANALYSIS_LABELS.get(_analysis_value(item), _analysis_value(item)),
                "原文链接": item.url,
            }
        )
    return pd.DataFrame(rows)


def _render_record_list(records: list, is_demo: bool) -> None:
    st.subheader("舆情列表")
    if not records:
        st.info("当前批次暂无舆情记录。")
        return
    all_categories = sorted({tag for item in records for tag in item.risk_categories})
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    chosen_categories = filter_col1.multiselect("按风险主题筛选", all_categories)
    chosen_status = filter_col2.selectbox("按分析状态筛选", ["全部", "已分析", "待分析", "分析失败"])
    keyword = filter_col3.text_input("标题关键词")
    sort_col1, sort_col2 = st.columns([3, 1])
    sort_option = sort_col1.selectbox(
        "排序方式",
        ["默认（分组/风险/时间）", "发布时间（新→旧）", "相关性评分（高→低）", "风险等级（高→低）"],
    )
    show_excluded = sort_col2.checkbox("显示已排除内容", value=False)

    visible_records = [
        item for item in records
        if show_excluded or item.review_group != "已排除的无关内容"
    ]
    if chosen_categories:
        visible_records = [
            item for item in visible_records
            if any(tag in item.risk_categories for tag in chosen_categories)
        ]
    if chosen_status != "全部":
        target = {"已分析": "analyzed", "待分析": "pending", "分析失败": "failed"}[chosen_status]
        visible_records = [item for item in visible_records if _analysis_value(item) == target]
    if keyword.strip():
        needle = keyword.strip()
        visible_records = [
            item for item in visible_records
            if needle.lower() in (item.title or "").lower()
            or needle.lower() in (item.summary or "").lower()
        ]
    visible_records = _sort_records(visible_records, sort_option)

    if not visible_records:
        st.info("当前筛选条件下没有记录。可切换筛选条件，或勾选「显示已排除内容」。")
        return

    st.caption(
        f"共 {len(visible_records)} 条记录。规则匹配结果是候选线索；AI 分析详情需要人工复核。"
        + (" 当前为虚构演示数据。" if is_demo else "")
    )
    frame = _list_frame(visible_records)
    st.dataframe(
        frame,
        column_config={
            "原文链接": st.column_config.LinkColumn("原文链接", display_text="打开原文")
        },
        hide_index=True,
        width="stretch",
    )

    for record in visible_records[:20]:
        status = ANALYSIS_LABELS.get(_analysis_value(record), _analysis_value(record))
        with st.expander(f"{record.title or record.url}｜{status}"):
            st.write(f"**内容摘要**：{record.summary or '（数据源未提供）'}")
            st.write(f"**发布时间**：{_short_text(record.published_at_raw or '时间未知', 80)}")
            st.write(f"**来源 / 渠道**：{PLATFORM_LABELS.get(record.platform, record.platform)} / {record.channel or record.provider}")
            st.write(f"**原文链接**：[打开原文]({record.url})（{record.link_status}）")
            st.write(f"**规则依据（候选线索）**：{record.relevance_reason or '未提供'}")
            st.write(f"**AI 事件概括**：{record.event_summary or '尚未完成 AI 分析'}")
            st.write(f"**主体匹配**：{record.entity_match}｜**实际主体**：{record.matched_entity or '未知'}")
            st.write(f"**AI 分析理由**：{record.ai_reason or '尚未完成 AI 分析，本条仅为原始检索线索。'}")
            if record.evidence:
                st.write(f"**证据片段**：{record.evidence}")
            st.write(f"**会计关注事项**：{record.accounting_implications or '未提供'}")
            st.write(f"**建议核实**：{record.suggested_verification or '未提供'}")
            if record.ai_error or record.ai_warnings:
                st.warning("；".join([record.ai_error] + list(record.ai_warnings)).strip("；"))
    if len(visible_records) > 20:
        st.caption("为避免页面过长，默认展开前 20 条详情；可通过筛选缩小范围。")


def _note_level(note: str) -> str:
    if any(keyword in note for keyword in ("失败", "异常", "鉴权", "限流")):
        return "warning"
    if any(keyword in note for keyword in ("未配置", "不足", "未知", "超出")):
        return "warning"
    return "info"


def _render_summary_report(report) -> None:
    if report.status != "success" or report.report is None:
        st.warning(f"综合报告未生成成功：{report.error or report.status}")
        return
    result = report.report
    if report.is_demo:
        st.warning("预置演示分析：虚构示例，非真实搜索结果，也不是实时 AI 生成。")
    st.caption(
        f"报告编号：{report.id}｜生成时间：{report.created_at:%Y-%m-%d %H:%M:%S}｜"
        f"模型：{report.model}｜Prompt：{report.prompt_version}"
        + ("｜缓存命中" if report.cache_hit else "")
    )

    st.subheader("企业风险分析简报")
    meta_col1, meta_col2, meta_col3 = st.columns(3)
    meta_col1.markdown(f"**企业名称**\n\n{report.company}")
    meta_col2.markdown(f"**分析范围**\n\n{report_scope(report)}")
    meta_col3.markdown(f"**报告性质**\n\n{report_nature(report)}")
    st.markdown(
        f"**数据来源**：{'；'.join(report_data_sources(report)) or '未记录'}  \n"
        f"**样本口径**：有效记录 {report.input_record_count} 条；"
        f"单条 AI 已分析 {report.analyzed_count} 条；证据引用 {len(report.evidence)} 条"
    )
    st.caption("本报告只呈现已收集样本中的线索，不代表完整互联网舆情或审计结论。")

    st.subheader("综合舆情概述")
    st.write(result.overall_summary or "未提供综合概述。")
    st.caption(
        "总体风险等级："
        + {
            "high": "高", "medium": "中", "low": "低", "none": "无明显风险", "unknown": "无法判断",
        }.get(result.overall_risk_level, result.overall_risk_level)
    )

    st.subheader("重点风险事件")
    evidence_map = {item.evidence_id: item for item in report.evidence}
    if result.key_events:
        for event in result.key_events:
            title = f"{event.event_id or '事件'}｜{event.title or '风险事件'}"
            with st.expander(title):
                st.write(event.summary or "未提供事件概括。")
                st.caption(
                    f"风险类别：{'、'.join(event.risk_categories) or '未标注'}｜"
                    f"风险等级：{event.risk_level}｜证据充分度：{event.evidence_level}｜"
                    f"核实状态：{event.verification_status}"
                )
                st.write(f"**会计/审计关注事项**：{event.accounting_implications or '未提供'}")
                st.write(f"**建议核实资料**：{event.suggested_verification or '未提供'}")
                st.markdown("**证据引用**")
                for ref in event.evidence_refs:
                    item = evidence_map.get(ref)
                    if item:
                        st.markdown(f"- {ref}：[{item.title or '打开原文'}]({item.url})")
                    else:
                        st.markdown(f"- {ref}（未找到证据映射）")
    else:
        st.info("本次报告未生成重点风险事件。")

    st.subheader("风险类别分布")
    risk_frame = report_risk_frame(report)
    if risk_frame.empty:
        st.info("未提供风险类别分布。")
    else:
        st.dataframe(risk_frame, hide_index=True, width="stretch")

    st.subheader("会计及审计关注事项")
    accounting_frame = report_accounting_frame(report)
    if accounting_frame.empty:
        st.info("未提供结构化关注事项。")
    else:
        st.dataframe(accounting_frame, hide_index=True, width="stretch")
    st.caption(f"汇总说明：{result.accounting_implications or '未提供'}")

    st.subheader("尽职调查建议")
    for index, suggestion in enumerate(result.due_diligence_suggestions, start=1):
        st.markdown(f"{index}. {suggestion}")
    if not result.due_diligence_suggestions:
        st.info("未提供尽职调查建议。")

    st.subheader("数据覆盖及分析局限")
    st.write(result.data_limitations or "未提供局限说明。")
    st.caption(result.confidence_note or "本报告为辅助性风险线索，不是审计结论。")

    with st.expander("证据编号与原文链接"):
        st.dataframe(report_evidence_frame(report), hide_index=True, width="stretch")

    for warning in report.warnings:
        st.warning(warning)


_apply_workbench_style()
st.title("企业风险监测工作台")
st.caption(f"Corporate Risk Monitor · {APP_VERSION}")
st.info(DISCLAIMER)

with st.sidebar:
    st.header("工作台状态")
    current = st.session_state.get("current_run")
    if current is not None:
        st.caption(
            f"当前批次：{current.company}｜{current.created_at:%Y-%m-%d %H:%M}｜"
            f"{len(current.records)} 条"
        )
        if current.is_demo:
            st.warning("演示数据：虚构，不入库。")
    else:
        st.caption("当前未选择批次；数据概览将显示最近一次历史批次。")
    st.divider()
    st.subheader("颜色图例")
    st.markdown(
        f'<span style="color:{RED}">红色</span>：重点风险线索（AI 已分析，证据相对充分）。',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<span style="color:{ORANGE}">橙色</span>：候选线索、待分析或待核实。',
        unsafe_allow_html=True,
    )
    st.caption("规则匹配仅生成候选线索，不等同于已证实风险事件。")

tab_monitor, tab_summary, tab_history, tab_config, tab_about = st.tabs(
    ["舆情监控", "综合分析报告", "历史记录", "系统配置", "关于项目"]
)
tab_search = tab_overview = tab_results = tab_monitor

# ---------------------------------------------------------------- 舆情搜索
with tab_search:
    st.subheader("发起一次企业舆情检索")
    with st.form("search_form"):
        company = st.text_input("企业名称（必填）", placeholder="例如：某某科技有限公司")
        aliases = st.text_input(
            "企业简称 / 品牌别名（逗号分隔，可选）", placeholder="例如：某某科技, 某某品牌"
        )
        col1, col2 = st.columns(2)
        with col1:
            time_preset = st.selectbox("时间范围", list(TIME_PRESETS), index=2)
        with col2:
            source = st.selectbox("数据源", list(PLATFORM_SITE_FILTERS), index=0)
        custom_start = custom_end = None
        if time_preset == "自定义":
            col3, col4 = st.columns(2)
            with col3:
                custom_start = st.date_input("开始日期")
            with col4:
                custom_end = st.date_input("结束日期")
        risk_categories = st.multiselect(
            "关注的风险类型", list(RISK_CATEGORIES), default=DEFAULT_CATEGORIES
        )
        with st.expander("高级搜索设置（默认折叠，用于控制费用与分析范围）", expanded=False):
            budget_col1, budget_col2 = st.columns(2)
            with budget_col1:
                max_queries = st.number_input(
                    "最大查询次数（控制 API 费用）", min_value=1,
                    max_value=config.MAX_QUERIES_PER_SEARCH, value=config.MAX_QUERIES_PER_SEARCH,
                )
            with budget_col2:
                max_results = st.number_input(
                    "每次查询返回条数", min_value=5, max_value=config.MAX_RESULT_COUNT,
                    value=min(20, config.MAX_RESULT_COUNT), step=5,
                )
            include_unknown_time = st.checkbox("包含时间未知的内容（默认严格时间筛选）", value=False)
            verify_links = st.checkbox("尝试验证原文链接（最多 8 条，可能较慢）", value=False)
            enable_ai = st.checkbox(
                "启用 AI 语义分析（调用模型，可能产生费用）", value=config.AI_ANALYSIS_ENABLED
            )
            with st.expander("AI 分析与企业档案（用于同名消歧，可选）"):
                max_ai_items = st.number_input(
                    "本次最多分析条数", min_value=1, max_value=50,
                    value=min(config.LLM_MAX_ITEMS_PER_SEARCH, 50),
                )
                force_reanalyze = st.checkbox("强制重新分析（忽略缓存）", value=False)
                industry = st.text_input("所属行业")
                region = st.text_input("所在地区")
                main_business = st.text_input("主要业务")
                subsidiaries = st.text_input("子公司 / 关联品牌（逗号分隔）")
                excluded_terms = st.text_input("排除词（逗号分隔）")
        demo_mode = st.checkbox(
            "演示模式（虚构数据，仅用于界面测试；不会联网、不会入库）", value=False
        )
        if demo_mode:
            st.warning("演示模式开启：结果全部虚构，仅用于检查界面，不得作为真实舆情使用。")
        submitted = st.form_submit_button("开始搜索", width="stretch")

    if submitted:
        if not company.strip():
            st.error("请先填写企业名称。")
        elif not demo_mode and not config.BOCHA_API_KEY:
            st.error("搜索 API 未配置：请在 .env 中配置 BOCHA_API_KEY 后重启程序。")
            st.caption("当前未发起任何网络请求；演示模式可用于检查界面，但不代表真实数据。")
        else:
            try:
                request = SearchRequest(
                    company=company,
                    aliases=[a for a in aliases.split(",")],
                    time_preset=time_preset,
                    custom_start=custom_start,
                    custom_end=custom_end,
                    risk_categories=risk_categories,
                    source=source,
                    max_queries=max_queries,
                    max_results=max_results,
                    include_unknown_time=include_unknown_time,
                    verify_links=verify_links,
                    enable_ai=enable_ai,
                    max_ai_items=max_ai_items,
                    force_reanalyze=force_reanalyze,
                    profile=CompanyProfile(
                        name=company.strip(),
                        aliases=[a.strip() for a in aliases.split(",") if a.strip()],
                        industry=industry.strip(),
                        region=region.strip(),
                        main_business=main_business.strip(),
                        subsidiaries=[s.strip() for s in subsidiaries.split(",") if s.strip()],
                        excluded_terms=[e.strip() for e in excluded_terms.split(",") if e.strip()],
                    ),
                )
                progress_bar = (
                    st.progress(0.0, text="AI 分析进度：0/0")
                    if enable_ai and not demo_mode else None
                )

                def ai_progress(done: int, total: int) -> None:
                    if progress_bar is not None:
                        progress_bar.progress(
                            done / total if total else 1.0,
                            text=f"AI 分析进度：{done}/{total}",
                        )

                with st.spinner("正在检索并整理数据…筛选操作不会重复触发 API 请求"):
                    run = (
                        build_demo_run(request)
                        if demo_mode
                        else run_search(request, ai_progress=ai_progress)
                    )
                st.session_state["current_run"] = run
                st.session_state["current_profile"] = request.profile
                st.success(f"已完成：{run.company}｜有效结果 {len(run.records)} 条")
                if run.metrics:
                    m = run.metrics
                    st.caption(
                        f"原始候选 {m.get('raw_candidates', 0)} 条｜去重后 {m.get('after_dedupe', 0)} 条｜"
                        f"搜索 API 调用 {m.get('api_calls', 0)} 次｜耗时 {m.get('elapsed_ms', 0)} ms"
                    )
                if run.ai_status.get("enabled"):
                    st.caption(
                        f"AI：已分析 {run.ai_status.get('analyzed', 0)} 条｜"
                        f"调用 {run.ai_status.get('calls', 0)} 次｜"
                        f"缓存命中 {run.ai_status.get('cache_hits', 0)} 条｜"
                        f"失败 {run.ai_status.get('failed', 0)} 条"
                    )
                    if run.ai_status.get("estimated_cost") is not None:
                        st.caption(f"按配置单价估算 AI 费用：¥{run.ai_status['estimated_cost']:.6f}")
                if run.query_log:
                    with st.expander("各查询执行状态"):
                        for entry in run.query_log:
                            st.caption(
                                f"L{entry['layer']}{'（补充）' if entry.get('supplement') else ''}｜"
                                f"{entry['text']}｜{entry['status']}｜"
                                f"{entry['result_count']} 条｜{entry['elapsed_ms']} ms"
                            )
                failed_providers = [
                    name for name, status in run.provider_status.items()
                    if status in {"failed", "captcha_required", "not_configured", "error"}
                ]
                if failed_providers:
                    st.error(f"搜索数据源调用失败或受限：{'、'.join(failed_providers)}")
                elif run.provider_status:
                    st.success("搜索数据源已响应；以下统计仅基于本次返回并清洗后的样本。")

                for note in run.notes:
                    if _note_level(note) == "warning":
                        st.warning(note)
                    else:
                        st.info(note)
                if not run.records and not demo_mode and not failed_providers:
                    st.info("正常无结果：本次检索未获得符合时间、相关性和内容页条件的数据；程序不会用虚构数据补数。")
            except ValueError as exc:
                st.error(f"输入参数有误：{exc}")

    current = st.session_state.get("current_run")
    if current is not None:
        st.divider()
        st.caption(
            f"当前会话结果：{current.company}｜{current.created_at:%Y-%m-%d %H:%M}｜"
            f"数据源：{current.source}｜时间范围：{current.time_preset}"
            + ("｜【演示数据，虚构】" if current.is_demo else "")
        )

# ---------------------------------------------------------------- 数据概览
with tab_overview:
    records, is_demo = _active_records()
    _render_dashboard(_active_run(), records, is_demo)

# ---------------------------------------------------------------- 舆情列表
with tab_results:
    records, is_demo = _active_records()
    _render_record_list(records, is_demo)

# ---------------------------------------------------------------- AI 综合报告
with tab_summary:
    st.subheader("AI 综合分析报告")
    st.caption(
        "基于当前批次的已收集结果与单条 AI 分析，生成综合舆情概述、重点风险事件、"
        "会计/审计关注事项、尽职调查建议及分析局限。报告不是审计结论。"
    )
    current_run = st.session_state.get("current_run")
    report_options: dict[str, str] = {}
    if current_run is not None:
        prefix = "演示批次" if current_run.is_demo else "当前会话"
        report_options[
            f"{prefix}｜{current_run.company}｜{current_run.created_at:%Y-%m-%d %H:%M}"
        ] = current_run.id
    for item in list_runs():
        created = item["created_at"].strftime("%Y-%m-%d %H:%M") if item["created_at"] else "时间未知"
        report_options[f"历史｜{item['company']}｜{created}｜{item['id'][:8]}"] = item["id"]

    if not report_options:
        st.info("暂无可展示报告的批次。可勾选「演示模式」执行预置案例，或执行真实搜索后从历史记录选择批次。")
    else:
        selected_label = st.selectbox("选择综合报告批次", list(report_options))
        selected_run_id = report_options[selected_label]
        selected_run = (
            current_run
            if current_run is not None and current_run.id == selected_run_id
            else get_run(selected_run_id)
        )
        if selected_run is None:
            st.error("批次读取失败。")
        else:
            if selected_run.is_demo:
                st.info(
                    "演示批次自动展示预置综合报告：虚构示例，不调用模型、不写入数据库、"
                    "也不需要与真实批次相同的 API Key。"
                )
            else:
                force_report = st.checkbox("忽略报告缓存重新生成（会再次调用模型）", value=False)
                can_generate = bool(config.LLM_API_KEY)
                if st.button("生成综合报告（调用模型，可能产生费用）", disabled=not can_generate):
                    profile = (
                        st.session_state.get("current_profile")
                        if current_run is not None and current_run.id == selected_run.id
                        else None
                    )
                    if not isinstance(profile, CompanyProfile):
                        profile = CompanyProfile(name=selected_run.company, aliases=selected_run.aliases)
                    with st.spinner("正在生成综合报告…"):
                        report = generate_summary_report(
                            selected_run,
                            profile,
                            force=force_report,
                            persist=True,
                        )
                    if report.status == "success":
                        st.session_state["summary_report"] = report
                        st.success("综合报告已生成并保存。")
                    else:
                        st.warning(f"综合报告未生成：{report.error or report.status}")
                if not config.LLM_API_KEY:
                    st.warning("未配置 LLM_API_KEY，不生成模拟 AI 报告；演示模式可使用预置报告。")

            if selected_run.is_demo:
                shown_report = _demo_report_for_run(selected_run)
            else:
                shown_report = st.session_state.get("summary_report")
                if shown_report is None or shown_report.run_id != selected_run.id:
                    shown_report = get_latest_summary_for_run(selected_run.id)
            if shown_report is None:
                st.info("该批次尚未生成综合报告。")
            else:
                _render_summary_report(shown_report)
                st.download_button(
                    "导出综合报告 Excel（含舆情结果）",
                    data=report_to_excel_bytes(
                        shown_report, _records_to_frame(selected_run.records)
                    ),
                    file_name=f"summary_{shown_report.id[:8]}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"summary_xlsx_{shown_report.id}",
                )
                if selected_run.is_demo:
                    st.download_button(
                        "导出演示样本 CSV",
                        data=_records_to_frame(selected_run.records).to_csv(
                            index=False
                        ).encode("utf-8-sig"),
                        file_name=f"demo_records_{shown_report.id[:8]}.csv",
                        mime="text/csv",
                        key=f"demo_csv_{shown_report.id}",
                    )
                st.download_button(
                    "导出综合报告 Markdown",
                    data=report_to_markdown(shown_report).encode("utf-8"),
                    file_name=f"summary_{shown_report.id[:8]}.md",
                    mime="text/markdown",
                    key=f"summary_md_{shown_report.id}",
                )
                st.download_button(
                    "导出综合报告 HTML",
                    data=report_to_html(shown_report).encode("utf-8"),
                    file_name=f"summary_{shown_report.id[:8]}.html",
                    mime="text/html",
                    key=f"summary_html_{shown_report.id}",
                )

# ---------------------------------------------------------------- 历史与导出
with tab_history:
    st.subheader("历史记录与报告导出")
    runs = list_runs()
    if not runs:
        st.info("暂无历史记录。执行真实搜索后，结果会自动保存。")
    else:
        options = {
            f"{item['created_at']:%Y-%m-%d %H:%M}｜{item['company']}｜{item['record_count']} 条": item["id"]
            for item in runs
        }
        label = st.selectbox("选择历史批次", list(options))
        selected = get_run(options[label])
        if selected is None:
            st.error("历史记录读取失败。")
        else:
            st.caption(
                f"数据源：{selected.source}｜时间范围：{selected.time_preset}｜"
                f"记录数：{len(selected.records)}"
            )
            for note in selected.notes:
                st.info(note)
            with st.expander("手动重新分析单条内容（强制调用模型，忽略缓存）"):
                if not config.LLM_API_KEY:
                    st.info("未配置 LLM_API_KEY，无法重新分析。")
                else:
                    profile = CompanyProfile(name=selected.company, aliases=selected.aliases)
                    for record in selected.records[:20]:
                        st.caption(record.title[:80] or record.url[:80])
                        if st.button("重新分析本条", key=f"reanalyze_{record.id}"):
                            outcome = analyze_record(record, profile, force=True)
                            apply_outcome(record, outcome)
                            save_run(selected)
                            st.session_state["current_run"] = selected
                            if outcome.status == "analyzed":
                                st.success("重新分析完成")
                            else:
                                st.warning(f"重新分析失败：{outcome.error}")
                            st.rerun()
            frame = _records_to_frame(selected.records)
            st.dataframe(frame, hide_index=True, width="stretch")
            csv_data = frame.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "导出 CSV", data=csv_data, file_name=f"opinions_{selected.id[:8]}.csv", mime="text/csv"
            )
            selected_summary = get_latest_summary_for_run(selected.id)
            if selected_summary is not None:
                excel_data = report_to_excel_bytes(selected_summary, frame)
            else:
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                    frame.to_excel(writer, index=False, sheet_name="舆情结果")
                excel_data = buffer.getvalue()
            st.download_button(
                "导出 Excel",
                data=excel_data,
                file_name=f"opinions_{selected.id[:8]}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            if selected_summary is not None:
                st.caption("Excel 已包含「综合报告」「风险分布」「会计关注」「证据追溯」工作表。")
                st.download_button(
                    "导出综合报告 Markdown",
                    data=report_to_markdown(selected_summary).encode("utf-8"),
                    file_name=f"summary_{selected_summary.id[:8]}.md",
                    mime="text/markdown",
                    key=f"history_summary_md_{selected_summary.id}",
                )
                st.download_button(
                    "导出综合报告 HTML",
                    data=report_to_html(selected_summary).encode("utf-8"),
                    file_name=f"summary_{selected_summary.id[:8]}.html",
                    mime="text/html",
                    key=f"history_summary_html_{selected_summary.id}",
                )
            st.info("综合报告仅在「综合分析报告」中按用户操作生成；未配置模型时不生成模拟结论。")

# ---------------------------------------------------------------- 系统配置
with tab_config:
    st.subheader("系统配置")
    st.caption("本页只显示配置状态，不展示密钥。修改配置请编辑 `.env` 后重启程序。")
    config_col1, config_col2 = st.columns(2)
    with config_col1:
        st.markdown("#### 搜索数据源")
        if config.BOCHA_API_KEY:
            st.success("博查 Web Search：已配置 API Key")
        else:
            st.warning("博查 Web Search：未配置 API Key")
            st.caption("复制 `.env.example` 为 `.env`，填写 `BOCHA_API_KEY` 后重启程序。")
        st.caption(f"接口地址：{config.BOCHA_ENDPOINT}")
        st.caption("真实搜索只在点击「开始搜索」时触发；页面切换与筛选不会重复请求 API。")
    with config_col2:
        st.markdown("#### AI 模型")
        if config.LLM_API_KEY:
            st.success(f"AI 模型：已配置｜{config.LLM_MODEL}")
        else:
            st.warning("AI 模型：未配置，语义分析与综合报告不可用（搜索功能不受影响）")
        st.caption(f"Base URL：{config.LLM_BASE_URL}")
        st.caption(
            f"单条分析上限：{config.LLM_MAX_ITEMS_PER_SEARCH} 条｜"
            f"综合报告证据上限：{config.SUMMARY_MAX_RECORDS} 条"
        )
    st.divider()
    st.subheader("本地数据")
    st.caption(f"数据库路径：`{config.DB_PATH}`")
    st.caption("数据库、日志与导出文件仅保存在本地 `data/` 目录，未纳入 Git。")
    st.subheader("风险主题体系")
    category_cols = st.columns(4)
    for index, category in enumerate(RISK_CATEGORIES):
        category_cols[index % 4].caption(f"· {category}")

# ---------------------------------------------------------------- 关于项目
with tab_about:
    st.subheader("关于项目")
    st.markdown(f"**当前版本**：{APP_VERSION}（正式发布，功能冻结；轻量化 Prototype，非商业级系统）")
    st.write(
        "本项目面向企业风险线索初筛，输入企业名称后从公开互联网检索信息，"
        "经过清洗、时间筛选、去重、规则打标、AI 语义分析与综合报告，输出可追溯的原文链接和进一步调查方向。"
    )
    st.write(
        "业务价值在于把分散的舆情信息转化为结构化线索，辅助会计学场景下的风险识别与尽职调查准备；"
        "系统不替代人工核验，也不生成审计结论。"
    )
    st.write(
        "技术路线：Python + Streamlit + Pydantic + SQLite + 博查 Web Search API + OpenAI 兼容模型接口。"
    )
    st.info(DISCLAIMER)
    st.caption(
        "参考文档：PROJECT_STATUS.md、CHANGELOG.md、docs/ai-analysis.md、"
        "docs/summary-analysis.md、docs/real-world-validation.md。"
    )
