"""原文链接可达性检查（尽力而为，不消耗搜索 API 额度）。

本地网络无法访问不等于内容不存在，因此异常一律记为「尚未验证」。
"""
from __future__ import annotations

import logging

import httpx

import config

logger = logging.getLogger("yqjk")

LOGIN_MARKERS = ("passport", "login", "sso", "signin")


def check_link(url: str) -> str:
    """返回 verified/login_required/restricted/deleted/unverified 之一。"""
    if not url.startswith(("http://", "https://")):
        return "unverified"
    try:
        with httpx.Client(
            timeout=config.LINK_CHECK_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; OpinionMonitorPrototype/1.0)"},
        ) as client:
            try:
                response = client.head(url)
            except httpx.HTTPError:
                response = None
            if response is None or response.status_code in {405, 501}:
                with client.stream("GET", url) as streamed:
                    status = streamed.status_code
                    final_url = str(streamed.url)
            else:
                status = response.status_code
                final_url = str(response.url)
    except httpx.HTTPError as exc:
        logger.info("链接检查失败 %s: %s", url[:120], type(exc).__name__)
        return "unverified"
    except Exception as exc:
        logger.info("链接检查异常 %s: %s", url[:120], type(exc).__name__)
        return "unverified"

    lowered = final_url.lower()
    if status in {200, 201, 204, 301, 302, 303, 307, 308}:
        if any(marker in lowered for marker in LOGIN_MARKERS):
            return "login_required"
        return "verified"
    if status in {401, 407}:
        return "login_required"
    if status == 403:
        return "restricted"
    if status in {404, 410}:
        return "deleted"
    return "unverified"
