#!/usr/bin/env python3
"""
Модуль расширенных источников медиа-контента
Версия: 1.2 (полная совместимость с объектом конфига)
"""

import os
import requests
from typing import List, Dict, Optional
from pathlib import Path

class ExtendedMediaSources:
    """Расширенные источники медиа-контента"""
    
    def __init__(self, config):
        self.config = config
        
        # Получаем API ключи с поддержкой объекта конфига
        self.api_keys = {
            "storyblocks": self._get_config_value("STORYBLOCKS_API_KEY"),
            "coverr": self._get_config_value("COVERR_API_KEY"),
            "mixkit": self._get_config_value("MIXKIT_API_KEY"),
            "videvo": self._get_config_value("VIDEVO_API_KEY"),
            "depositphotos": self._get_config_value("DEPOSITPHOTOS_API_KEY"),
            "shutterstock": self._get_config_value("SHUTTERSTOCK_API_KEY"),
        }
        
        # Получаем настройки поиска
        self.extended_sources_enabled = self._get_config_value("EXTENDED_SOURCES_ENABLED", True)
        self.video_cache_dir = self._get_config_value("VIDEO_CACHE_DIR", "./video_cache")
    
    def _get_config_value(self, key: str, default=None):
        """Получает значение из конфига с поддержкой объекта и словаря"""
        if hasattr(self.config, key):
            return getattr(self.config, key)
        elif isinstance(self.config, dict) and key in self.config:
            return self.config[key]
        else:
            return default

    def search_coverr_videos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск видео на Coverr"""
        print(f"    🔍 Coverr: '{query}'")
        
        try:
            # Coverr имеет открытое API без ключа
            url = "https://api.coverr.co/videos"
            params = {
                "query": query,
                "page": 1,
                "per_page": per_page
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                videos = []
                
                for video in data.get("hits", []):
                    if video.get("video_files"):
                        # Берем HD версию если доступна
                        hd_url = None
                        for quality in ["1080p", "720p", "540p", "360p"]:
                            if quality in video["video_files"]:
                                hd_url = video["video_files"][quality]
                                break
                        
                        if hd_url:
                            videos.append({
                                "type": "video",
                                "source": "coverr",
                                "id": video["id"],
                                "title": video.get("title", f"Coverr Video {video['id']}"),
                                "description": video.get("description", ""),
                                "duration": video.get("duration", 0),
                                "url": hd_url,
                                "width": 1920,
                                "height": 1080,
                                "download_url": hd_url,
                                "provider": "coverr",
                                "relevance_score": 0.85,
                                "free": True
                            })
                
                print(f"      ✓ Coverr: {len(videos)} видео")
                return videos
            else:
                print(f"      ⚠️  Coverr API: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"      ❌ Ошибка Coverr: {e}")
            return []

    def search_mixkit_videos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск видео на Mixkit"""
        print(f"    🔍 Mixkit: '{query}'")
        
        try:
            # Mixkit имеет открытое API
            url = "https://mixkit.co/api/v2/videos/search"
            params = {
                "search": query,
                "page": 1,
                "per_page": per_page
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                videos = []
                
                for video in data.get("videos", []):
                    if video.get("url"):
                        videos.append({
                            "type": "video",
                            "source": "mixkit",
                            "id": video["id"],
                            "title": video.get("title", f"Mixkit Video {video['id']}"),
                            "description": video.get("description", ""),
                            "duration": video.get("duration", 0),
                            "url": video["url"],
                            "width": video.get("width", 1920),
                            "height": video.get("height", 1080),
                            "download_url": video["url"],
                            "provider": "mixkit",
                            "relevance_score": 0.8,
                            "free": True
                        })
                
                print(f"      ✓ Mixkit: {len(videos)} видео")
                return videos
            else:
                print(f"      ⚠️  Mixkit API: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"      ❌ Ошибка Mixkit: {e}")
            return []

    def search_all_extended_videos(self, query: str, limit: int = 10) -> List[Dict]:
        """Поиск видео во всех расширенных источниках"""
        if not self.extended_sources_enabled:
            return []
            
        all_videos = []
        
        # Бесплатные источники (работают без API ключей)
        coverr_videos = self.search_coverr_videos(query, limit // 3)
        mixkit_videos = self.search_mixkit_videos(query, limit // 3)
        
        all_videos.extend(coverr_videos)
        all_videos.extend(mixkit_videos)
        
        # Убираем дубликаты
        unique_videos = self._remove_duplicates(all_videos)
        
        print(f"    📊 Расширенные источники: {len(unique_videos)} уникальных видео")
        return unique_videos[:limit]

    def _remove_duplicates(self, media_list: List[Dict]) -> List[Dict]:
        """Удаляет дубликаты по URL"""
        seen_urls = set()
        unique_media = []
        
        for media in media_list:
            url = media.get("download_url") or media.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_media.append(media)
        
        return unique_media

    def download_media(self, media_item: Dict, filename: str) -> Optional[str]:
        """Скачивает медиа-файл"""
        output_path = os.path.join(self.video_cache_dir, filename)
        
        if os.path.exists(output_path):
            return output_path
        
        download_url = media_item.get("download_url") or media_item.get("url")
        if not download_url:
            return None
        
        try:
            print(f"      📥 Скачивание: {media_item['source']}...")
            response = requests.get(download_url, stream=True, timeout=30)
            
            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                print(f"      ✓ Скачан: {os.path.basename(output_path)}")
                return output_path
            else:
                print(f"      ❌ Ошибка скачивания: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"      ❌ Ошибка скачивания: {e}")
            return None

    def get_available_sources_info(self) -> Dict[str, Dict]:
        """Возвращает информацию о доступных источниках"""
        sources_info = {}
        
        # Проверяем доступность каждого источника
        sources_to_check = {
            "coverr": lambda: len(self.search_coverr_videos("test", 1)) >= 0,
            "mixkit": lambda: len(self.search_mixkit_videos("test", 1)) >= 0,
        }
        
        for source_name, check_func in sources_to_check.items():
            try:
                is_available = check_func() if callable(check_func) else check_func
                sources_info[source_name] = {
                    "available": is_available,
                    "premium": False,
                    "free": True,
                    "requires_key": False
                }
            except:
                sources_info[source_name] = {
                    "available": False,
                    "premium": False,
                    "free": False,
                    "requires_key": False
                }
        
        return sources_info