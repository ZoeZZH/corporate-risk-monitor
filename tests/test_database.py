from datetime import datetime

import config
from database import get_run, list_runs, save_run
from models import OpinionRecord, SearchRun


def test_save_and_load_run(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    run = SearchRun(
        company="测试公司",
        aliases=["测试"],
        time_preset="最近7天",
        risk_categories=["财务风险"],
        source="综合网页",
    )
    run.records.append(
        OpinionRecord(
            company="测试公司",
            title="测试标题",
            summary="测试摘要",
            url="https://example.com/1",
            published_at=datetime(2026, 1, 1, 12, 0, 0),
            time_status="known",
            risk_categories=["财务风险"],
        )
    )
    run.notes.append("测试备注")
    save_run(run)

    loaded = get_run(run.id)
    assert loaded is not None
    assert loaded.company == "测试公司"
    assert len(loaded.records) == 1
    assert loaded.records[0].risk_categories == ["财务风险"]
    assert loaded.notes == ["测试备注"]
    assert len(list_runs()) == 1
