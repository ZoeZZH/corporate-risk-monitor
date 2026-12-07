from utils.urls import (
    content_id_from_url,
    identity_key,
    normalize_url,
    platform_from_url,
    text_similarity,
)


def test_normalize_url_removes_volatile_params():
    url = "https://www.example.com/a?xsec_token=abc&utm_source=web&id=7#section"
    assert normalize_url(url) == "https://example.com/a?id=7"


def test_invalid_url_is_rejected():
    assert normalize_url("javascript:alert(1)") == ""


def test_platform_and_content_id():
    xhs = "https://www.xiaohongshu.com/explore/65a1b2c3?xsec_token=xyz"
    douyin = "https://www.douyin.com/video/7123456789012345678"
    assert platform_from_url(xhs) == "xiaohongshu"
    assert content_id_from_url(xhs) == "65a1b2c3"
    assert content_id_from_url(douyin) == "7123456789012345678"
    assert identity_key(xhs) == "xiaohongshu:65a1b2c3"


def test_platform_mapping_for_social_sources():
    assert platform_from_url("https://weibo.com/123/ABC") == "weibo"
    assert platform_from_url("https://mp.weixin.qq.com/s/abc") == "weixin"
    assert platform_from_url("https://www.zhihu.com/question/1") == "zhihu"
    assert content_id_from_url("https://weibo.com/123/ABC") == "ABC"


def test_text_similarity_ignores_spaces_and_punctuation():
    left = "某公司，拖欠工资 三个月！"
    right = "某公司拖欠工资三个月"
    assert text_similarity(left, right) > 0.92
