#!/usr/bin/env python3
"""
Конфигурация генератора видео с Pydantic валидацией
Версия: 4.0 (Полностью переработанная)
"""

import os
from pathlib import Path
from typing import Optional, Literal
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class VideoGeneratorConfig(BaseSettings):
    """Главная конфигурация приложения с автоматической валидацией"""
    
    # ========== OLLAMA ==========
    OLLAMA_URL: str = Field(
        default="http://localhost:11434",
        description="URL Ollama API"
    )
    OLLAMA_MODEL: str = Field(
        default="phi3:mini",
        description="Модель Ollama для анализа текста"
    )
    
    # ========== API КЛЮЧИ (основные) ==========
    PEXELS_API_KEY: str = Field(default="", description="Pexels API ключ")
    PIXABAY_API_KEY: str = Field(default="", description="Pixabay API ключ")
    UNSPLASH_API_KEY: str = Field(default="", description="Unsplash API ключ")
    
    # ========== API КЛЮЧИ (расширенные) ==========
    STORYBLOCKS_API_KEY: str = Field(default="", description="Storyblocks API ключ")
    COVERR_API_KEY: str = Field(default="", description="Coverr API ключ")
    MIXKIT_API_KEY: str = Field(default="", description="Mixkit API ключ")
    VIDEVO_API_KEY: str = Field(default="", description="Videvo API ключ")
    DEPOSITPHOTOS_API_KEY: str = Field(default="", description="DepositPhotos API ключ")
    SHUTTERSTOCK_API_KEY: str = Field(default="", description="Shutterstock API ключ")
    
    # ========== НАСТРОЙКИ ПОИСКА ==========
    INTELLIGENT_SEARCH_ENABLED: bool = Field(
        default=True,
        description="Использовать интеллектуальный поиск через LLM"
    )
    EXTENDED_SOURCES_ENABLED: bool = Field(
        default=True,
        description="Использовать расширенные источники медиа"
    )
    PRIORITIZE_FREE_SOURCES: bool = Field(
        default=True,
        description="Приоритет бесплатным источникам"
    )
    MAX_SEARCH_RESULTS: int = Field(
        default=15,
        ge=1,
        le=50,
        description="Максимум результатов поиска"
    )
    
    # ========== ВИДЕО ==========
    USE_LOCAL_VIDEOS: bool = Field(default=True)
    LOCAL_VIDEOS_DIR: Path = Field(default=Path("./local_videos"))
    VIDEO_RESOLUTION: tuple = Field(default=(1280, 720))
    VIDEO_FPS: int = Field(default=30, ge=24, le=60)
    CLIP_DURATION: int = Field(default=5, ge=1, le=30)
    VIDEO_BITRATE: str = Field(default="4000k")
    VIDEO_PRESET: Literal["ultrafast", "fast", "medium", "slow"] = Field(default="fast")
    
    # ========== TTS ==========
    TTS_ENGINE: Literal["edge", "silero", "piper", "gtts"] = Field(default="edge")
    TTS_VOICE: Optional[str] = Field(default=None)
    AUDIO_CHECK_PAUSE: bool = Field(default=True)
    
    # ========== СУБТИТРЫ ==========
    SUBTITLES_ENABLED: bool = Field(default=True)
    SUBTITLES_METHOD: Literal["moviepy", "ffmpeg"] = Field(default="moviepy")
    SUBTITLES_STYLE: Literal["typing", "static"] = Field(default="typing")
    SUBTITLES_POSITION: Literal["bottom", "top", "center"] = Field(default="bottom")
    SUBTITLES_FONT_SIZE: int = Field(default=32, ge=16, le=72)
    SUBTITLES_COLOR: str = Field(default="white")
    SUBTITLES_BG_COLOR: str = Field(default="black")
    SUBTITLES_BG_OPACITY: float = Field(default=0.5, ge=0.0, le=1.0)
    SUBTITLES_OUTLINE: int = Field(default=2, ge=0, le=5)
    
    # ========== ДИРЕКТОРИИ ==========
    VIDEO_CACHE_DIR: Path = Field(default=Path("./video_cache"))
    OUTPUT_DIR: Path = Field(default=Path("./output"))
    AUDIO_DIR: Path = Field(default=Path("./audio"))
    LOG_DIR: Path = Field(default=Path("./logs"))
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    @field_validator("VIDEO_RESOLUTION")
    def validate_resolution(cls, v, info):
        """Валидация разрешения видео"""
        if not isinstance(v, (tuple, list)) or len(v) != 2:
            raise ValueError("VIDEO_RESOLUTION должно быть (width, height)")
        width, height = v
        if width < 640 or height < 360:
            raise ValueError("Минимальное разрешение: 640x360")
        return tuple(v)
    
    @model_validator(mode="after")
    def create_directories(self):
        """Создает необходимые директории"""
        dirs = [
            self.VIDEO_CACHE_DIR,
            self.OUTPUT_DIR,
            self.AUDIO_DIR,
            self.LOCAL_VIDEOS_DIR,
            self.LOG_DIR,
        ]
        for dir_path in dirs:
            if dir_path:
                Path(dir_path).mkdir(parents=True, exist_ok=True)
        return self
    
    @model_validator(mode="after")
    def validate_api_keys(self):
        """Проверяет наличие хотя бы одного API ключа"""
        api_keys = [
            self.PEXELS_API_KEY,
            self.PIXABAY_API_KEY,
            self.UNSPLASH_API_KEY,
        ]
        if not any(api_keys) and not self.USE_LOCAL_VIDEOS:
            import warnings
            warnings.warn(
                "Нет API ключей для поиска медиа. Используйте локальные видео.",
                UserWarning
            )
        return self
    
    # ========== МЕТОДЫ ДОСТУПА ==========
    
    def get_api_keys_status(self) -> dict:
        """Возвращает статус всех API ключей"""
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
    
    def is_ollama_available(self) -> bool:
        """Проверяет доступность Ollama"""
        try:
            import requests
            response = requests.get(f"{self.OLLAMA_URL}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False

# Создаем глобальный экземпляр конфигурации
config = VideoGeneratorConfig()

# Обратная совместимость - экспортируем класс
__all__ = ["config", "VideoGeneratorConfig"]
