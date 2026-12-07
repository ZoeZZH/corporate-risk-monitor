"""部分查询失败时不应中断整个任务（合成结果仅用于测试）。"""
from models import ProviderResponse, ProviderStatus, RawSearchResult, SearchRequest
from services import pipeline


class FakeProvider:
    name = "测试数据源"

    def __init__(self):
        self.calls = 0

    def search(self, query, *, window, source="综合网页", count=None):
        self.calls += 1
        if self.calls == 1:
            return ProviderResponse(
                provider=self.name, status=ProviderStatus.FAILED, message="模拟查询失败"
            )
        return ProviderResponse(
            provider=self.name,
            status=ProviderStatus.OK,
            results=[
                RawSearchResult(
                    provider=self.name,
                    platform="web",
                    title="示例公司被曝光欠薪三个月",
                    snippet="示例公司被曝光欠薪三个月，信息待核实",
                    url="https://news.example.com/story/1",
                    published_at_raw="",
                )
            ],
        )


def test_partial_failure_keeps_other_results(monkeypatch):
    monkeypatch.setattr(pipeline, "get_provider", lambda source: FakeProvider())
    request = SearchRequest(
        company="示例公司",
        risk_categories=["财务风险", "劳动用工风险"],
        max_queries=2,
        time_preset="不限时间",
    )
    run = pipeline.run_search(request, persist=False)
    assert len(run.query_log) >= 2
    assert run.metrics["api_calls"] >= 2
    assert len(run.records) >= 1
    assert any("失败" in note for note in run.notes)
    assert run.provider_status["测试数据源"] == "failed"
    assert run.records[0].analysis_status.value == "pending"
