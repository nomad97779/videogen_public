"""
Реестр медиа-провайдеров
Автоматическая регистрация и управление провайдерами
"""

from typing import List, Dict
from .base import BaseMediaProvider, MediaItem, MediaType
from .pexels import PexelsProvider
from .pixabay import PixabayProvider
from .unsplash import UnsplashProvider
from .coverr import CoverrProvider
from .local import LocalProvider
from utils.logger import logger
from config import config

class ProviderRegistry:
    """Реестр всех медиа-провайдеров"""
    
    def __init__(self):
        self.providers: List[BaseMediaProvider] = []
        self._register_providers()
    
    def _register_providers(self):
        """Регистрирует все провайдеры"""
        # Регистрируем провайдеры с API ключами
        providers_config = [
            (PexelsProvider, config.PEXELS_API_KEY),
            (PixabayProvider, config.PIXABAY_API_KEY),
            (UnsplashProvider, config.UNSPLASH_API_KEY),
            # Coverr не требует ключа
            (CoverrProvider, None),
        ]
        
        for provider_class, api_key in providers_config:
            try:
                provider = provider_class(api_key=api_key)
                if provider.is_available:
                    self.providers.append(provider)
                    logger.info(f"✓ {provider.name} зарегистрирован")
                else:
                    logger.debug(f"○ {provider.name} недоступен (нет API ключа)")
            except Exception as e:
                logger.error(f"✗ Ошибка регистрации {provider_class.__name__}: {e}")
        

        # Регистрируем локальный провайдер (всегда доступен)
        try:
            local_provider = LocalProvider()
            if local_provider.is_available:
                self.providers.append(local_provider)
                logger.info(f"✓ {local_provider.name} зарегистрирован")
            else:
                logger.debug(f"○ {local_provider.name} недоступен (нет видео в директории)")
        except Exception as e:
            logger.error(f"✗ Ошибка регистрации LocalProvider: {e}")
        
        # Сортируем по приоритету
        self.providers.sort(key=lambda p: p.get_priority())
        
        logger.info(f"Зарегистрировано провайдеров: {len(self.providers)}")
    
    def get_available_providers(self) -> List[BaseMediaProvider]:
        """Возвращает список доступных провайдеров"""
        return [p for p in self.providers if p.is_available]
    
    def search_all(self, query: str, limit: int = 10) -> List[MediaItem]:
        """
        Поиск во всех провайдерах
        
        Args:
            query: Поисковой запрос
            limit: Максимум результатов на провайдера
            
        Returns:
            Список всех найденных MediaItem
        """
        all_items = []
        
        for provider in self.get_available_providers():
            try:
                items = provider.search_videos(query, limit)
                all_items.extend(items)
            except Exception as e:
                logger.error(f"Ошибка поиска в {provider.name}: {e}")
                continue
        
        # Убираем дубликаты по ID
        seen_ids = set()
        unique_items = []
        for item in all_items:
            key = f"{item.source}_{item.id}"
            if key not in seen_ids:
                seen_ids.add(key)
                unique_items.append(item)
        
        # Сортируем по релевантности
        unique_items.sort(key=lambda x: x.relevance_score, reverse=True)
        
        return unique_items
    
    def download_media(self, media: MediaItem, output_path: str) -> str:
        """
        Скачивает медиа через соответствующий провайдер
        
        Args:
            media: MediaItem для скачивания
            output_path: Путь для сохранения
            
        Returns:
            Путь к скачанному файлу
        """
        # Находим провайдер по имени
        provider = next((p for p in self.providers if p.name == media.source), None)
        
        if not provider:
            raise ValueError(f"Провайдер {media.source} не найден")
        
        return provider.download(media, output_path)
    
    def get_stats(self) -> Dict:
        """Возвращает статистику провайдеров"""
        return {
            "total": len(self.providers),
            "available": len(self.get_available_providers()),
            "providers": [
                {
                    "name": p.name,
                    "available": p.is_available,
                    "priority": p.get_priority(),
                    "requires_key": p.requires_api_key
                }
                for p in self.providers
            ]
        }

# Глобальный экземпляр реестра
registry = ProviderRegistry()

__all__ = [
    "BaseMediaProvider",
    "MediaItem",
    "MediaType",
    "ProviderRegistry",
    "registry",
    "PexelsProvider",
    "PixabayProvider",
    "UnsplashProvider",
    "CoverrProvider",
    "LocalProvider",
]
