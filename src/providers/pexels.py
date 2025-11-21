"""
Pexels медиа-провайдер
"""

import requests
from typing import List, Optional
from .base import BaseMediaProvider, MediaItem, MediaType
from utils.logger import logger
from utils.api_helpers import api_retry
from src.core.exceptions import APIError, DownloadError

class PexelsProvider(BaseMediaProvider):
    """Провайдер для Pexels API"""
    
    BASE_URL = "https://api.pexels.com"
    
    @property
    def name(self) -> str:
        return "Pexels"
    
    @property
    def requires_api_key(self) -> bool:
        return True
    
    def get_priority(self) -> int:
        return 1  # Высший приоритет
    
    @api_retry(max_attempts=3)
    def search_videos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """Поиск видео на Pexels"""
        if not self.is_available:
            logger.warning(f"{self.name}: API ключ не настроен")
            return []
        
        url = f"{self.BASE_URL}/videos/search"
        headers = {"Authorization": self.api_key}
        params = {
            "query": query,
            "per_page": min(limit, 15),
            "orientation": "landscape",
            "size": "large"
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
            
            if response.status_code == 503:
                raise APIError(self.name, "Service temporarily unavailable", 503)
            
            response.raise_for_status()
            data = response.json()
            
            items = []
            for video in data.get("videos", []):
                # Ищем лучшее качество
                best_file = self._get_best_quality(video.get("video_files", []))
                
                if best_file:
                    item = MediaItem(
                        id=str(video["id"]),
                        type=MediaType.VIDEO,
                        source=self.name,
                        title=f"Pexels Video {video['id']}",
                        url=best_file["link"],
                        download_url=best_file["link"],
                        width=best_file.get("width", 0),
                        height=best_file.get("height", 0),
                        duration=video.get("duration", 0),
                        quality=best_file.get("quality", "hd"),
                        author=video.get("user", {}).get("name", "Unknown"),
                    )
                    
                    if self.validate_media(item):
                        items.append(item)
            
            logger.info(f"{self.name}: найдено {len(items)} видео")
            return items
            
        except requests.exceptions.RequestException as e:
            logger.error(f"{self.name} ошибка: {e}")
            return []
    
    def _get_best_quality(self, video_files: List[dict]) -> Optional[dict]:
        """Выбирает файл лучшего качества"""
        # Приоритет: Full HD > HD > SD
        for quality in ["hd", "sd"]:
            for vf in video_files:
                if vf.get("quality") == quality and vf.get("width", 0) >= 1280:
                    return vf
        
        # Если ничего не нашли, берем первый подходящий
        for vf in video_files:
            if vf.get("width", 0) >= 640:
                return vf
        
        return video_files[0] if video_files else None
    
    @api_retry(max_attempts=2)
    def download(self, media: MediaItem, output_path: str) -> Optional[str]:
        """Скачивает медиа файл"""
        try:
            logger.debug(f"Скачивание {media.id} из {self.name}...")
            
            response = requests.get(media.download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            logger.debug(f"✓ Скачано: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Ошибка скачивания из {self.name}: {e}")
            raise DownloadError(f"Failed to download from {self.name}: {e}")
