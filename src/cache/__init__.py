"""
Модуль кэширования
Обеспечивает быстрый доступ к повторяющимся операциям
"""

from .manager import CacheManager, cache
from .decorators import cache_result, cache_media_search, cache_llm_analysis

__all__ = [
    "CacheManager",
    "cache",
    "cache_result",
    "cache_media_search",
    "cache_llm_analysis",
]
