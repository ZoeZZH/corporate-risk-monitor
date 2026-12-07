"""数据源适配器。"""
from providers.base import SearchProvider
from providers.bocha import BochaProvider


def get_provider(source: str) -> SearchProvider:
    """第一阶段只有博查，接口预留给后续数据源。"""
    return BochaProvider()
