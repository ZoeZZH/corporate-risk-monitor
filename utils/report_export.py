"""综合报告导出：Excel / Markdown / HTML，所有外部文本均做转义。"""
from __future__ import annotations

import html
import io
from collections import Counter

import pandas as pd

import config
from models import SummaryEvidence, SummaryReport

RISK_LABELS = {
    "high": "高", "medium": "中", "low": "低", "none": "无明显风险", "unknown": "无法判断",
}
EVIDENCE_LABELS = {
    "sufficient": "证据较充分", "partial": "部分证据",
    "insufficient": "证据不足", "unknown": "无法判断",
}
VERIFICATION_LABELS = {
    "unverified": "未经核实", "partially_verified": "部分核实",
    "verified": "已核实", "debunked": "已辟谣",
    "historical": "历史事件", "unknown": "未知",
}


def _text(value: object) -> str:
    return "" if value is None else str(value)


def _excel_text(value: object, limit: int = 32000) -> str:
    text = _text(value)
    return text[:limit]


def _join(value: object) -> str:
    if isinstance(value, list):
        return "；".join(_text(item) for item in value if _text(item))
    return _text(value)


def _safe_url(value: object) -> str:
    url = _text(value).strip()
    return url if url.startswith(("http://", "https://")) else ""


def report_scope(report: SummaryReport) -> str:
    return _text(report.usage.get("analysis_scope")) or "未记录分析范围"


def report_data_sources(report: SummaryReport) -> list[str]:
    sources = report.usage.get("data_sources") or []
    return [_text(item) for item in sources if _text(item)]


def report_nature(report: SummaryReport) -> str:
    if report.is_demo:
        return "预置演示分析（虚构示例，非实时 AI 输出）"
    if report.usage.get("source") == "preset_demo":
        return "预置演示分析（虚构示例）"
    if report.cache_hit or report.usage.get("summary_calls", 0) == 0:
        return "缓存报告（未重新调用模型）"
    return "模型生成报告（需人工核验）"


def report_evidence_frame(report: SummaryReport) -> pd.DataFrame:
    rows = []
    for item in report.evidence:
        rows.append(
            {
                "证据编号": item.evidence_id,
                "记录ID": item.record_id,
                "标题": item.title,
                "原文链接": item.url,
                "发布时间": item.published_at,
                "来源平台": item.platform,
                "证据片段": item.quote,
                "风险类别": "、".join(item.risk_categories),
                "风险等级": RISK_LABELS.get(item.risk_level, item.risk_level),
                "证据充分度": EVIDENCE_LABELS.get(item.evidence_level, item.evidence_level),
                "核实状态": VERIFICATION_LABELS.get(
                    item.verification_status, item.verification_status
                ),
            }
        )
    return pd.DataFrame(rows)


def report_risk_frame(report: SummaryReport) -> pd.DataFrame:
    result = report.report
    evidence_counts = Counter(
        category for item in report.evidence for category in item.risk_categories
    )
    event_counts = Counter(
        category
        for event in (result.key_events if result else [])
        for category in event.risk_categories
    )
    analysis = result.risk_category_analysis if result else {}
    categories = sorted(set(evidence_counts) | set(event_counts) | set(analysis))
    rows = [
        {
            "风险类别": category,
            "证据数": evidence_counts.get(category, 0),
            "重点事件数": event_counts.get(category, 0),
            "综合分析": _text(analysis.get(category)) or "未提供",
        }
        for category in categories
    ]
    return pd.DataFrame(rows)


def report_accounting_frame(report: SummaryReport) -> pd.DataFrame:
    rows = []
    for event in (report.report.key_events if report.report else []):
        if not event.accounting_implications and not event.suggested_verification:
            continue
        rows.append(
            {
                "关联事件": f"{event.event_id or '事件'} {event.title}".strip(),
                "证据编号": "、".join(event.evidence_refs),
                "风险类别": "、".join(event.risk_categories),
                "潜在会计影响": _text(event.accounting_implications) or "未提供",
                "建议核实资料": _text(event.suggested_verification) or "未提供",
            }
        )
    return pd.DataFrame(rows)


def _event_lines(report: SummaryReport) -> str:
    if not report.report:
        return ""
    lines = []
    for event in report.report.key_events:
        refs = "、".join(event.evidence_refs)
        lines.append(
            f"[{event.event_id or '事件'}] {event.title}：{event.summary}（证据：{refs}）"
        )
    return "\n".join(lines)


def report_summary_frame(report: SummaryReport) -> pd.DataFrame:
    result = report.report
    rows = [
        {"项目": "报告编号", "内容": report.id},
        {"项目": "搜索批次", "内容": report.run_id},
        {"项目": "企业名称", "内容": report.company},
        {"项目": "分析范围", "内容": report_scope(report)},
        {"项目": "数据来源", "内容": _join(report_data_sources(report))},
        {"项目": "报告性质", "内容": report_nature(report)},
        {"项目": "生成时间", "内容": report.created_at.strftime("%Y-%m-%d %H:%M:%S")},
        {"项目": "报告状态", "内容": report.status},
        {"项目": "模型", "内容": report.model},
        {"项目": "Prompt 版本", "内容": report.prompt_version},
        {"项目": "有效记录数", "内容": report.input_record_count},
        {"项目": "单条AI已分析数", "内容": report.analyzed_count},
        {"项目": "缓存命中", "内容": "是" if report.cache_hit else "否"},
        {"项目": "综合舆情概述", "内容": result.overall_summary if result else ""},
        {
            "项目": "总体风险等级",
            "内容": RISK_LABELS.get(result.overall_risk_level, result.overall_risk_level)
            if result else "",
        },
        {"项目": "重点风险事件", "内容": _event_lines(report)},
        {
            "项目": "风险类别分析",
            "内容": "\n".join(
                f"{category}：{text}" for category, text in result.risk_category_analysis.items()
            ) if result else "",
        },
        {
            "项目": "会计及审计关注事项",
            "内容": result.accounting_implications if result else "",
        },
        {
            "项目": "尽职调查建议",
            "内容": _join(result.due_diligence_suggestions) if result else "",
        },
        {"项目": "分析局限", "内容": result.data_limitations if result else ""},
        {"项目": "确定性提示", "内容": result.confidence_note if result else ""},
        {"项目": "告警", "内容": _join(report.warnings)},
        {"项目": "说明", "内容": _join(report.notes)},
        {"项目": "业务边界", "内容": config.DISCLAIMER},
    ]
    frame = pd.DataFrame(rows)
    frame["内容"] = frame["内容"].apply(_excel_text)
    return frame


def _md_cell(value: object) -> str:
    return _text(value).replace("|", "\\|").replace("\n", " ")


def _markdown_link(item: SummaryEvidence) -> str:
    label = _text(item.evidence_id)
    if item.title:
        label = f"{label} {item.title}"
    url = _safe_url(item.url)
    return f"[{label}](<{url}>)" if url else label


def report_to_markdown(report: SummaryReport) -> str:
    result = report.report
    evidence_map = {item.evidence_id: item for item in report.evidence}
    lines = [
        f"# {report.company}｜AI 综合舆情分析报告",
        "",
        f"> {config.DISCLAIMER}",
        "",
        f"- 报告编号：{report.id}",
        f"- 搜索批次：{report.run_id}",
        f"- 生成时间：{report.created_at:%Y-%m-%d %H:%M:%S}",
        f"- 模型：{report.model}（Prompt {report.prompt_version}）",
        f"- 分析范围：{_md_cell(report_scope(report))}",
        f"- 数据来源：{_md_cell(_join(report_data_sources(report)))}",
        f"- 报告性质：{_md_cell(report_nature(report))}",
        f"- 有效记录数：{report.input_record_count}；单条 AI 已分析：{report.analyzed_count}",
        "",
        "## 综合舆情概述",
        "",
        _text(result.overall_summary if result else "报告未生成。"),
        "",
        f"总体风险等级：{RISK_LABELS.get(result.overall_risk_level, result.overall_risk_level) if result else '未知'}",
        "",
        "## 重点风险事件",
        "",
    ]
    if result and result.key_events:
        for event in result.key_events:
            refs = "、".join(
                _markdown_link(evidence_map[ref])
                if ref in evidence_map else _text(ref)
                for ref in event.evidence_refs
            )
            lines.extend(
                [
                    f"### {event.event_id or '事件'}｜{event.title}",
                    "",
                    _text(event.summary),
                    "",
                    f"- 风险类别：{'、'.join(event.risk_categories) or '未标注'}",
                    f"- 风险等级：{RISK_LABELS.get(event.risk_level, event.risk_level)}",
                    f"- 证据充分度：{EVIDENCE_LABELS.get(event.evidence_level, event.evidence_level)}",
                    f"- 核实状态：{VERIFICATION_LABELS.get(event.verification_status, event.verification_status)}",
                    f"- 证据编号：{refs}",
                    f"- 会计/审计关注：{_text(event.accounting_implications) or '未提供'}",
                    f"- 建议核实：{_text(event.suggested_verification) or '未提供'}",
                    "",
                ]
            )
    else:
        lines.extend(["本次报告未生成重点风险事件。", ""])

    lines.extend(["## 风险类别分布与综合分析", ""])
    risk_frame = report_risk_frame(report)
    if risk_frame.empty:
        lines.append("未提供。")
    else:
        lines.extend(["| 风险类别 | 证据数 | 重点事件数 | 综合分析 |", "|---|---:|---:|---|"])
        for _, row in risk_frame.iterrows():
            lines.append(
                f"| {_md_cell(row['风险类别'])} | {row['证据数']} | {row['重点事件数']} | "
                f"{_md_cell(row['综合分析'])} |"
            )
    lines.extend(["", "## 会计及审计关注事项", ""])
    accounting_frame = report_accounting_frame(report)
    if accounting_frame.empty:
        lines.append("未提供结构化关注事项。")
    else:
        lines.extend(
            [
                "| 关联事件 | 证据编号 | 风险类别 | 潜在会计影响 | 建议核实资料 |",
                "|---|---|---|---|---|",
            ]
        )
        for _, row in accounting_frame.iterrows():
            lines.append(
                f"| {_md_cell(row['关联事件'])} | {_md_cell(row['证据编号'])} | "
                f"{_md_cell(row['风险类别'])} | {_md_cell(row['潜在会计影响'])} | "
                f"{_md_cell(row['建议核实资料'])} |"
            )
    lines.extend(
        [
            "",
            f"汇总说明：{_text(result.accounting_implications if result else '未提供') or '未提供'}",
            "",
            "## 尽职调查建议",
            "",
        ]
    )
    suggestions = result.due_diligence_suggestions if result else []
    lines.extend([f"- {_text(item)}" for item in suggestions] or ["未提供。"])
    lines.extend(
        [
            "",
            "## 数据覆盖及分析局限",
            "",
            _text(result.data_limitations if result else DEFAULT_LIMITATION_TEXT),
            "",
            f"确定性提示：{_text(result.confidence_note) if result else '本报告为辅助性风险线索。'}",
            "",
            "## 证据追溯",
            "",
        ]
    )
    for item in report.evidence:
        lines.append(
            f"- {_markdown_link(item)}｜发布时间：{_text(item.published_at)}｜"
            f"风险等级：{RISK_LABELS.get(item.risk_level, item.risk_level)}｜"
            f"证据片段：{_text(item.quote) or '无'}"
        )
    if report.warnings:
        lines.extend(["", "## 处理告警", ""])
        lines.extend([f"- {_text(item)}" for item in report.warnings])
    return "\n".join(lines) + "\n"


DEFAULT_LIMITATION_TEXT = (
    "本报告仅基于本次已收集样本，不代表完整互联网舆情；未读取完整原文，"
    "证据不足或时间未知的内容需要人工核验。"
)


def report_to_html(report: SummaryReport) -> str:
    result = report.report
    evidence_map = {item.evidence_id: item for item in report.evidence}

    def esc(value: object) -> str:
        return html.escape(_text(value), quote=True)

    def link(item: SummaryEvidence) -> str:
        label = esc(item.evidence_id + ("｜" + item.title if item.title else ""))
        url = _safe_url(item.url)
        return f'<a href="{esc(url)}">{label}</a>' if url else label

    def table(frame: pd.DataFrame, empty_text: str = "未提供。") -> str:
        if frame.empty:
            return f"<p>{esc(empty_text)}</p>"
        head = "".join(f"<th>{esc(column)}</th>" for column in frame.columns)
        body = "".join(
            "<tr>" + "".join(f"<td>{esc(value)}</td>" for value in row) + "</tr>"
            for row in frame.itertuples(index=False, name=None)
        )
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    parts = [
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>",
        f"<title>{esc(report.company)}｜AI 综合舆情分析报告</title>",
        "<style>body{font-family:system-ui,sans-serif;line-height:1.6;max-width:960px;margin:2rem auto;padding:0 1rem;color:#172B4D;background:#FFFFFF}"
        "h1,h2,h3{line-height:1.25;color:#0B2545}.meta{color:#34495E;font-size:.9rem}"
        ".warn{background:#FFF4E5;color:#6B3F00;padding:.8rem;border-left:4px solid #D99A2B}"
        "table{border-collapse:collapse;width:100%;margin:.8rem 0;font-size:.92rem}"
        "th,td{border:1px solid #C7D3E0;padding:.55rem .65rem;text-align:left;vertical-align:top}"
        "th{background:#EAF0F6;color:#0B2545}tr:nth-child(even){background:#F4F6F8}</style>",
        "</head><body>",
        f"<h1>{esc(report.company)}｜AI 综合舆情分析报告</h1>",
        f"<p class='warn'>{esc(config.DISCLAIMER)}</p>",
        f"<p class='meta'>报告编号：{esc(report.id)}｜搜索批次：{esc(report.run_id)}｜"
        f"生成时间：{esc(report.created_at.strftime('%Y-%m-%d %H:%M:%S'))}｜"
        f"模型：{esc(report.model)}（Prompt {esc(report.prompt_version)}）</p>",
        f"<p class='meta'>分析范围：{esc(report_scope(report))}｜"
        f"数据来源：{esc(_join(report_data_sources(report)))}｜"
        f"报告性质：{esc(report_nature(report))}</p>",
        f"<p class='meta'>有效记录数：{report.input_record_count}｜单条 AI 已分析：{report.analyzed_count}</p>",
        "<h2>综合舆情概述</h2>",
        f"<p>{esc(result.overall_summary if result else '报告未生成。')}</p>",
        f"<p>总体风险等级：{esc(RISK_LABELS.get(result.overall_risk_level, result.overall_risk_level) if result else '未知')}</p>",
        "<h2>重点风险事件</h2>",
    ]
    if result and result.key_events:
        for event in result.key_events:
            refs = "、".join(
                link(evidence_map[ref]) if ref in evidence_map else esc(ref)
                for ref in event.evidence_refs
            )
            parts.extend(
                [
                    f"<h3>{esc(event.event_id or '事件')}｜{esc(event.title)}</h3>",
                    f"<p>{esc(event.summary)}</p>",
                    "<ul>",
                    f"<li>风险类别：{esc('、'.join(event.risk_categories) or '未标注')}</li>",
                    f"<li>风险等级：{esc(RISK_LABELS.get(event.risk_level, event.risk_level))}</li>",
                    f"<li>证据充分度：{esc(EVIDENCE_LABELS.get(event.evidence_level, event.evidence_level))}</li>",
                    f"<li>核实状态：{esc(VERIFICATION_LABELS.get(event.verification_status, event.verification_status))}</li>",
                    f"<li>证据编号：{refs}</li>",
                    f"<li>会计/审计关注：{esc(event.accounting_implications or '未提供')}</li>",
                    f"<li>建议核实：{esc(event.suggested_verification or '未提供')}</li>",
                    "</ul>",
                ]
            )
    else:
        parts.append("<p>本次报告未生成重点风险事件。</p>")

    parts.append("<h2>风险类别分布与综合分析</h2>")
    parts.append(table(report_risk_frame(report)))

    parts.extend(
        [
            "<h2>会计及审计关注事项</h2>",
            table(report_accounting_frame(report), "未提供结构化关注事项。"),
            f"<p>汇总说明：{esc(result.accounting_implications if result else '未提供') or '未提供'}</p>",
            "<h2>尽职调查建议</h2>",
        ]
    )
    suggestions = result.due_diligence_suggestions if result else []
    if suggestions:
        parts.append("<ul>")
        parts.extend(f"<li>{esc(item)}</li>" for item in suggestions)
        parts.append("</ul>")
    else:
        parts.append("<p>未提供。</p>")
    parts.extend(
        [
            "<h2>数据覆盖及分析局限</h2>",
            f"<p>{esc(result.data_limitations if result else DEFAULT_LIMITATION_TEXT)}</p>",
            f"<p>确定性提示：{esc(result.confidence_note if result else '本报告为辅助性风险线索。')}</p>",
            "<h2>证据追溯</h2>",
            "<ul>",
        ]
    )
    for item in report.evidence:
        parts.append(
            f"<li>{link(item)}｜发布时间：{esc(item.published_at)}｜"
            f"风险等级：{esc(RISK_LABELS.get(item.risk_level, item.risk_level))}｜"
            f"证据片段：{esc(item.quote or '无')}</li>"
        )
    parts.append("</ul>")
    if report.warnings:
        parts.append("<h2>处理告警</h2><ul>")
        parts.extend(f"<li>{esc(item)}</li>" for item in report.warnings)
        parts.append("</ul>")
    parts.append("</body></html>")
    return "".join(parts)


def report_to_excel_bytes(
    report: SummaryReport, records_frame: pd.DataFrame | None = None
) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        report_summary_frame(report).to_excel(writer, index=False, sheet_name="综合报告")
        report_risk_frame(report).to_excel(writer, index=False, sheet_name="风险分布")
        report_accounting_frame(report).to_excel(writer, index=False, sheet_name="会计关注")
        report_evidence_frame(report).to_excel(writer, index=False, sheet_name="证据追溯")
        if records_frame is not None:
            records_frame.to_excel(writer, index=False, sheet_name="舆情结果")
    return buffer.getvalue()
