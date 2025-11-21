"""
Базовый класс для медиа-провайдеров
Определяет единый интерфейс для всех источников медиа
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

class MediaType(Enum):
    """Тип медиа"""
    VIDEO = "video"
    PHOTO = "photo"
    AUDIO = "audio"

@dataclass
class MediaItem:
    """Единая структура медиа-элемента"""
    id: str
    type: MediaType
    source: str  # Название провайдера
    title: str
    url: str
    download_url: str
    
    # Метаданные
    width: int = 0
    height: int = 0
    duration: float = 0  # секунды
    description: str = ""
    author: str = ""
    
    # Качество
    quality: str = "hd"  # sd, hd, fhd, 4k
    relevance_score: float = 1.0
    
    # Дополнительно
    tags: List[str] = None
    license: str = ""
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    @property
    def resolution(self) -> str:
        """Возвращает разрешение как строку"""
        return f"{self.width}x{self.height}"
    
    @property
    def is_hd(self) -> bool:
        """Проверяет является ли HD качеством"""
        return self.width >= 1280 and self.height >= 720

class BaseMediaProvider(ABC):
    """Базовый класс для всех медиа-провайдеров"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self._cache = {}
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Название провайдера"""
        pass
    
    @property
    def requires_api_key(self) -> bool:
        """Требуется ли API ключ"""
        return False
    
    @property
    def is_available(self) -> bool:
        """Доступен ли провайдер"""
        if self.requires_api_key:
            return bool(self.api_key)
        return True
    
    @abstractmethod
    def search_videos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """
        Поиск видео
        
        Args:
            query: Поисковой запрос
            limit: Максимум результатов
            
        Returns:
            Список MediaItem
        """
        pass
    
    def search_photos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """
        Поиск фото (опционально)
        
        Args:
            query: Поисковой запрос
            limit: Максимум результатов
            
        Returns:
            Список MediaItem
        """
        return []
    
    @abstractmethod
    def download(self, media: MediaItem, output_path: str) -> Optional[str]:
        """
        Скачивает медиа-файл
        
        Args:
            media: MediaItem для скачивания
            output_path: Путь для сохранения
            
        Returns:
            Путь к скачанному файлу или None
        """
        pass
    
    def get_priority(self) -> int:
        """
        Приоритет провайдера (чем меньше - тем выше)
        
        Returns:
            Приоритет (1 = высший, 10 = низший)
        """
        return 5
    
    def validate_media(self, media: MediaItem) -> bool:
        """
        Валидация медиа перед использованием
        
        Args:
            media: MediaItem для проверки
            
        Returns:
            True если медиа подходит
        """
        # Базовая валидация
        if media.type == MediaType.VIDEO:
            # Минимальное разрешение
            if media.width < 640 or media.height < 360:
                return False
            # Минимальная длительность
            if media.duration > 0 and media.duration < 2:
                return False
        
        return True
    
    def __repr__(self) -> str:
        status = "✓" if self.is_available else "✗"
        return f"{status} {self.name}"
