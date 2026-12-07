from models import RawSearchResult, SearchRequest
from services.dedupe import dedupe_results
from services.query_builder import build_queries
from services.risk import matched_risk_terms, tag_risk_categories


def make_result(url, title="标题", snippet="摘要", platform="web"):
    return RawSearchResult(
        provider="测试源", url=url, title=title, snippet=snippet, platform=platform
    )


def test_dedupe_by_identity_and_url():
    items = [
        make_result("https://www.xiaohongshu.com/explore/abc123", "笔记一", platform="xiaohongshu"),
        make_result("https://www.xiaohongshu.com/search_result/abc123?xsec_token=t", "笔记一修订", platform="xiaohongshu"),
        make_result("https://news.example.com/a?utm_source=x", "新闻一"),
        make_result("https://news.example.com/a", "新闻一"),
    ]
    result = dedupe_results(items)
    assert len(result.kept) == 2
    assert result.stats.by_identity == 1
    assert result.stats.by_url == 1


def test_dedupe_keeps_different_platforms_reporting_same_event():
    items = [
        make_result("https://a.example.com/1", "某公司欠薪三个月", platform="web"),
        make_result("https://www.douyin.com/video/123", "某公司欠薪三个月", platform="douyin"),
    ]
    assert len(dedupe_results(items).kept) == 2


def test_query_builder_caps_queries():
    request = SearchRequest(
        company="测试公司",
        aliases=["测试"],
        risk_categories=["财务风险", "持续经营风险", "劳动用工风险", "声誉风险"],
        max_queries=10,
    )
    queries = build_queries(request)
    assert len(queries) <= 4
    assert all("测试公司" in query for query in queries)
    assert all(len(query) <= 60 for query in queries)


def test_query_builder_alias_query():
    request = SearchRequest(company="长名称有限公司", aliases=["简称"], max_queries=4)
    queries = build_queries(request)
    assert any("简称" in query for query in queries)


def test_risk_tagging_multiple_categories():
    tags = tag_risk_categories("该公司被曝光欠薪，并回应不存在欠薪问题")
    assert "劳动用工风险" in tags
    assert "声誉风险" in tags
    assert "官方回应" in tags


def test_risk_tagging_ignores_negated_related_party_transaction():
    text = (
        "宁德时代全资子公司参与投资产业投资基金。本次投资不构成深圳证券交易所"
        "创业板股票上市规则项下的关联交易，亦不构成重大资产重组。"
    )
    tags = tag_risk_categories(text)
    assert "公司治理风险" not in tags


def test_risk_tagging_ignores_regulation_title_mention():
    text = (
        "根据深圳证券交易所创业板股票上市规则、上市公司自律监管指引第7号交易与关联交易"
        "等法律法规，公司履行了审批程序。"
    )
    assert "关联交易" not in matched_risk_terms(text)


def test_risk_tagging_keeps_real_related_party_transaction():
    text = "该公司被监管调查存在未披露关联交易，可能损害中小股东利益。"
    assert "关联交易" in matched_risk_terms(text)
    assert "公司治理风险" in tag_risk_categories(text)
