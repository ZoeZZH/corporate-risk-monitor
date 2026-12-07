"""采集作品集截图：只使用本地演示模式，不触发真实 API。"""
from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "portfolio" / "screenshots"
URL = "http://127.0.0.1:8501"


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUTPUT_DIR / "01-workbench-empty.png"), full_page=True)

        page.get_by_label("企业名称").fill("演示企业")
        page.get_by_role("checkbox", name=re.compile("演示模式")).check(force=True)
        page.get_by_role("button", name="开始搜索").click(force=True)
        page.get_by_text("当前会话结果", exact=False).wait_for(timeout=20000)
        page.get_by_role("tab", name="综合分析报告").click()
        page.wait_for_timeout(1500)
        page.get_by_role("tab", name="舆情监控").click()
        page.wait_for_timeout(1500)
        page.mouse.wheel(0, 1100)
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUTPUT_DIR / "02-demo-dashboard.png"), full_page=True)

        page.get_by_role("tab", name="综合分析报告").click()
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUTPUT_DIR / "03-demo-report.png"), full_page=True)

        expander = page.locator('[data-testid="stExpander"] summary').filter(has_text="E01")
        if expander.count() > 0:
            expander.first.click()
            page.wait_for_timeout(1200)
            page.screenshot(
                path=str(OUTPUT_DIR / "04-demo-report-event.png"), full_page=True
            )

        browser.close()
    for path in sorted(OUTPUT_DIR.glob("*.png")):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
