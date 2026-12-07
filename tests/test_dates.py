from datetime import date, datetime, timezone

import pytest

from utils.dates import is_within_window, parse_published_at, resolve_time_window


def test_resolve_presets():
    now = datetime(2026, 1, 30, 12, 0, 0)
    week = resolve_time_window("最近7天", now=now)
    assert week.freshness == "oneWeek"
    assert week.start == datetime(2026, 1, 23, 12, 0, 0)
    assert is_within_window(datetime(2026, 1, 28), week)
    assert not is_within_window(datetime(2026, 1, 1), week)


def test_custom_range_and_validation():
    window = resolve_time_window(
        "自定义", custom_start=date(2025, 1, 1), custom_end=date(2025, 1, 31)
    )
    assert window.freshness == "2025-01-01..2025-01-31"
    with pytest.raises(ValueError):
        resolve_time_window("自定义", custom_start=date(2025, 2, 1), custom_end=date(2025, 1, 1))
    with pytest.raises(ValueError):
        resolve_time_window("自定义")


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("2025-05-23T00:00:00+08:00", datetime(2025, 5, 22, 16, 0, 0)),
        ("2025-05-23 10:20:30", datetime(2025, 5, 23, 10, 20, 30)),
        ("2025/05/23", datetime(2025, 5, 23)),
        ("2025年05月23日", datetime(2025, 5, 23)),
        ("", None),
        ("发布时间未知", None),
    ],
)
def test_parse_published_at(raw, expected):
    assert parse_published_at(raw) == expected


def test_epoch_milliseconds():
    epoch_ms = int(datetime(2025, 5, 23, tzinfo=timezone.utc).timestamp() * 1000)
    assert parse_published_at(epoch_ms) == datetime(2025, 5, 23)


def test_unknown_time_is_not_treated_as_current():
    window = resolve_time_window("不限时间")
    assert is_within_window(None, window) is False
