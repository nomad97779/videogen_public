"""
Базовые классы для системы субтитров
Шаг 7: Рефакторинг системы субтитров
"""

from abc import ABC, abstractmethod
from typing import List, Tuple
from dataclasses import dataclass
from enum import Enum

class SubtitleStyle(Enum):
    """Стиль субтитров"""
    STATIC = "static"
    TYPING = "typing"
    FADE = "fade"
    SLIDE = "slide"

class SubtitlePosition(Enum):
    """Позиция субтитров"""
    BOTTOM = "bottom"
    TOP = "top"
    CENTER = "center"

@dataclass
class SubtitleSegment:
    """Сегмент субтитра"""
    text: str
    start_time: float
    end_time: float
    position: SubtitlePosition = SubtitlePosition.BOTTOM
    style: SubtitleStyle = SubtitleStyle.STATIC
    
    @property
    def duration(self) -> float:
        return self.end_time - self.start_time

class BaseSubtitleGenerator(ABC):
    """Базовый класс для генераторов субтитров"""
    
    @abstractmethod
    def split_text(self, text: str, max_chars: int = 60) -> List[str]:
        """Разбивает текст на части"""
        pass
    
    @abstractmethod
    def create_segments(self, text: str, audio_duration: float) -> List[SubtitleSegment]:
        """Создает сегменты субтитров"""
        pass
    
    @abstractmethod
    def render(self, video_path: str, segments: List[SubtitleSegment], 
               output_path: str) -> str:
        """Рендерит субтитры на видео"""
        pass

# Заглушка для будущей реализации
# TODO: Реализовать MoviePySubtitleGenerator и FFmpegSubtitleGenerator
