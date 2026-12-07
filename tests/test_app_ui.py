"""界面回归测试：只验证布局、状态提示和当前批次数据隔离，不触发真实 API。"""
from datetime import datetime
from pathlib import Path

import config
from models import AnalysisStatus, OpinionRecord, SearchRun
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
EXPECTED_TABS = ["舆情监控", "综合分析报告", "历史记录", "系统配置", "关于项目"]


def _new_app(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "app_ui.db")
    return AppTest.from_file(str(APP_PATH), default_timeout=30)


def _sample_run() -> SearchRun:
    run = SearchRun(company="示例科技有限公司", time_preset="最近30天", source="综合网页")
    run.metrics = {
        "raw_candidates": 12,
        "after_dedupe": 8,
        "api_calls": 2,
        "high_relevance": 1,
    }
    run.records = [
        OpinionRecord(
            company=run.company,
            title="关于欠薪的帖子",
            summary="帖子称示例科技存在欠薪线索。",
            url="https://example.com/1",
            published_at=datetime(2026, 12, 1, 10, 0),
            published_at_raw="2026-12-01 10:00",
            time_status="known",
            platform="weibo",
            risk_categories=["劳动用工风险"],
            relevance_level="high",
            relevance_score=80.0,
            risk_level="medium",
            evidence_level="partial",
            verification_status="unverified",
            review_group="待人工确认",
            analysis_status=AnalysisStatus.PENDING,
        ),
        OpinionRecord(
            company=run.company,
            title="正常经营新闻",
            summary="示例科技发布新产品。",
            url="https://example.com/2",
            published_at=datetime(2026, 12, 2, 9, 0),
            published_at_raw="2026-12-02 09:00",
            time_status="known",
            platform="news",
            risk_categories=[],
            relevance_level="high",
            relevance_score=70.0,
            risk_level="none",
            evidence_level="unknown",
            verification_status="unknown",
            review_group="一般相关舆情",
            analysis_status=AnalysisStatus.ANALYZED,
        ),
    ]
    return run


def test_app_renders_five_workbench_tabs(tmp_path, monkeypatch):
    at = _new_app(tmp_path, monkeypatch)
    at.run()
    assert not at.exception
    assert [tab.label for tab in at.tabs] == EXPECTED_TABS


def test_advanced_settings_are_collapsed_label(tmp_path, monkeypatch):
    at = _new_app(tmp_path, monkeypatch)
    at.run()
    assert not at.exception
    assert any("高级搜索设置（默认折叠" in item.label for item in at.expander)


def test_dashboard_uses_current_batch_and_candidate_wording(tmp_path, monkeypatch):
    at = _new_app(tmp_path, monkeypatch)
    at.session_state["current_run"] = _sample_run()
    at.run()
    assert not at.exception

    metric_labels = {item.label for item in at.metric}
    assert "原始搜索结果" in metric_labels
    assert "去重后候选" in metric_labels
    assert "风险候选线索" in metric_labels
    assert "待分析" in metric_labels

    warning_text = " ".join(item.value for item in at.warning)
    caption_text = " ".join(item.value for item in at.caption)
    assert "演示模式虚构数据" not in warning_text + caption_text
    assert "规则匹配只生成候选线索" in caption_text


def test_result_list_default_columns_are_compact(tmp_path, monkeypatch):
    at = _new_app(tmp_path, monkeypatch)
    at.session_state["current_run"] = _sample_run()
    at.run()
    assert not at.exception

    frames = [item.value for item in at.dataframe if hasattr(item, "value")]
    assert frames
    columns = list(frames[0].columns)
    assert columns == ["标题", "来源平台", "发布时间", "简短摘要", "风险标签", "分析状态", "原文链接"]


def test_light_theme_config_forces_readable_default():
    theme_path = APP_PATH.parent / ".streamlit" / "config.toml"
    assert theme_path.exists()
    content = theme_path.read_text(encoding="utf-8")
    assert 'base = "light"' in content
    assert 'textColor = "#172B4D"' in content
    assert 'backgroundColor = "#F4F6F8"' in content


def test_css_uses_explicit_readable_color_tokens():
    source = APP_PATH.read_text(encoding="utf-8")
    for token in (
        "--text-primary",
        "--text-secondary",
        "--text-muted",
        "--surface",
        "--border",
    ):
        assert token in source
    assert '"risk_red"' in source
    assert '"warning_orange"' in source
    assert "#5B6B7F" not in source
    assert "[data-testid=\"stSidebar\"]" in source
    assert "[data-testid=\"stMetricLabel\"]" in source
    assert ".stWarning" in source
    assert "input::placeholder" in source
