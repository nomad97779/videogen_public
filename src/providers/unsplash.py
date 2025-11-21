"""
Unsplash медиа-провайдер (фото)
Конвертирует фото в статичное видео с zoom эффектом
"""

import requests
from typing import List, Optional
from .base import BaseMediaProvider, MediaItem, MediaType
from utils.logger import logger
from utils.api_helpers import api_retry

class UnsplashProvider(BaseMediaProvider):
    """Провайдер для Unsplash API (фото)"""
    
    BASE_URL = "https://api.unsplash.com"
    
    @property
    def name(self) -> str:
        return "Unsplash"
    
    @property
    def requires_api_key(self) -> bool:
        return True
    
    def get_priority(self) -> int:
        return 4  # Низкий приоритет (это фото, не видео)
    
    @api_retry(max_attempts=3)
    def search_videos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """Поиск фото на Unsplash (для конвертации в видео)"""
        if not self.is_available:
            return []
        
        url = f"{self.BASE_URL}/search/photos"
        headers = {"Authorization": f"Client-ID {self.api_key}"}
        params = {
            "query": query,
            "per_page": min(limit, 10),
            "orientation": "landscape"
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            items = []
            for photo in data.get("results", []):
                # Берем high quality версию
                photo_url = photo.get("urls", {}).get("regular", "")
                
                if photo_url:
                    item = MediaItem(
                        id=photo["id"],
                        type=MediaType.PHOTO,  # Помечаем как фото
                        source=self.name,
                        title=photo.get("description") or photo.get("alt_description") or f"Unsplash {photo['id']}",
                        url=photo_url,
                        download_url=photo_url,
                        width=photo.get("width", 1920),
                        height=photo.get("height", 1080),
                        duration=5,  # Стандартная длительность для фото
                        author=photo.get("user", {}).get("name", "Unknown"),
                        license="Unsplash License"
                    )
                    
                    items.append(item)
            
            logger.info(f"{self.name}: найдено {len(items)} фото")
            return items
            
        except Exception as e:
            logger.error(f"{self.name} ошибка: {e}")
            return []
    
    def download(self, media: MediaItem, output_path: str) -> Optional[str]:
        """Скачивает фото"""
        try:
            response = requests.get(media.download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            logger.debug(f"✓ Фото скачано: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Ошибка скачивания: {e}")
            return None
