"""独立模型接口连通性测试（1 次真实调用，不使用模拟结果）。

用法：python scripts/check_llm.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from ai_analysis.client import LLMClient, LLMError


def main() -> int:
    client = LLMClient()
    if not client.is_configured:
        print("未配置 AI 模型。请在 .env 中填写：")
        print("  LLM_API_KEY=你的模型密钥")
        print("  LLM_BASE_URL=https://api.deepseek.com/v1  （OpenAI 兼容端点）")
        print("  LLM_MODEL=deepseek-chat")
        print("可参考 .env.example；本脚本不会使用模拟结果冒充真实模型调用。")
        return 2

    print(f"模型：{config.LLM_MODEL}｜接口：{config.LLM_BASE_URL}｜密钥：已配置（不显示）")
    started = time.monotonic()
    try:
        payload, usage = client.chat(
            [
                {"role": "system", "content": "只输出 JSON，不要输出其他内容。"},
                {"role": "user", "content": '请输出 {"status":"ok"}'},
            ]
        )
    except LLMError as exc:
        print(f"调用失败：{type(exc).__name__}｜{exc}")
        return 1

    elapsed = int((time.monotonic() - started) * 1000)
    print(f"调用成功｜耗时 {elapsed}ms｜返回字段：{sorted(payload)}")
    print(
        f"Token：输入 {usage.get('prompt_tokens', 0)}｜"
        f"输出 {usage.get('completion_tokens', 0)}｜合计 {usage.get('total_tokens', 0)}"
    )
    if config.LLM_PRICE_INPUT_PER_1K > 0 or config.LLM_PRICE_OUTPUT_PER_1K > 0:
        cost = (
            usage.get("prompt_tokens", 0) / 1000 * config.LLM_PRICE_INPUT_PER_1K
            + usage.get("completion_tokens", 0) / 1000 * config.LLM_PRICE_OUTPUT_PER_1K
        )
        print(f"按配置单价估算费用：¥{cost:.6f}")
    else:
        print("未配置模型单价，不估算费用。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
