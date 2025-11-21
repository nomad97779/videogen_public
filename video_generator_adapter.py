"""
Адаптер для интеграции новой системы провайдеров с video_generator.py
Позволяет постепенную миграцию кода
"""

from typing import List, Optional
from pathlib import Path
from src.providers import registry, MediaItem
from utils.logger import logger
from config import config

class VideoGeneratorAdapter:
    """
    Адаптер между новой системой провайдеров и старым video_generator.py
    Преобразует MediaItem в старый формат словарей
    """
    
    def __init__(self):
        self.registry = registry
    
    def get_video_clips_new(self, text: str, num_clips: int) -> List[str]:
        """
        Новый метод получения видео через registry
        Возвращает пути к скачанным файлам
        
        Args:
            text: Текст для анализа
            num_clips: Количество нужных клипов
            
        Returns:
            Список путей к видео файлам
        """
        logger.info(f"Поиск {num_clips} видео через новую систему провайдеров...")
        
        # Поиск через все провайдеры
        items = self.registry.search_all(text, limit=num_clips * 2)
        
        if not items:
            logger.warning("Провайдеры не вернули видео")
            return []
        
        logger.info(f"Найдено {len(items)} потенциальных видео")
        
        # Скачиваем видео
        video_paths = []
        for item in items:
            if len(video_paths) >= num_clips:
                break
            
            try:
                # Формируем имя файла
                filename = f"{item.source.lower()}_{item.id}.mp4"
                output_path = Path(config.VIDEO_CACHE_DIR) / filename
                
                # Пропускаем если уже скачан
                if output_path.exists():
                    video_paths.append(str(output_path))
                    logger.debug(f"Используется кэш: {filename}")
                    continue
                
                # Скачиваем
                logger.debug(f"Скачивание: {filename}")
                downloaded = self.registry.download_media(item, str(output_path))
                
                if downloaded:
                    video_paths.append(downloaded)
                    logger.info(f"✓ Скачано {len(video_paths)}/{num_clips}: {filename}")
                
            except Exception as e:
                logger.error(f"Ошибка скачивания {item.id}: {e}")
                continue
        
        logger.info(f"Получено {len(video_paths)} видео")
        return video_paths
    
    def get_provider_stats(self) -> dict:
        """Возвращает статистику провайдеров"""
        return self.registry.get_stats()

# Глобальный экземпляр адаптера
adapter = VideoGeneratorAdapter()

__all__ = ["VideoGeneratorAdapter", "adapter"]
