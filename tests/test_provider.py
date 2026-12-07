"""单元测试：验证适配器字段映射（合成响应仅用于测试，不是真实搜索结果）。"""
import config
from models import ProviderStatus
from providers.bocha import BochaProvider


def test_parse_web_search_fields():
    payload = {
        "webPages": {
            "value": [
                {
                    "name": "示例标题",
                    "url": "https://www.xiaohongshu.com/explore/abc123?xsec_token=t",
                    "snippet": "摘要片段",
                    "summary": "更完整的摘要",
                    "siteName": "小红书",
                    "datePublished": "2025-05-23T10:20:30+08:00",
                },
                {"name": "无效链接", "url": "javascript:alert(1)"},
            ]
        }
    }
    results = BochaProvider._parse(payload, "测试查询")
    assert len(results) == 1
    item = results[0]
    assert item.platform == "xiaohongshu"
    assert item.content_id == "abc123"
    assert item.snippet == "更完整的摘要"
    assert item.published_at is not None
    assert item.published_at.hour == 2  # UTC 时间


def test_not_configured_does_not_call_network(monkeypatch):
    monkeypatch.setattr(config, "BOCHA_API_KEY", "")
    response = BochaProvider().search("任意查询", window=None)
    assert response.status == ProviderStatus.NOT_CONFIGURED
    assert response.results == []
