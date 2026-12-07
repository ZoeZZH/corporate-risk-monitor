"""日期解析与时间窗口工具。

对无法可靠确定年份或具体日期的内容，保留原始字符串与不确定性说明，
不把猜测结果当成已确认发布时间。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from config import TIME_PRESETS


@dataclass(frozen=True)
class TimeWindow:
    start: datetime | None
    end: datetime | None
    preset: str
    freshness: str = "noLimit"


@dataclass(frozen=True)
class ParsedTime:
    value: datetime | None
    precision: str = "unknown"  # minute / day / unix / relative / month_day / unknown
    note: str = ""
    raw: str = ""


def _to_naive(value: datetime) -> datetime:
    """统一转为无时区时间，避免本地时间与 API 时间比较时报错。"""
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def resolve_time_window(
    preset: str,
    now: datetime | None = None,
    custom_start: date | None = None,
    custom_end: date | None = None,
) -> TimeWindow:
    """把界面选择转换为时间窗口与搜索 API 的 freshness 参数。"""
    if preset not in TIME_PRESETS:
        raise ValueError(f"未知时间范围：{preset}")
    now = _to_naive(now or datetime.now())
    days, freshness = TIME_PRESETS[preset]

    if preset == "自定义":
        if custom_start is None or custom_end is None:
            raise ValueError("自定义时间范围需要填写开始和结束日期")
        if custom_start > custom_end:
            raise ValueError("开始日期不能晚于结束日期")
        start = datetime.combine(custom_start, datetime.min.time())
        end = datetime.combine(custom_end, datetime.max.time())
        return TimeWindow(start, end, preset, f"{custom_start}..{custom_end}")

    if preset == "不限时间":
        return TimeWindow(None, None, preset, freshness)

    start = now - timedelta(days=days or 0)
    if not freshness:
        freshness = f"{start.date()}..{now.date()}"
    return TimeWindow(start, now, preset, freshness)


def parse_time(value: Any, now: datetime | None = None) -> ParsedTime:
    """解析多种发布时间格式，返回时间值及其精度/不确定性。"""
    raw = "" if value is None else str(value).strip()
    if not raw:
        return ParsedTime(None, "unknown", "数据源未提供时间", raw)

    now = _to_naive(now or datetime.now())

    # 相对时间：以实际获取时间为基准推算。
    if raw in {"今天", "今日"}:
        return ParsedTime(now.replace(hour=0, minute=0, second=0, microsecond=0),
                          "relative", "相对时间「今天」，按获取日期推算", raw)
    if raw in {"昨天", "昨日"}:
        yesterday = now - timedelta(days=1)
        return ParsedTime(yesterday.replace(hour=0, minute=0, second=0, microsecond=0),
                          "relative", "相对时间「昨天」，按获取日期推算", raw)
    if raw == "前天":
        day_before = now - timedelta(days=2)
        return ParsedTime(day_before.replace(hour=0, minute=0, second=0, microsecond=0),
                          "relative", "相对时间「前天」，按获取日期推算", raw)
    if raw == "刚刚":
        return ParsedTime(now, "relative", "相对时间「刚刚」，按获取时刻推算", raw)
    relative = re.match(r"(\d+)\s*(分钟|小时|天|周|个月)前", raw)
    if relative:
        amount, unit = int(relative.group(1)), relative.group(2)
        deltas = {
            "分钟": timedelta(minutes=amount),
            "小时": timedelta(hours=amount),
            "天": timedelta(days=amount),
            "周": timedelta(weeks=amount),
            "个月": timedelta(days=30 * amount),
        }
        return ParsedTime(now - deltas[unit], "relative",
                          f"相对时间「{raw}」，按获取时刻推算", raw)

    # 仅有月日：年份不可靠，保留原文但不参与严格时间筛选。
    month_day = re.match(r"(?:(\d{4})年)?(\d{1,2})[月/-](\d{1,2})日?$", raw)
    if month_day and not month_day.group(1):
        return ParsedTime(None, "month_day", "仅有月日，年份未知，未参与严格时间筛选", raw)

    # Unix 时间戳（秒或毫秒）。
    if raw.isdigit() and len(raw) >= 10:
        parsed = parse_epoch(raw)
        if parsed:
            return ParsedTime(parsed, "unix", "Unix 时间戳按 UTC 解析", raw)

    # ISO 8601 / 标准年月日时分秒。
    value_text = raw.replace("Z", "+00:00").replace(" ", "T", 1)
    try:
        parsed = _to_naive(datetime.fromisoformat(value_text))
        precision = "minute" if ":" in raw else "day"
        return ParsedTime(parsed, precision, "标准或 ISO 日期格式", raw)
    except ValueError:
        pass

    for pattern, fmt in (
        (r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?\s+\d{1,2}:\d{2}(:\d{2})?", "%Y-%m-%d %H:%M:%S"),
        (r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?", "%Y-%m-%d %H:%M:%S"),
    ):
        matched = re.match(pattern, raw)
        if not matched:
            continue
        candidate = matched.group(0).replace("/", "-").replace("年", "-").replace("月", "-").rstrip("日")
        if ":" not in candidate:
            candidate += " 00:00:00"
        elif candidate.count(":") == 1:
            candidate += ":00"
        try:
            return ParsedTime(datetime.strptime(candidate, fmt),
                              "minute" if ":" in candidate[:11] else "day",
                              "标准日期格式", raw)
        except ValueError:
            continue

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        parsed = parse_epoch(str(value))
        if parsed:
            return ParsedTime(parsed, "unix", "Unix 时间戳按 UTC 解析", raw)

    return ParsedTime(None, "unknown", "无法可靠解析发布时间", raw)


def parse_epoch(text: str) -> datetime | None:
    try:
        seconds = float(text)
    except ValueError:
        return None
    if seconds > 1e11:
        seconds /= 1000
    try:
        return _to_naive(datetime.fromtimestamp(seconds, timezone.utc))
    except (ValueError, OverflowError, OSError):
        return None


def parse_published_at(value: Any) -> datetime | None:
    """兼容旧调用：只返回时间值，不返回精度信息。"""
    return parse_time(value).value


def is_within_window(published_at: datetime | None, window: TimeWindow) -> bool:
    """时间未知的内容返回 False；调用方应单独标记为「时间未知」。"""
    if published_at is None:
        return False
    published_at = _to_naive(published_at)
    if window.start and published_at < window.start:
        return False
    if window.end and published_at > window.end:
        return False
    return True
