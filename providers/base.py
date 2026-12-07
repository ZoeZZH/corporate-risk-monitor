"""搜索数据源统一接口：后续接入百度/腾讯云时只需实现该接口。"""
from __future__ import annotations

from abc import ABC, abstractmethod

from models import ProviderResponse
from utils.dates import TimeWindow


class SearchProvider(ABC):
    name: str = "base"

    @property
    def is_configured(self) -> bool:
        return False

    @abstractmethod
    def search(
        self, query: str, *, window: TimeWindow, source: str = "综合网页"
    ) -> ProviderResponse:
        """执行单次搜索；任何失败都通过 ProviderResponse 返回，不向上抛异常。"""
        raise NotImplementedError
