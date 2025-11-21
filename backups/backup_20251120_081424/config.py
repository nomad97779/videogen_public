#!/usr/bin/env python3
"""
Конфигурация генератора видео
Версия: 3.0
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

class VideoGeneratorConfig:
    """Класс конфигурации генератора видео"""
    
    def __init__(self):
        # === OLLAMA НАСТРОЙКИ ===
        self.OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3:mini")
        
        # === ОСНОВНЫЕ API КЛЮЧИ ===
        self.PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
        self.PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")
        self.UNSPLASH_API_KEY = os.getenv("UNSPLASH_API_KEY", "")
        
        # === РАСШИРЕННЫЕ API КЛЮЧИ ===
        self.STORYBLOCKS_API_KEY = os.getenv("STORYBLOCKS_API_KEY", "")
        self.COVERR_API_KEY = os.getenv("COVERR_API_KEY", "")
        self.MIXKIT_API_KEY = os.getenv("MIXKIT_API_KEY", "")
        self.VIDEVO_API_KEY = os.getenv("VIDEVO_API_KEY", "")
        self.DEPOSITPHOTOS_API_KEY = os.getenv("DEPOSITPHOTOS_API_KEY", "")
        self.SHUTTERSTOCK_API_KEY = os.getenv("SHUTTERSTOCK_API_KEY", "")
        
        # === НАСТРОЙКИ ПОИСКА ===
        self.INTELLIGENT_SEARCH_ENABLED = self._str_to_bool(os.getenv("INTELLIGENT_SEARCH_ENABLED", "True"))
        self.EXTENDED_SOURCES_ENABLED = self._str_to_bool(os.getenv("EXTENDED_SOURCES_ENABLED", "True"))
        self.PRIORITIZE_FREE_SOURCES = self._str_to_bool(os.getenv("PRIORITIZE_FREE_SOURCES", "True"))
        self.MAX_SEARCH_RESULTS = int(os.getenv("MAX_SEARCH_RESULTS", "15"))
        
        # === ОСНОВНЫЕ НАСТРОЙКИ ===
        self.USE_LOCAL_VIDEOS = self._str_to_bool(os.getenv("USE_LOCAL_VIDEOS", "True"))
        self.LOCAL_VIDEOS_DIR = os.getenv("LOCAL_VIDEOS_DIR", "./local_videos")
        self.VIDEO_RESOLUTION = (1280, 720)
        self.VIDEO_FPS = int(os.getenv("VIDEO_FPS", "30"))
        self.CLIP_DURATION = int(os.getenv("CLIP_DURATION", "5"))
        self.VIDEO_BITRATE = os.getenv("VIDEO_BITRATE", "4000k")
        self.VIDEO_PRESET = os.getenv("VIDEO_PRESET", "fast")
        
        # === TTS НАСТРОЙКИ ===
        self.TTS_ENGINE = os.getenv("TTS_ENGINE", "edge")
        self.TTS_VOICE = os.getenv("TTS_VOICE", "")
        self.AUDIO_CHECK_PAUSE = self._str_to_bool(os.getenv("AUDIO_CHECK_PAUSE", "True"))
        
        # === НАСТРОЙКИ СУБТИТРОВ ===
        self.SUBTITLES_ENABLED = self._str_to_bool(os.getenv("SUBTITLES_ENABLED", "True"))
        self.SUBTITLES_METHOD = os.getenv("SUBTITLES_METHOD", "moviepy")
        self.SUBTITLES_STYLE = os.getenv("SUBTITLES_STYLE", "typing")
        self.SUBTITLES_POSITION = os.getenv("SUBTITLES_POSITION", "bottom")
        self.SUBTITLES_FONT_SIZE = int(os.getenv("SUBTITLES_FONT_SIZE", "32"))
        self.SUBTITLES_COLOR = os.getenv("SUBTITLES_COLOR", "white")
        self.SUBTITLES_BG_COLOR = os.getenv("SUBTITLES_BG_COLOR", "black")
        self.SUBTITLES_BG_OPACITY = float(os.getenv("SUBTITLES_BG_OPACITY", "0.5"))
        self.SUBTITLES_OUTLINE = int(os.getenv("SUBTITLES_OUTLINE", "2"))
        
        # === ДИРЕКТОРИИ ===
        self.VIDEO_CACHE_DIR = os.getenv("VIDEO_CACHE_DIR", "./video_cache")
        self.OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./output")
        self.AUDIO_DIR = os.getenv("AUDIO_DIR", "./audio")
        
        # Создаем директории
        self._create_directories()
        
        # Валидация конфигурации
        self._validate_config()
    
    def _str_to_bool(self, value: str) -> bool:
        """Конвертирует строку в boolean"""
        return value.lower() in ('true', '1', 't', 'y', 'yes')
    
    def _create_directories(self):
        """Создает необходимые директории"""
        directories = [
            self.VIDEO_CACHE_DIR,
            self.OUTPUT_DIR,
            self.AUDIO_DIR,
            self.LOCAL_VIDEOS_DIR
        ]
        
        for dir_path in directories:
            Path(dir_path).mkdir(exist_ok=True)
    
    def _validate_config(self):
        """Валидация конфигурации"""
        # Проверяем обязательные API ключи
        if not self.PEXELS_API_KEY:
            print("⚠️  ВНИМАНИЕ: PEXELS_API_KEY не установлен. Поиск на Pexels будет недоступен.")
        
        # Проверяем доступность Ollama
        if self.INTELLIGENT_SEARCH_ENABLED:
            try:
                import requests
                response = requests.get(f"{self.OLLAMA_URL}/api/tags", timeout=5)
                if response.status_code != 200:
                    print("⚠️  ВНИМАНИЕ: Ollama недоступен. Интеллектуальный поиск будет отключен.")
                    self.INTELLIGENT_SEARCH_ENABLED = False
            except:
                print("⚠️  ВНИМАНИЕ: Ollama недоступен. Интеллектуальный поиск будет отключен.")
                self.INTELLIGENT_SEARCH_ENABLED = False
    
    def get_api_keys_status(self) -> dict:
        """Возвращает статус API ключей"""
        return {
            "pexels": bool(self.PEXELS_API_KEY),
            "pixabay": bool(self.PIXABAY_API_KEY),
            "unsplash": bool(self.UNSPLASH_API_KEY),
            "storyblocks": bool(self.STORYBLOCKS_API_KEY),
            "coverr": bool(self.COVERR_API_KEY),
            "mixkit": bool(self.MIXKIT_API_KEY),
            "videvo": bool(self.VIDEVO_API_KEY),
            "depositphotos": bool(self.DEPOSITPHOTOS_API_KEY),
            "shutterstock": bool(self.SHUTTERSTOCK_API_KEY),
        }
    
    def get_search_sources_status(self) -> dict:
        """Возвращает статус источников поиска"""
        return {
            "intelligent_search": self.INTELLIGENT_SEARCH_ENABLED,
            "extended_sources": self.EXTENDED_SOURCES_ENABLED,
            "local_videos": self.USE_LOCAL_VIDEOS,
            "prioritize_free": self.PRIORITIZE_FREE_SOURCES,
        }

# Создаем глобальный экземпляр конфигурации
config = VideoGeneratorConfig()