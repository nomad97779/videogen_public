"""
Декораторы для автоматического кэширования функций
"""

import functools
import hashlib
import json
from typing import Callable, Any
from .manager import cache
from utils.logger import logger

def cache_result(cache_type: str, ttl: int = 86400, key_func: Callable = None):
    """
    Декоратор для кэширования результатов функций
    
    Args:
        cache_type: Тип кэша (llm, search, media, audio)
        ttl: Время жизни в секундах
        key_func: Функция для генерации ключа (опционально)
    
    Example:
        @cache_result("llm", ttl=3600)
        def analyze_text(text: str):
            return expensive_llm_call(text)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Генерируем ключ кэша
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # Используем аргументы как ключ
                key_data = {
                    "func": func.__name__,
                    "args": str(args),
                    "kwargs": str(sorted(kwargs.items()))
                }
                cache_key = json.dumps(key_data, sort_keys=True)
            
            # Пробуем получить из кэша
            cached = cache.get(cache_type, cache_key, ttl)
            if cached is not None:
                logger.debug(f"Использован кэш для {func.__name__}")
                return cached
            
            # Вычисляем результат
            result = func(*args, **kwargs)
            
            # Сохраняем в кэш
            cache.set(cache_type, cache_key, result)
            
            return result
        
        return wrapper
    return decorator

def cache_media_search(ttl: int = 3600):
    """Специализированный декоратор для кэширования поиска медиа"""
    def key_func(query: str, limit: int = 10):
        return f"search:{query}:limit{limit}"
    
    return cache_result("search", ttl=ttl, key_func=key_func)

def cache_llm_analysis(ttl: int = 86400):
    """Специализированный декоратор для кэширования LLM анализа"""
    def key_func(text: str):
        # Используем первые 500 символов + хэш полного текста
        text_hash = hashlib.md5(text.encode()).hexdigest()
        return f"llm:{text[:100]}:{text_hash}"
    
    return cache_result("llm", ttl=ttl, key_func=key_func)

__all__ = ["cache_result", "cache_media_search", "cache_llm_analysis"]
