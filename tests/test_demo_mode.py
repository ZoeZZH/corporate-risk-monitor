"""演示模式回归测试：全部使用预置虚构样本，不触发真实 API 或数据库写入。"""
from pathlib import Path

import config
import database
import services.pipeline as pipeline
from ai_analysis import summary as summary_module
from models import AnalysisStatus, SearchRequest
from services.demo import DEMO_COMPANY, build_demo_run, build_demo_summary_report
from streamlit.testing.v1 import AppTest
from utils.report_export import (
    report_risk_frame,
    report_to_excel_bytes,
    report_to_html,
    report_to_markdown,
)

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def _demo_run():
    return build_demo_run(SearchRequest(company="任意企业名"))


def test_demo_run_has_representative_fictional_samples(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "demo.db")
    run = _demo_run()
    titles = "\n".join(item.title for item in run.records)

    assert run.company == DEMO_COMPANY
    assert run.is_demo is True
    assert len(run.records) == 13
    assert "经营公告" in titles
    assert "应收账款" in titles
    assert "工资发放延迟" in titles
    assert "消费者投诉" in titles
    assert "澄清" in titles
    assert "同名" in titles
    assert "无关" in titles

    assert run.metrics["raw_candidates"] == 18
    assert run.metrics["after_dedupe"] == 13
    assert run.metrics["api_calls"] == 0
    assert sum(
        1 for item in run.records if item.analysis_status == AnalysisStatus.ANALYZED
    ) == 11
    assert all(item.is_demo for item in run.records)
    assert all(item.url.startswith("https://example.com/") for item in run.records)


def test_demo_report_is_consistent_with_evidence_and_events(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "demo.db")
    run = _demo_run()
    report = build_demo_summary_report(run)

    assert report.is_demo is True
    assert report.status == "success"
    assert report.input_record_count == 13
    assert report.analyzed_count == 11
    assert len(report.evidence) == 11
    assert report.usage["summary_calls"] == 0
    assert report.report is not None

    valid_refs = {item.evidence_id for item in report.evidence}
    assert report.report.evidence_refs
    assert set(report.report.evidence_refs).issubset(valid_refs)
    for event in report.report.key_events:
        assert event.evidence_refs
        assert set(event.evidence_refs).issubset(valid_refs)

    risk_frame = report_risk_frame(report)
    categories = set(risk_frame["风险类别"])
    assert {"财务风险", "劳动用工风险", "声誉风险", "持续经营风险"}.issubset(categories)
    assert "预置演示分析" in "".join(report.notes)


def test_demo_mode_does_not_write_db_or_call_api(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "demo_app.db")
    database.init_db()

    def forbidden_search(*args, **kwargs):
        raise AssertionError("演示模式不得调用真实搜索")

    def forbidden_summary(*args, **kwargs):
        raise AssertionError("演示模式不得调用实时综合报告模型")

    monkeypatch.setattr(pipeline, "run_search", forbidden_search)
    monkeypatch.setattr(summary_module, "generate_summary_report", forbidden_summary)

    at = AppTest.from_file(str(APP_PATH), default_timeout=30)
    at.run()
    company_input = next(item for item in at.text_input if "企业名称" in item.label)
    company_input.set_value("任意企业名")
    demo_checkbox = next(item for item in at.checkbox if item.label.startswith("演示模式"))
    demo_checkbox.set_value(True)
    at.form_submit_button[0].click()
    at.run()

    assert not at.exception
    run = at.session_state["current_run"]
    assert run.is_demo is True
    assert len(run.records) == 13

    with database._connect() as connection:
        counts = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("search_runs", "opinions", "summary_reports", "ai_analysis_cache")
        }
    assert counts == {
        "search_runs": 0,
        "opinions": 0,
        "summary_reports": 0,
        "ai_analysis_cache": 0,
    }


def test_demo_report_exports_are_consistent(tmp_path, monkeypatch):
    from openpyxl import load_workbook
    from io import BytesIO

    import pandas as pd

    monkeypatch.setattr(config, "DB_PATH", tmp_path / "demo.db")
    run = _demo_run()
    report = build_demo_summary_report(run)

    markdown = report_to_markdown(report)
    assert "分析范围" in markdown
    assert "风险类别分布与综合分析" in markdown
    assert "建议核实资料" in markdown
    assert "S01" in markdown

    html = report_to_html(report)
    assert "<table>" in html
    assert "建议核实资料" in html
    assert "预置演示分析" in html

    records_frame = pd.DataFrame([{"标题": item.title} for item in run.records])
    excel_bytes = report_to_excel_bytes(report, records_frame)
    workbook = load_workbook(BytesIO(excel_bytes))
    assert "综合报告" in workbook.sheetnames
    assert "风险分布" in workbook.sheetnames
    assert "会计关注" in workbook.sheetnames
    assert "证据追溯" in workbook.sheetnames
    assert "舆情结果" in workbook.sheetnames
    assert workbook["舆情结果"].max_row == 14
