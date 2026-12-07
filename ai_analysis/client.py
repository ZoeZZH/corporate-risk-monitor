"""OpenAI 兼容聊天接口客户端：只负责网络调用与 JSON 解析，不含业务规则。"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

import config

logger = logging.getLogger("yqjk")


class LLMError(Exception):
    pass


class LLMNotConfigured(LLMError):
    pass


class LLMAuthError(LLMError):
    pass


class LLMRateLimit(LLMError):
    pass


class LLMTimeout(LLMError):
    pass


class LLMServiceError(LLMError):
    pass


class LLMResponseError(LLMError):
    pass


class LLMClient:
    @property
    def is_configured(self) -> bool:
        return bool(config.LLM_API_KEY and config.LLM_BASE_URL and config.LLM_MODEL)

    def chat(self, messages: list[dict[str, str]], *, structured: bool = True) -> tuple[dict, dict]:
        """返回 (解析后的 JSON 对象, usage)；失败时抛出 LLMError。"""
        if not self.is_configured:
            raise LLMNotConfigured("未配置 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL")

        body: dict[str, Any] = {
            "model": config.LLM_MODEL,
            "messages": messages,
            "temperature": 0.1,
        }
        if structured:
            body["response_format"] = {"type": "json_object"}
        if config.should_send_qwen_params():
            body["enable_thinking"] = config.LLM_ENABLE_THINKING
            body["enable_search"] = config.LLM_ENABLE_SEARCH
        headers = {
            "Authorization": f"Bearer {config.LLM_API_KEY}",
            "Content-Type": "application/json",
        }

        last_error: LLMError | None = None
        for attempt in range(config.LLM_MAX_RETRIES + 1):
            try:
                with httpx.Client(timeout=config.LLM_TIMEOUT) as client:
                    response = client.post(
                        f"{config.LLM_BASE_URL}/chat/completions", headers=headers, json=body
                    )
            except httpx.TimeoutException as exc:
                last_error = LLMTimeout("模型请求超时")
                logger.warning("LLM 超时，第 %s 次尝试", attempt + 1)
                if attempt < config.LLM_MAX_RETRIES:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise last_error from exc
            except httpx.NetworkError as exc:
                last_error = LLMServiceError(f"网络异常：{type(exc).__name__}")
                logger.warning("LLM 网络异常：%s", type(exc).__name__)
                if attempt < config.LLM_MAX_RETRIES:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise last_error from exc

            if response.status_code in {401, 403}:
                raise LLMAuthError(f"模型鉴权失败（HTTP {response.status_code}）")
            if response.status_code == 429:
                last_error = LLMRateLimit("模型请求被限流")
                if attempt < config.LLM_MAX_RETRIES:
                    time.sleep(1.0 * (2**attempt))
                    continue
                raise last_error
            if response.status_code >= 500:
                last_error = LLMServiceError(f"模型服务异常（HTTP {response.status_code}）")
                if attempt < config.LLM_MAX_RETRIES:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise last_error
            if response.status_code == 400 and structured:
                # 部分兼容接口不支持 response_format，改为普通 JSON 输出再试一次。
                logger.info("兼容接口不支持 response_format，改用普通 JSON 模式")
                return self.chat(messages, structured=False)
            if response.status_code != 200:
                raise LLMServiceError(f"模型返回 HTTP {response.status_code}")

            try:
                payload = response.json()
                content = payload["choices"][0]["message"]["content"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise LLMResponseError("模型响应格式异常") from exc

            if isinstance(content, list):
                content = "".join(
                    part.get("text", "") for part in content if isinstance(part, dict)
                )
            if not isinstance(content, str):
                raise LLMResponseError("模型响应内容不是文本")
            parsed = _extract_json(content)
            usage = payload.get("usage") or {}
            return parsed, {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            }
        raise last_error or LLMServiceError("模型调用失败")


def _extract_json(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    try:
        parsed = json.loads(text)
    except ValueError as exc:
        raise LLMResponseError("模型未返回合法 JSON") from exc
    if not isinstance(parsed, dict):
        raise LLMResponseError("模型返回的 JSON 不是对象")
    return parsed
