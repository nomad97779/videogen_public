"""
Local медиа-провайдер (локальные файлы)
"""

from pathlib import Path
from typing import List, Optional
import shutil
from .base import BaseMediaProvider, MediaItem, MediaType
from utils.logger import logger
from config import config

class LocalProvider(BaseMediaProvider):
    """Провайдер для локальных видео файлов"""
    
    SUPPORTED_EXTENSIONS = ['.mp4', '.mov', '.avi', '.mkv', '.webm']
    
    def __init__(self, directory: str = None):
        super().__init__()
        self.directory = Path(directory or config.LOCAL_VIDEOS_DIR)
    
    @property
    def name(self) -> str:
        return "Local"
    
    @property
    def requires_api_key(self) -> bool:
        return False
    
    @property
    def is_available(self) -> bool:
        """Проверяет наличие директории и файлов"""
        if not self.directory.exists():
            return False
        return len(list(self.directory.glob("*.*"))) > 0
    
    def get_priority(self) -> int:
        return 10  # Самый низкий приоритет (резервный вариант)
    
    def search_videos(self, query: str, limit: int = 10) -> List[MediaItem]:
        """Возвращает локальные видео (query игнорируется)"""
        if not self.directory.exists():
            logger.warning(f"{self.name}: директория {self.directory} не существует")
            return []
        
        items = []
        for ext in self.SUPPORTED_EXTENSIONS:
            for video_path in self.directory.glob(f"*{ext}"):
                if len(items) >= limit:
                    break
                
                try:
                    # Получаем базовую информацию о файле
                    size_mb = video_path.stat().st_size / (1024 * 1024)
                    
                    item = MediaItem(
                        id=video_path.stem,
                        type=MediaType.VIDEO,
                        source=self.name,
                        title=video_path.name,
                        url=str(video_path.absolute()),
                        download_url=str(video_path.absolute()),
                        width=1920,  # Предполагаем HD
                        height=1080,
                        duration=0,  # Неизвестно без анализа
                        description=f"Локальный файл ({size_mb:.1f} MB)"
                    )
                    
                    items.append(item)
                    
                except Exception as e:
                    logger.warning(f"Ошибка чтения {video_path}: {e}")
                    continue
        
        logger.info(f"{self.name}: найдено {len(items)} видео")
        return items
    
    def download(self, media: MediaItem, output_path: str) -> Optional[str]:
        """Копирует локальный файл"""
        try:
            source = Path(media.download_url)
            if source.exists():
                shutil.copy2(source, output_path)
                logger.debug(f"✓ Файл скопирован: {output_path}")
                return output_path
            else:
                logger.error(f"Исходный файл не найден: {source}")
                return None
        except Exception as e:
            logger.error(f"Ошибка копирования: {e}")
            return None
    
    def validate_media(self, media: MediaItem) -> bool:
        """Проверяет существование файла"""
        path = Path(media.download_url)
        return path.exists() and path.stat().st_size > 0
