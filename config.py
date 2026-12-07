"""系统配置：路径、环境变量、风险分类体系与时间范围预设。"""
from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "opinion.db"
LOG_PATH = DATA_DIR / "app.log"

# 联网搜索数据源（第一阶段：博查 Web Search API）
BOCHA_API_KEY = os.getenv("BOCHA_API_KEY", "").strip()
# 官方文档（2026-11 核对）：https://docs.bocha.cn/api/web-search
BOCHA_ENDPOINT = os.getenv(
    "BOCHA_ENDPOINT", "https://api.bocha.cn/v1/web-search"
).strip()

HTTP_TIMEOUT_SECONDS = float(os.getenv("HTTP_TIMEOUT_SECONDS", "15"))
HTTP_MAX_RETRIES = int(os.getenv("HTTP_MAX_RETRIES", "2"))
DEFAULT_RESULT_COUNT = int(os.getenv("DEFAULT_RESULT_COUNT", "20"))
MAX_RESULT_COUNT = 50
MAX_QUERIES_PER_SEARCH = int(os.getenv("MAX_QUERIES_PER_SEARCH", "4"))
MIN_TEXT_SIMILARITY = float(os.getenv("MIN_TEXT_SIMILARITY", "0.92"))
SUPPLEMENT_THRESHOLD = int(os.getenv("SUPPLEMENT_THRESHOLD", "3"))
LINK_CHECK_TIMEOUT = float(os.getenv("LINK_CHECK_TIMEOUT", "3"))
LINK_CHECK_MAX = int(os.getenv("LINK_CHECK_MAX", "8"))

# AI 语义分析（OpenAI 兼容接口，与搜索 API 配置相互独立）
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "30"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "1"))
LLM_MAX_ITEMS_PER_SEARCH = int(os.getenv("LLM_MAX_ITEMS_PER_SEARCH", "10"))
AI_ANALYSIS_ENABLED = os.getenv("AI_ANALYSIS_ENABLED", "false").strip().lower() in {
    "1", "true", "yes", "on"
}
# 千问 OpenAI 兼容接口扩展参数：HTTP 调用放在请求体顶层。
# 空值表示自动识别 qwen 模型或百炼域名并发送；显式 false 可避免其他服务拒绝未知字段。
LLM_SEND_QWEN_PARAMS_RAW = os.getenv("LLM_SEND_QWEN_PARAMS", "").strip().lower()
LLM_SEND_QWEN_PARAMS = (
    LLM_SEND_QWEN_PARAMS_RAW in {"1", "true", "yes", "on"}
    if LLM_SEND_QWEN_PARAMS_RAW else None
)
LLM_ENABLE_THINKING = os.getenv("LLM_ENABLE_THINKING", "false").strip().lower() in {
    "1", "true", "yes", "on"
}
LLM_ENABLE_SEARCH = os.getenv("LLM_ENABLE_SEARCH", "false").strip().lower() in {
    "1", "true", "yes", "on"
}


def should_send_qwen_params() -> bool:
    if LLM_SEND_QWEN_PARAMS is not None:
        return LLM_SEND_QWEN_PARAMS
    model = LLM_MODEL.lower()
    base_url = LLM_BASE_URL.lower()
    return "qwen" in model or "dashscope" in base_url or "aliyun" in base_url


AI_PROMPT_VERSION = "v1"
# 第四阶段：AI 综合报告；仍复用同一模型客户端，不新增付费数据源。
SUMMARY_PROMPT_VERSION = "v1"
SUMMARY_MAX_RECORDS = int(os.getenv("SUMMARY_MAX_RECORDS", "20"))
SUMMARY_MAX_TEXT_CHARS = int(os.getenv("SUMMARY_MAX_TEXT_CHARS", "16000"))
SUMMARY_MAX_EVENTS = int(os.getenv("SUMMARY_MAX_EVENTS", "6"))
# 价格为 0 表示未提供可靠价格配置，程序不估算费用。
LLM_PRICE_INPUT_PER_1K = float(os.getenv("LLM_PRICE_INPUT_PER_1K", "0"))
LLM_PRICE_OUTPUT_PER_1K = float(os.getenv("LLM_PRICE_OUTPUT_PER_1K", "0"))

# 风险分类体系：terms 用于规则打标与查询构造，可随时调整。
RISK_CATEGORIES: dict[str, list[str]] = {
    "财务风险": ["资金链断裂", "债务违约", "资不抵债", "拖欠货款", "现金流紧张"],
    "持续经营风险": ["破产", "清算", "倒闭", "停业", "闭店", "关店", "人去楼空"],
    "劳动用工风险": ["欠薪", "裁员", "降薪", "讨薪", "社保拖欠", "拖欠工资"],
    "财务报告风险": ["财务造假", "虚增收入", "会计差错", "审计争议", "财务舞弊"],
    "法律合规风险": ["诉讼", "行政处罚", "监管调查", "违法违规", "被罚款"],
    "公司治理风险": ["高管失联", "管理层变动", "关联交易", "内部控制问题", "实控人被查"],
    "声誉风险": ["曝光", "消费者投诉", "产品质量问题", "退款纠纷", "避雷"],
    "官方回应": ["澄清", "辟谣", "整改公告", "情况说明", "不存在欠薪"],
}

# 时间预设 -> (天数或 None, 博查 freshness 参数)
TIME_PRESETS: dict[str, tuple[int | None, str]] = {
    "最近24小时": (1, "oneDay"),
    "最近7天": (7, "oneWeek"),
    "最近30天": (30, "oneMonth"),
    "最近90天": (90, ""),
    "最近半年": (180, ""),
    "最近一年": (365, "oneYear"),
    "自定义": (None, ""),
    "不限时间": (None, "noLimit"),
}

# 数据源选项 -> 博查 include 参数（站点白名单）。
# 注意：只表示"尝试检索该站点的公开网页索引"，不代表能完整覆盖平台内容。
PLATFORM_SITE_FILTERS: dict[str, list[str]] = {
    "综合网页": [],
    "小红书公开索引": ["xiaohongshu.com"],
    "抖音公开索引": ["douyin.com"],
    "微博公开索引": ["weibo.com"],
    "知乎公开索引": ["zhihu.com"],
    "微信公众号文章": ["mp.weixin.qq.com"],
    "新闻媒体站点": [
        "news.cn", "xinhuanet.com", "people.com.cn", "chinanews.com.cn",
        "thepaper.cn", "sina.com.cn", "qq.com", "163.com",
    ],
    "企业官网/公告": [],
}

# 无法通过站点白名单精确定位的来源，使用查询词后缀辅助检索。
SOURCE_QUERY_SUFFIX: dict[str, str] = {
    "企业官网/公告": "官网 公告",
}


def get_source_domains(source: str) -> list[str]:
    return list(PLATFORM_SITE_FILTERS.get(source, []))


def get_source_suffix(source: str) -> str:
    return SOURCE_QUERY_SUFFIX.get(source, "")

DISCLAIMER = (
    "网络舆情仅为辅助性风险线索，不等同于已证实事实、充分适当的审计证据或正式审计结论。"
)


def configure_logging() -> None:
    """将运行日志写入 data/app.log，便于定位网络请求和解析问题。"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("yqjk")
    if logger.handlers:
        return
    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler(
        LOG_PATH, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logger.addHandler(handler)
