from datetime import datetime

from services.relevance import assess_relevance
from utils.dates import parse_time
from utils.urls import looks_like_content_url


def test_high_relevance_requires_full_name_and_risk_term():
    result = assess_relevance(
        "华域汽车系统股份有限公司", [], "华域汽车系统股份有限公司被曝光欠薪", "员工称拖欠工资三个月"
    )
    assert result.level == "high"
    assert result.matched_terms


def test_alias_only_is_pending_due_to_same_name_risk():
    result = assess_relevance(
        "华域汽车系统股份有限公司", ["华域"], "华域被曝欠薪", "网友讨论某公司欠薪"
    )
    assert result.level == "pending"
    assert "同名" in result.reason


def test_risk_term_without_company_is_low():
    result = assess_relevance("目标公司", [], "另一家公司宣布破产", "与本次监测对象无关")
    assert result.level == "low"


def test_job_ad_is_low():
    result = assess_relevance("目标公司", [], "目标公司招聘公告", "薪资待遇优厚，立即申请")
    assert result.level == "low"


def test_content_url_filter():
    ok, _ = looks_like_content_url("https://www.xiaohongshu.com/explore/abc123")
    assert ok
    bad, _ = looks_like_content_url("https://www.douyin.com/search/%E6%AC%A0%E8%96%AA")
    assert not bad
    bad2, _ = looks_like_content_url("https://www.xiaohongshu.com/explore/abc123", is_navigational=True)
    assert not bad2


def test_relative_time_uses_fetch_time():
    now = datetime(2026, 11, 28, 12, 0, 0)
    parsed = parse_time("3小时前", now=now)
    assert parsed.value == datetime(2026, 11, 28, 9, 0, 0)
    assert parsed.precision == "relative"


def test_yesterday_and_month_day():
    now = datetime(2026, 11, 28, 12, 0, 0)
    assert parse_time("昨天", now=now).value == datetime(2026, 11, 27)
    vague = parse_time("05-23", now=now)
    assert vague.value is None
    assert vague.precision == "month_day"


def test_unix_timestamp_and_invalid():
    from datetime import timezone
    epoch = int(datetime(2025, 5, 23, tzinfo=timezone.utc).timestamp())
    assert parse_time(epoch).value == datetime(2025, 5, 23)
    assert parse_time("发布时间未知").value is None
