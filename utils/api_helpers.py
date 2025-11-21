"""
Утилиты для работы с API запросами
Включает retry-логику с exponential backoff
Версия: 1.0
"""

from functools import wraps
from typing import Optional, Callable, Type
import time
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
    after_log
)
from utils.logger import logger
import requests

def api_retry(
    max_attempts: int = 3,
    min_wait: int = 1,
    max_wait: int = 10,
    exceptions: tuple = (requests.RequestException, requests.Timeout, requests.ConnectionError)
):
    """
    Декоратор для retry API запросов с exponential backoff
    
    Args:
        max_attempts: Максимальное количество попыток
        min_wait: Минимальное время ожидания (секунды)
        max_wait: Максимальное время ожидания (секунды)
        exceptions: Tuple исключений для retry
    
    Example:
        @api_retry(max_attempts=3)
        def fetch_data(url):
            return requests.get(url)
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=min_wait, max=max_wait),
        retry=retry_if_exception_type(exceptions),
        before_sleep=before_sleep_log(logger, "WARNING"),
        after=after_log(logger, "INFO"),
        reraise=True
    )

def safe_api_call(func: Callable, *args, **kwargs) -> Optional[dict]:
    """
    Безопасный вызов API функции с обработкой ошибок
    
    Args:
        func: Функция для вызова
        *args, **kwargs: Аргументы функции
    
    Returns:
        Результат функции или None при ошибке
    """
    try:
        return func(*args, **kwargs)
    except requests.Timeout:
        logger.error(f"Timeout при вызове {func.__name__}")
        return None
    except requests.ConnectionError:
        logger.error(f"Connection error при вызове {func.__name__}")
        return None
    except requests.RequestException as e:
        logger.error(f"Request error при вызове {func.__name__}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error при вызове {func.__name__}: {e}")
        return None

class APIRateLimiter:
    """Rate limiter для API запросов"""
    
    def __init__(self, calls_per_minute: int = 60):
        self.calls_per_minute = calls_per_minute
        self.min_interval = 60.0 / calls_per_minute
        self.last_call = 0.0
    
    def wait_if_needed(self):
        """Ожидает если необходимо для соблюдения rate limit"""
        elapsed = time.time() - self.last_call
        if elapsed < self.min_interval:
            wait_time = self.min_interval - elapsed
            logger.debug(f"Rate limit: ожидание {wait_time:.2f}s")
            time.sleep(wait_time)
        self.last_call = time.time()

# Создаем глобальные rate limiters для популярных API
pexels_limiter = APIRateLimiter(calls_per_minute=200)
pixabay_limiter = APIRateLimiter(calls_per_minute=100)
unsplash_limiter = APIRateLimiter(calls_per_minute=50)

__all__ = [
    "api_retry",
    "safe_api_call",
    "APIRateLimiter",
    "pexels_limiter",
    "pixabay_limiter",
    "unsplash_limiter"
]
