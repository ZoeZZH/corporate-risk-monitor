"""模型客户端请求体测试：仅验证兼容参数，不发起真实网络调用。"""
import httpx

import config
from ai_analysis.client import LLMClient


class FakeResponse:
    status_code = 200

    def json(self):
        return {
            "choices": [{"message": {"content": '{"status":"ok"}'}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }


def capture_request(monkeypatch, *, model, base_url, explicit, thinking=False, search=False):
    monkeypatch.setattr(config, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(config, "LLM_BASE_URL", base_url)
    monkeypatch.setattr(config, "LLM_MODEL", model)
    monkeypatch.setattr(config, "LLM_SEND_QWEN_PARAMS", explicit)
    monkeypatch.setattr(config, "LLM_ENABLE_THINKING", thinking)
    monkeypatch.setattr(config, "LLM_ENABLE_SEARCH", search)

    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, *, headers, json):
            captured.update({"url": url, "body": json})
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    payload, usage = LLMClient().chat([{"role": "user", "content": "hi"}])
    assert payload == {"status": "ok"}
    assert usage["total_tokens"] == 2
    return captured["body"]


def test_qwen_params_disable_thinking_and_search(monkeypatch):
    body = capture_request(
        monkeypatch,
        model="qwen3.7-flash",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        explicit=None,
    )
    assert body["enable_thinking"] is False
    assert body["enable_search"] is False
    assert body["response_format"] == {"type": "json_object"}


def test_qwen_params_can_be_disabled_for_other_providers(monkeypatch):
    body = capture_request(
        monkeypatch,
        model="gpt-4o-mini",
        base_url="https://api.openai.com/v1",
        explicit=False,
        thinking=True,
        search=True,
    )
    assert "enable_thinking" not in body
    assert "enable_search" not in body


def test_qwen_params_can_be_enabled_explicitly(monkeypatch):
    body = capture_request(
        monkeypatch,
        model="gpt-4o-mini",
        base_url="https://example.test/v1",
        explicit=True,
        thinking=True,
        search=True,
    )
    assert body["enable_thinking"] is True
    assert body["enable_search"] is True
