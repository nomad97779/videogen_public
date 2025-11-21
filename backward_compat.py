"""
Модуль обратной совместимости
Позволяет старому коду работать с новой архитектурой
"""

from src.providers import registry, MediaItem, MediaType
from typing import List, Dict

class LegacyMediaSearch:
    """
    Обертка для старого кода IntelligentMediaSearch
    Использует новый registry внутри
    """
    
    def __init__(self):
        self.registry = registry
    
    def search_media_intelligent(self, text: str, max_results: int = 10) -> List[Dict]:
        """
        Старый интерфейс - возвращает список словарей
        Конвертирует MediaItem в старый формат
        """
        items = self.registry.search_all(text, limit=max_results)
        
        # Конвертируем в старый формат
        legacy_items = []
        for item in items:
            legacy_items.append({
                "type": "video",
                "source": item.source.lower(),
                "id": item.id,
                "title": item.title,
                "url": item.url,
                "download_url": item.download_url,
                "width": item.width,
                "height": item.height,
                "duration": item.duration,
                "provider": item.source.lower(),
                "relevance_score": item.relevance_score,
            })
        
        return legacy_items
    
    def download_media(self, media_item: Dict, filename: str) -> str:
        """Старый интерфейс скачивания"""
        from pathlib import Path
        from config import config
        
        output_path = Path(config.VIDEO_CACHE_DIR) / filename
        
        # Конвертируем обратно в MediaItem
        item = MediaItem(
            id=media_item["id"],
            type=MediaType.VIDEO,
            source=media_item["source"].capitalize(),
            title=media_item["title"],
            url=media_item["url"],
            download_url=media_item["download_url"],
            width=media_item.get("width", 0),
            height=media_item.get("height", 0),
        )
        
        return self.registry.download_media(item, str(output_path))

# Для импорта в старом коде
IntelligentMediaSearch = LegacyMediaSearch

__all__ = ["LegacyMediaSearch", "IntelligentMediaSearch"]
