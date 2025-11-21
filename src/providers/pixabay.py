"""
Pixabay медиа-провайдер
"""

import requests
from typing import List, Optional
from .base import BaseMediaProvider, MediaItem, MediaType
from utils.logger import logger
from utils.api_helpers import api_retry
from src.core.exceptions import APIError

class PixabayProvider(BaseMediaProvider):
    """Провайдер для Pixabay API"""
    
    BASE_URL = "https://pixabay.com/api"
    
    @property
    def name(self) -> str:
        return "Pixabay"
    
    @property
    def requires_api_key(self) -> bool:
        return True
    
    def get_priority(self) -> int:
        return 2
    
    @api_retry(max_attempts=3)
    def search_videos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """Поиск видео на Pixabay"""
        if not self.is_available:
            return []
        
        url = f"{self.BASE_URL}/videos/"
        params = {
            "key": self.api_key,
            "q": query,
            "per_page": min(limit, 20),
            "video_type": "all",
            "orientation": "horizontal"
        }
        
        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            items = []
            for video in data.get("hits", []):
                video_files = video.get("videos", {})
                
                # Выбираем лучшее качество
                video_url, width, height = self._get_best_video(video_files)
                
                if video_url:
                    item = MediaItem(
                        id=str(video["id"]),
                        type=MediaType.VIDEO,
                        source=self.name,
                        title=video.get("tags", f"Pixabay {video['id']}"),
                        url=video_url,
                        download_url=video_url,
                        width=width,
                        height=height,
                        duration=video.get("duration", 0),
                        author=video.get("user", "Unknown"),
                    )
                    
                    if self.validate_media(item):
                        items.append(item)
            
            logger.info(f"{self.name}: найдено {len(items)} видео")
            return items
            
        except Exception as e:
            logger.error(f"{self.name} ошибка: {e}")
            return []
    
    def _get_best_video(self, video_files: dict) -> tuple:
        """Выбирает видео лучшего качества"""
        for quality in ["large", "medium", "small"]:
            if quality in video_files:
                vf = video_files[quality]
                return vf["url"], vf.get("width", 0), vf.get("height", 0)
        return None, 0, 0
    
    def download(self, media: MediaItem, output_path: str) -> Optional[str]:
        """Скачивает медиа файл"""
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
