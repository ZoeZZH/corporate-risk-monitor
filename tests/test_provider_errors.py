"""适配器异常分支测试：使用合成响应，不发起真实网络请求。"""
import config
from models import ProviderStatus
from providers.bocha import BochaProvider
from utils.dates import resolve_time_window

WINDOW = resolve_time_window("不限时间")


def provider_with_key(monkeypatch):
    monkeypatch.setattr(config, "BOCHA_API_KEY", "test-key")
    return BochaProvider()


def test_invalid_key(monkeypatch):
    provider = provider_with_key(monkeypatch)
    monkeypatch.setattr(provider, "_post", lambda payload: {"code": 401, "msg": "Invalid API KEY"})
    response = provider.search("测试", window=WINDOW)
    assert response.status == ProviderStatus.FAILED
    assert "API Key" in response.message


def test_insufficient_balance(monkeypatch):
    provider = provider_with_key(monkeypatch)
    monkeypatch.setattr(provider, "_post", lambda payload: {"code": 403, "msg": "no money"})
    response = provider.search("测试", window=WINDOW)
    assert response.status == ProviderStatus.FAILED
    assert "余额" in response.message


def test_rate_limit(monkeypatch):
    provider = provider_with_key(monkeypatch)
    monkeypatch.setattr(provider, "_post", lambda payload: {"code": 429, "msg": "request limit"})
    response = provider.search("测试", window=WINDOW)
    assert response.status == ProviderStatus.FAILED
    assert "频率" in response.message


def test_timeout(monkeypatch):
    provider = provider_with_key(monkeypatch)

    def raise_timeout(payload):
        raise RuntimeError("网络异常 TimeoutException")

    monkeypatch.setattr(provider, "_post", raise_timeout)
    response = provider.search("测试", window=WINDOW)
    assert response.status == ProviderStatus.FAILED
    assert "请求失败" in response.message


def test_missing_fields_do_not_crash():
    payload = {
        "data": {
            "webPages": {
                "value": [
                    {"url": "https://example.com/1"},
                    {"name": "无效链接", "url": "javascript:alert(1)"},
                    None,
                ]
            }
        }
    }
    results = BochaProvider._parse(payload, "测试")
    assert len(results) == 1
    assert results[0].title == ""
    assert results[0].published_at is None


def test_malformed_response():
    assert BochaProvider._parse({"data": 123}, "测试") == []


def test_normal_no_results(monkeypatch):
    provider = provider_with_key(monkeypatch)
    monkeypatch.setattr(
        provider, "_post", lambda payload: {"code": 200, "data": {"webPages": {"value": []}}}
    )
    response = provider.search("测试", window=WINDOW)
    assert response.status == ProviderStatus.NO_RESULTS
    assert response.results == []
