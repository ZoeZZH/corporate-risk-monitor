"""URL 标准化、平台识别与内容 ID 提取（复用旧版本的可用逻辑）。"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import parse_qs, urlsplit, urlunsplit


# 这些参数会变化但与内容身份无关，去重时剔除；原始 URL 仍完整保留。
VOLATILE_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "spm", "share_token", "xsec_token", "xsec_source", "source",
}

XHS_PATTERNS = (
    r"/search_result/([0-9A-Za-z]+)",
    r"/explore/([0-9A-Za-z]+)",
    r"/discovery/item/([0-9A-Za-z]+)",
)
DOUYIN_PATTERNS = (r"/video/(\d+)", r"/note/([0-9A-Za-z]+)")


def normalize_url(url: str) -> str:
    """用于去重与校验的规范化 URL；不做网络请求。"""
    if not url:
        return ""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return ""
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return ""
    query_items = [
        (key, value)
        for key, value in (
            item.split("=", 1) if "=" in item else (item, "")
            for item in parts.query.split("&")
            if item
        )
        if key.lower() not in VOLATILE_PARAMS
    ]
    query = "&".join(f"{key}={value}" for key, value in sorted(query_items))
    netloc = parts.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    return urlunsplit((parts.scheme.lower(), netloc, parts.path.rstrip("/"), query, ""))


NEWS_DOMAINS = (
    "news.cn", "xinhuanet.com", "people.com.cn", "chinanews.com.cn",
    "thepaper.cn", "sina.com.cn", "sina.com", "163.com", "qq.com",
    "sohu.com", "toutiao.com", "ifeng.com", "cnr.cn", "cctv.com",
)


def platform_from_url(url: str) -> str:
    """按原始 URL 判断来源平台，与获取渠道（博查）分开。"""
    try:
        host = urlsplit(url).netloc.lower()
    except ValueError:
        return "web"
    if "xiaohongshu.com" in host or "xhslink.com" in host:
        return "xiaohongshu"
    if "douyin.com" in host:
        return "douyin"
    if "weibo.com" in host:
        return "weibo"
    if "zhihu.com" in host:
        return "zhihu"
    if "mp.weixin.qq.com" in host:
        return "weixin"
    if any(domain in host for domain in NEWS_DOMAINS):
        return "news"
    if host.endswith("gov.cn"):
        return "government"
    return "web"


def content_id_from_url(url: str) -> str:
    """提取平台内容 ID；无法识别时返回空字符串。"""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    host = parts.netloc.lower()
    patterns: tuple[str, ...] = ()
    if "xiaohongshu.com" in host:
        patterns = XHS_PATTERNS
    elif "douyin.com" in host:
        patterns = DOUYIN_PATTERNS
    for pattern in patterns:
        match = re.search(pattern, parts.path)
        if match:
            return match.group(1)
    if "douyin.com" in host:
        modal_id = parse_qs(parts.query).get("modal_id", [])
        if modal_id and modal_id[0].isdigit():
            return modal_id[0]
    if "weibo.com" in host:
        segments = [segment for segment in parts.path.split("/") if segment]
        if len(segments) >= 2:
            return segments[-1]
    if "mp.weixin.qq.com" in host:
        matched = re.search(r"/s/([0-9A-Za-z]+)", parts.path)
        if matched:
            return matched.group(1)
        sn = parse_qs(parts.query).get("sn", [])
        if sn:
            return sn[0][:40]
    return ""


def identity_key(url: str, content_id: str = "") -> str:
    """首选 平台+内容ID，其次规范化 URL。"""
    platform = platform_from_url(url)
    item_id = content_id or content_id_from_url(url)
    if platform != "web" and item_id:
        return f"{platform}:{item_id}"
    normalized = normalize_url(url)
    return normalized or "url:unknown"


def normalize_text(text: str) -> str:
    """文本相似度比较用的规范化：NFKC、小写、去空白和标点。"""
    value = unicodedata.normalize("NFKC", text or "").lower()
    return re.sub(r"[\s\W_]+", "", value, flags=re.UNICODE)


def text_fingerprint(title: str, snippet: str = "") -> str:
    normalized = normalize_text(f"{title}{snippet}")
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest() if normalized else ""


def text_similarity(left: str, right: str) -> float:
    a, b = normalize_text(left), normalize_text(right)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def looks_like_content_url(
    url: str, content_id: str = "", *, is_navigational: bool = False
) -> tuple[bool, str]:
    """粗筛原文链接：只排除明显的搜索页/首页/用户主页，不改动原始 URL。"""
    normalized = normalize_url(url)
    if not normalized:
        return False, "无效链接"
    if is_navigational:
        return False, "搜索引擎标记为导航页"

    parts = urlsplit(normalized)
    host, path = parts.netloc.lower(), (parts.path or "/").lower().rstrip("/") or "/"
    platform = platform_from_url(normalized)
    item_id = content_id or content_id_from_url(normalized)

    if platform in {"xiaohongshu", "douyin"} and not item_id:
        return False, f"{platform} 非具体内容页（未识别内容 ID）"
    if path in {"/", "/search", "/search_result", "/explore", "/discovery", "/u", "/user"}:
        return False, "搜索首页或用户主页"
    if re.match(r"^/(search|explore|discovery)(/|$)", path) and not item_id:
        return False, "搜索结果列表页"
    if "weibo.com" in host and re.match(r"^/(u|home|search)(/|$)", path):
        return False, "微博用户页或搜索页"
    if "zhihu.com" in host and re.match(r"^/(search|people)(/|$)", path):
        return False, "知乎搜索页或用户主页"
    if "mp.weixin.qq.com" in host and not path.startswith("/s"):
        return False, "微信公众号非文章页"
    return True, "具体内容页（仅按 URL 结构粗筛）"
