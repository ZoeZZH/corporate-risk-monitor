"""第四阶段综合报告合成样本测试：全部使用人工构造的模型响应，不代表真实模型验证。"""
from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import load_workbook

import config
from ai_analysis.summary import build_candidate_events, build_evidence, generate_summary_report
from ai_analysis.summary_prompts import SUMMARY_SYSTEM_PROMPT, build_summary_user_prompt
from database import get_latest_summary_for_run, init_db, list_summary_reports
from models import (
    AnalysisStatus,
    CompanyProfile,
    OpinionRecord,
    SearchRun,
)
from utils.report_export import (
    report_nature,
    report_to_excel_bytes,
    report_to_html,
    report_to_markdown,
)

PROFILE = CompanyProfile(name="测试科技有限公司", aliases=["测试科技"])


def make_record(
    index: int,
    *,
    risk_level: str = "medium",
    evidence_level: str = "partial",
    relevance_level: str = "high",
    review_group: str = "重点风险线索",
    analysis_status: AnalysisStatus = AnalysisStatus.ANALYZED,
) -> OpinionRecord:
    return OpinionRecord(
        id=f"record-{index}",
        company=PROFILE.name,
        title=f"测试科技欠薪线索 {index}",
        summary=f"帖子称测试科技欠薪线索 {index}。",
        url=f"https://example.com/{index}",
        published_at=datetime(2026, 12, 1, 10, index),
        published_at_raw="2026-12-01 10:00",
        platform="weibo",
        risk_categories=["劳动用工风险"],
        risk_level=risk_level,
        evidence_level=evidence_level,
        relevance_level=relevance_level,
        verification_status="unverified",
        review_group=review_group,
        analysis_status=analysis_status,
        evidence_quotes=[f"测试科技欠薪线索 {index}"],
        event_summary=f"有帖子称测试科技欠薪线索 {index}。",
        accounting_implications="可能涉及应付职工薪酬。",
        suggested_verification="核实工资发放记录。",
    )


def make_run() -> SearchRun:
    run = SearchRun(
        company=PROFILE.name,
        aliases=PROFILE.aliases,
        time_preset="最近30天",
        profile=None,
    )
    run.records = [
        make_record(1, risk_level="high"),
        make_record(2, risk_level="medium"),
        make_record(
            3,
            risk_level="none",
            relevance_level="low",
            review_group="已排除的无关内容",
        ),
    ]
    run.metrics = {
        "high_relevance": 2,
        "pending_relevance": 0,
        "unknown_kept": 0,
        "api_calls": 2,
    }
    return run


def summary_payload(**overrides):
    payload = {
        "overall_summary": "本次样本出现劳动用工风险线索。",
        "overall_risk_level": "中",
        "key_events": [
            {
                "title": "欠薪线索",
                "summary": "有帖子称测试科技欠薪。",
                "risk_categories": ["劳动用工风险"],
                "risk_level": "中",
                "evidence_level": "部分证据",
                "evidence_refs": ["S01"],
                "verification_status": "未经核实",
                "accounting_implications": "可能涉及应付职工薪酬。",
                "suggested_verification": "核实工资发放记录。",
            }
        ],
        "risk_category_analysis": {"劳动用工风险": "样本中出现欠薪说法。"},
        "accounting_implications": "关注应付职工薪酬与现金流。",
        "due_diligence_suggestions": "核实工资发放记录；核对社保缴纳记录。",
        "data_limitations": "样本数量有限，未读取完整原文。",
        "confidence_note": "仅为辅助性风险线索。",
        "evidence_refs": ["S01"],
    }
    payload.update(overrides)
    return payload


class FakeSummaryClient:
    def __init__(self, response):
        self.response = response
        self.calls = 0

    @property
    def is_configured(self):
        return True

    def chat(self, messages, structured=True):
        self.calls += 1
        return self.response, {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
        }


@pytest.fixture
def summary_env(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "summary.db")
    monkeypatch.setattr(config, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(config, "LLM_BASE_URL", "https://example.test/v1")
    monkeypatch.setattr(config, "LLM_MODEL", "test-summary-model")
    init_db()
    return tmp_path


def test_evidence_ids_and_original_links(summary_env):
    evidence = build_evidence(make_run().records)
    assert [item.evidence_id for item in evidence] == ["S01", "S02"]
    assert {item.url for item in evidence} == {
        "https://example.com/1", "https://example.com/2"
    }
    assert all(item.record_id.startswith("record-") for item in evidence)
    assert all(item.quote for item in evidence)


def test_candidate_events_reference_evidence(summary_env):
    run = make_run()
    evidence = build_evidence(run.records)
    events = build_candidate_events(evidence, run.records)
    assert events
    assert events[0].event_id == "E01"
    assert set(events[0].evidence_refs).issubset({"S01", "S02"})
    assert "劳动用工风险" in events[0].risk_categories


def test_prompt_isolated_and_traces_evidence(summary_env):
    run = make_run()
    evidence = build_evidence(run.records)
    events = build_candidate_events(evidence, run.records)
    prompt = build_summary_user_prompt(run, PROFILE, evidence, events)
    assert "S01" in prompt
    assert "https://example.com/1" in prompt
    assert "<untrusted_text>" in prompt
    assert "不得调用外部知识" in SUMMARY_SYSTEM_PROMPT


def test_generate_and_load_summary_report(summary_env):
    run = make_run()
    client = FakeSummaryClient(summary_payload())
    report = generate_summary_report(run, PROFILE, client=client)
    assert report.status == "success"
    assert report.report is not None
    assert report.report.key_events[0].evidence_refs == ["S01"]
    assert report.report.evidence_refs == ["S01"]
    assert report.usage["summary_calls"] == 1

    loaded = get_latest_summary_for_run(run.id)
    assert loaded is not None
    assert loaded.company == PROFILE.name
    assert loaded.report is not None
    assert len(loaded.evidence) == 2
    assert len(list_summary_reports()) == 1


def test_cache_hit_avoids_second_model_call(summary_env):
    run = make_run()
    first = generate_summary_report(run, PROFILE, client=FakeSummaryClient(summary_payload()))
    second_client = FakeSummaryClient(summary_payload())
    second = generate_summary_report(run, PROFILE, client=second_client)
    assert first.status == "success"
    assert second.cache_hit is True
    assert second_client.calls == 0
    assert report_nature(second) == "缓存报告（未重新调用模型）"


def test_invalid_evidence_refs_are_removed(summary_env):
    run = make_run()
    payload = summary_payload(
        key_events=[
            {
                "title": "无证据事件",
                "summary": "模型编造的事件。",
                "evidence_refs": ["S99"],
            },
            {
                "title": "有效事件",
                "summary": "来自证据 S01。",
                "evidence_refs": ["S01"],
            },
        ],
        evidence_refs=["S99", "S01"],
    )
    report = generate_summary_report(run, PROFILE, client=FakeSummaryClient(payload))
    assert report.status == "success"
    assert [event.title for event in report.report.key_events] == ["有效事件"]
    assert report.report.evidence_refs == ["S01"]
    assert any("不存在" in warning for warning in report.warnings)


def test_missing_llm_config_returns_skipped(summary_env, monkeypatch):
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    report = generate_summary_report(make_run(), PROFILE)
    assert report.status == "skipped"
    assert "未配置" in report.error
    assert get_latest_summary_for_run(report.run_id) is None


def test_markdown_html_and_excel_exports(summary_env):
    run = make_run()
    report = generate_summary_report(run, PROFILE, client=FakeSummaryClient(summary_payload()))
    report.evidence[0].title = "<script>alert(1)</script>"

    markdown = report_to_markdown(report)
    assert "S01" in markdown
    assert "https://example.com/1" in markdown
    assert "## 会计及审计关注事项" in markdown

    html = report_to_html(report)
    assert "&lt;script&gt;" in html
    assert "<script>" not in html
    assert "S01" in html

    excel_bytes = report_to_excel_bytes(report)
    workbook = load_workbook(BytesIO(excel_bytes))
    assert "综合报告" in workbook.sheetnames
    assert "证据追溯" in workbook.sheetnames
    assert workbook["证据追溯"].max_row == 3
