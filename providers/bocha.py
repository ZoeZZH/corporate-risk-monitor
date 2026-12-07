"""博查 Web Search API 适配器（2026-11 按真实响应校正）。

官方文档：https://docs.bocha.cn/api/web-search
真实响应结构：顶层 {code, log_id, msg, data:{webPages:{value:[...]}}}。
外部网页内容一律视为不可信数据，只作字符串保存，不执行其中指令。
"""
from __future__ import annotations

import logging
import time

import httpx

import config
from models import ProviderResponse, ProviderStatus, RawSearchResult
from providers.base import SearchProvider
from utils.dates import TimeWindow, parse_time
from utils.urls import content_id_from_url, normalize_url, platform_from_url

logger = logging.getLogger("yqjk")

STATUS_ERRORS = {
    400: "请求参数错误，请检查查询词或配置",
    401: "API Key 无效，请检查 .env 中的 BOCHA_API_KEY",
    403: "余额不足或无权访问，请检查博查账户资源包",
    429: "请求达到频率限制，请稍后再试",
    500: "博查服务内部错误，请稍后重试",
}


class BochaProvider(SearchProvider):
    name = "博查 Web Search"

    @property
    def is_configured(self) -> bool:
        return bool(config.BOCHA_API_KEY)

    def search(
        self,
        query: str,
        *,
        window: TimeWindow,
        source: str = "综合网页",
        count: int | None = None,
    ) -> ProviderResponse:
        if not self.is_configured:
            return ProviderResponse(
                provider=self.name,
                status=ProviderStatus.NOT_CONFIGURED,
                message="未配置 BOCHA_API_KEY，请在 .env 中填写后再执行真实搜索。",
            )

        per_query = min(max(count or config.DEFAULT_RESULT_COUNT, 1), config.MAX_RESULT_COUNT)
        payload: dict[str, object] = {
            "query": query,
            "freshness": window.freshness or "noLimit",
            "summary": True,
            "count": per_query,
        }
        domains = config.get_source_domains(source)
        if domains:
            payload["include"] = "|".join(domains)

        started = time.monotonic()
        try:
            data = self._post(payload)
            code = int(data.get("code") or 0)
            if code != 200:
                message = STATUS_ERRORS.get(code, str(data.get("msg") or "接口返回异常")[:120])
                logger.warning("博查业务错误 code=%s msg=%s", code, data.get("msg"))
                return ProviderResponse(
                    provider=self.name,
                    status=ProviderStatus.FAILED,
                    message=f"接口错误 {code}：{message}",
                    elapsed_ms=int((time.monotonic() - started) * 1000),
                )
            results = self._parse(data, query)
        except Exception as exc:
            logger.warning("博查请求失败：%s", type(exc).__name__)
            return ProviderResponse(
                provider=self.name,
                status=ProviderStatus.FAILED,
                message=f"请求失败：{type(exc).__name__}。详情见 data/app.log。",
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )

        return ProviderResponse(
            provider=self.name,
            status=ProviderStatus.OK if results else ProviderStatus.NO_RESULTS,
            message="检索完成" if results else "接口正常返回，但没有匹配结果",
            results=results,
            elapsed_ms=int((time.monotonic() - started) * 1000),
        )

    def _post(self, payload: dict[str, object]) -> dict:
        headers = {
            "Authorization": f"Bearer {config.BOCHA_API_KEY}",
            "Content-Type": "application/json",
        }
        last_error = "未知错误"
        with httpx.Client(timeout=config.HTTP_TIMEOUT_SECONDS) as client:
            for attempt in range(config.HTTP_MAX_RETRIES + 1):
                try:
                    response = client.post(config.BOCHA_ENDPOINT, headers=headers, json=payload)
                except (httpx.TimeoutException, httpx.NetworkError) as exc:
                    last_error = f"网络异常 {type(exc).__name__}"
                    logger.warning("网络异常，第 %s 次重试：%s", attempt + 1, last_error)
                    if attempt < config.HTTP_MAX_RETRIES:
                        time.sleep(0.5 * (2**attempt))
                        continue
                    raise RuntimeError(last_error) from exc

                if response.status_code in {429, 500, 502, 503, 504} and attempt < config.HTTP_MAX_RETRIES:
                    logger.warning("HTTP %s，准备重试", response.status_code)
                    time.sleep(0.5 * (2**attempt))
                    continue
                if response.status_code != 200:
                    logger.error("博查返回 HTTP %s：%s", response.status_code, response.text[:200])
                    raise RuntimeError(f"HTTP {response.status_code}")
                try:
                    parsed = response.json()
                except ValueError as exc:
                    raise RuntimeError("响应不是合法 JSON") from exc
                if not isinstance(parsed, dict):
                    raise RuntimeError("响应格式异常")
                return parsed
        raise RuntimeError(f"重试耗尽：{last_error}")

    @staticmethod
    def _parse(data: dict, query: str) -> list[RawSearchResult]:
        payload = data.get("data") if isinstance(data.get("data"), dict) else data
        web_pages = payload.get("webPages") or {}
        values = web_pages.get("value") or [] if isinstance(web_pages, dict) else []
        results: list[RawSearchResult] = []
        for index, item in enumerate(values):
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "").strip()
            if not url.startswith(("http://", "https://")):
                continue

            # dateLastCrawled 在博查文档中实际也表示发布时间，但命名有歧义，需单独标注。
            published_raw = str(item.get("datePublished") or "").strip()
            time_source = "datePublished"
            time_note = ""
            if not published_raw:
                published_raw = str(item.get("dateLastCrawled") or "").strip()
                time_source = "dateLastCrawled（兼容性字段，可能非原文发布时间）"
                time_note = "使用兼容性时间字段，需人工核实是否为原文发布时间"
            # 官方文档说明：dateLastCrawled 的 Z 实际表示 UTC+8，不是 UTC。
            parse_input = published_raw
            if time_source.startswith("dateLastCrawled") and published_raw.endswith("Z"):
                parse_input = published_raw[:-1] + "+08:00"
            parsed_time = parse_time(parse_input)

            results.append(
                RawSearchResult(
                    provider="博查 Web Search",
                    platform=platform_from_url(url),
                    title=str(item.get("name") or "")[:300],
                    url=url,
                    snippet=str(item.get("summary") or item.get("snippet") or "")[:2000],
                    site_name=str(item.get("siteName") or "")[:120],
                    published_at=parsed_time.value,
                    published_at_raw=published_raw[:64],
                    published_at_source=time_source,
                    time_precision=parsed_time.precision,
                    time_note="；".join(filter(None, [parsed_time.note, time_note])),
                    is_navigational=bool(item.get("isNavigational")),
                    normalized_url=normalize_url(url),
                    content_id=content_id_from_url(url),
                    source_query=query,
                    rank=index,
                )
            )
        return results
