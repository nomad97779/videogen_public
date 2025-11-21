"""
Coverr медиа-провайдер (бесплатные видео)
"""

import requests
from typing import List, Optional
from .base import BaseMediaProvider, MediaItem, MediaType
from utils.logger import logger

class CoverrProvider(BaseMediaProvider):
    """Провайдер для Coverr (бесплатные видео)"""
    
    BASE_URL = "https://coverr.co"
    
    @property
    def name(self) -> str:
        return "Coverr"
    
    @property
    def requires_api_key(self) -> bool:
        return False  # Не требует API ключ
    
    def get_priority(self) -> int:
        return 3
    
    def search_videos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """
        Поиск на Coverr
        Note: Coverr не имеет публичного поискового API
        Возвращаем популярные видео
        """
        # Coverr требует web scraping или прямые ссылки
        # Для упрощения возвращаем пустой список
        logger.debug(f"{self.name}: API недоступен, используйте прямые ссылки")
        return []
    
    def download(self, media: MediaItem, output_path: str) -> Optional[str]:
        """Скачивает видео с Coverr"""
        try:
            response = requests.get(media.download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            return output_path
        except Exception as e:
            logger.error(f"Ошибка скачивания: {e}")
            return None
