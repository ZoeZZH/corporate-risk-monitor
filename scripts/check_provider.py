"""独立数据源连通性测试：需要真实 API Key，不使用任何模拟结果。

用法：
    python scripts/check_provider.py "企业名称 欠薪" --count 5
    python scripts/check_provider.py "企业名称" --source 小红书公开索引 --out data/xhs_sample.json

每次运行只发起 1 次搜索 API 调用，便于控制费用。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from providers.bocha import BochaProvider
from utils.dates import resolve_time_window


def main() -> int:
    parser = argparse.ArgumentParser(description="测试博查 Web Search API 连通性（1 次调用）")
    parser.add_argument("query", help="搜索词，例如：某某公司 欠薪")
    parser.add_argument("--source", default="综合网页", choices=list(config.PLATFORM_SITE_FILTERS))
    parser.add_argument("--freshness", default="不限时间", choices=list(config.TIME_PRESETS))
    parser.add_argument("--count", type=int, default=5, help="单次返回条数，1-50")
    parser.add_argument("--out", help="可选：把真实结果保存为 JSON 样本，便于人工核验")
    args = parser.parse_args()

    provider = BochaProvider()
    if not provider.is_configured:
        print("未配置 BOCHA_API_KEY。请复制 .env.example 为 .env 并填写密钥；本测试不会使用模拟数据。")
        return 2
    if not 1 <= args.count <= config.MAX_RESULT_COUNT:
        print(f"--count 需在 1 到 {config.MAX_RESULT_COUNT} 之间")
        return 2

    window = resolve_time_window(args.freshness)
    response = provider.search(
        args.query, window=window, source=args.source, count=args.count
    )
    print(f"接口：{config.BOCHA_ENDPOINT}")
    print(f"状态：{response.status.value}｜说明：{response.message}｜耗时：{response.elapsed_ms}ms｜API 调用：1 次")
    print(f"freshness：{window.freshness}｜source：{args.source}")

    with_time = sum(1 for item in response.results if item.published_at is not None)
    platforms: dict[str, int] = {}
    for item in response.results:
        platforms[item.platform] = platforms.get(item.platform, 0) + 1
    print(
        f"返回 {len(response.results)} 条｜发布时间可解析 {with_time} 条｜"
        f"平台分布 {platforms or '无'}"
    )
    for item in response.results:
        print(
            f"- [{item.platform}] {item.title or '（无标题）'}\n"
            f"  时间：{item.published_at_raw or '时间未知'}（来源：{item.published_at_source or '无'}；"
            f"精度：{item.time_precision}）\n"
            f"  站点：{item.site_name}\n  链接：{item.url}"
        )

    if args.out:
        target = Path(args.out)
        if not target.is_absolute():
            target = config.BASE_DIR / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {"query": args.query, "source": args.source, "freshness": window.freshness,
                 "results": [item.model_dump(mode="json") for item in response.results]},
                ensure_ascii=False, indent=2,
            ),
            encoding="utf-8",
        )
        print(f"样本已保存：{target}（仅含真实 API 返回，不含密钥）")

    return 0 if response.status.value in {"ok", "no_results"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
