"""
Менеджер кэша для оптимизации повторяющихся операций
Кэширует: результаты LLM, поиск медиа, скачанные файлы, аудио
"""

import json
import hashlib
import time
from pathlib import Path
from typing import Any, Optional, Dict, List
from datetime import datetime, timedelta
from utils.logger import logger

class CacheManager:
    """
    Менеджер кэша с TTL и автоматической очисткой
    """
    
    def __init__(self, cache_dir: str = "./cache_data"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Поддиректории для разных типов кэша
        self.llm_cache = self.cache_dir / "llm"
        self.search_cache = self.cache_dir / "search"
        self.media_cache = self.cache_dir / "media"
        self.audio_cache = self.cache_dir / "audio"
        
        for cache in [self.llm_cache, self.search_cache, 
                     self.media_cache, self.audio_cache]:
            cache.mkdir(exist_ok=True)
        
        # Метаданные кэша
        self.meta_file = self.cache_dir / "cache_meta.json"
        self.meta = self._load_meta()
        
        logger.info(f"CacheManager инициализирован: {self.cache_dir}")
    
    def _load_meta(self) -> dict:
        """Загружает метаданные кэша"""
        if self.meta_file.exists():
            try:
                return json.loads(self.meta_file.read_text(encoding='utf-8'))
            except:
                return {}
        return {}
    
    def _save_meta(self):
        """Сохраняет метаданные"""
        try:
            self.meta_file.write_text(
                json.dumps(self.meta, indent=2, ensure_ascii=False),
                encoding='utf-8'
            )
        except Exception as e:
            logger.error(f"Ошибка сохранения метаданных кэша: {e}")
    
    def _hash_key(self, key: str) -> str:
        """Создает хэш для ключа"""
        return hashlib.md5(key.encode()).hexdigest()
    
    def _get_cache_path(self, cache_type: str, key: str) -> Path:
        """Возвращает путь к файлу кэша"""
        cache_dirs = {
            "llm": self.llm_cache,
            "search": self.search_cache,
            "media": self.media_cache,
            "audio": self.audio_cache,
        }
        
        cache_dir = cache_dirs.get(cache_type, self.cache_dir)
        key_hash = self._hash_key(key)
        return cache_dir / f"{key_hash}.json"
    
    def get(self, cache_type: str, key: str, ttl: int = 86400) -> Optional[Any]:
        """
        Получает данные из кэша
        
        Args:
            cache_type: Тип кэша (llm, search, media, audio)
            key: Ключ для поиска
            ttl: Time-to-live в секундах (по умолчанию 24 часа)
            
        Returns:
            Кэшированные данные или None
        """
        cache_path = self._get_cache_path(cache_type, key)
        
        if not cache_path.exists():
            logger.debug(f"Cache MISS: {cache_type}/{key[:30]}")
            return None
        
        try:
            data = json.loads(cache_path.read_text(encoding='utf-8'))
            
            # Проверяем TTL
            cached_time = data.get("timestamp", 0)
            if time.time() - cached_time > ttl:
                logger.debug(f"Cache EXPIRED: {cache_type}/{key[:30]}")
                cache_path.unlink()
                return None
            
            logger.debug(f"Cache HIT: {cache_type}/{key[:30]}")
            return data.get("value")
            
        except Exception as e:
            logger.error(f"Ошибка чтения кэша: {e}")
            return None
    
    def set(self, cache_type: str, key: str, value: Any):
        """
        Сохраняет данные в кэш
        
        Args:
            cache_type: Тип кэша
            key: Ключ
            value: Значение для сохранения
        """
        cache_path = self._get_cache_path(cache_type, key)
        
        try:
            data = {
                "key": key,
                "value": value,
                "timestamp": time.time(),
                "created_at": datetime.now().isoformat()
            }
            
            cache_path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding='utf-8'
            )
            
            # Обновляем метаданные
            self.meta[cache_type] = self.meta.get(cache_type, 0) + 1
            self._save_meta()
            
            logger.debug(f"Cache SET: {cache_type}/{key[:30]}")
            
        except Exception as e:
            logger.error(f"Ошибка записи в кэш: {e}")
    
    def delete(self, cache_type: str, key: str):
        """Удаляет элемент из кэша"""
        cache_path = self._get_cache_path(cache_type, key)
        if cache_path.exists():
            cache_path.unlink()
            logger.debug(f"Cache DELETE: {cache_type}/{key[:30]}")
    
    def clear(self, cache_type: Optional[str] = None):
        """
        Очищает кэш
        
        Args:
            cache_type: Тип кэша для очистки (None = все)
        """
        if cache_type:
            cache_dirs = {
                "llm": self.llm_cache,
                "search": self.search_cache,
                "media": self.media_cache,
                "audio": self.audio_cache,
            }
            
            cache_dir = cache_dirs.get(cache_type)
            if cache_dir and cache_dir.exists():
                for file in cache_dir.glob("*.json"):
                    file.unlink()
                logger.info(f"Кэш {cache_type} очищен")
        else:
            # Очищаем весь кэш
            for cache_dir in [self.llm_cache, self.search_cache, 
                            self.media_cache, self.audio_cache]:
                for file in cache_dir.glob("*.json"):
                    file.unlink()
            self.meta = {}
            self._save_meta()
            logger.info("Весь кэш очищен")
    
    def cleanup_expired(self, ttl: int = 86400):
        """
        Удаляет устаревшие записи
        
        Args:
            ttl: Время жизни в секундах
        """
        removed = 0
        
        for cache_dir in [self.llm_cache, self.search_cache, 
                         self.media_cache, self.audio_cache]:
            for file in cache_dir.glob("*.json"):
                try:
                    data = json.loads(file.read_text(encoding='utf-8'))
                    cached_time = data.get("timestamp", 0)
                    
                    if time.time() - cached_time > ttl:
                        file.unlink()
                        removed += 1
                except:
                    continue
        
        logger.info(f"Очищено {removed} устаревших записей")
        return removed
    
    def get_stats(self) -> Dict:
        """Возвращает статистику кэша"""
        stats = {
            "total_size_mb": 0,
            "cache_types": {}
        }
        
        for cache_type, cache_dir in [
            ("llm", self.llm_cache),
            ("search", self.search_cache),
            ("media", self.media_cache),
            ("audio", self.audio_cache),
        ]:
            files = list(cache_dir.glob("*.json"))
            size = sum(f.stat().st_size for f in files)
            
            stats["cache_types"][cache_type] = {
                "count": len(files),
                "size_mb": size / (1024 * 1024)
            }
            stats["total_size_mb"] += size / (1024 * 1024)
        
        return stats

# Глобальный экземпляр кэша
cache = CacheManager()

__all__ = ["CacheManager", "cache"]
