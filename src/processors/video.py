"""
Улучшенный процессор для обработки видео
- Умное масштабирование с сохранением aspect ratio
- Проверка качества
- Автоматическая оптимизация
"""

from pathlib import Path
from typing import Optional, Tuple
from moviepy.editor import VideoFileClip
from utils.logger import logger

class VideoProcessor:
    """Процессор для обработки видео"""
    
    def __init__(self):
        self.min_width = 640
        self.min_height = 360
        self.target_width = 1280
        self.target_height = 720
    
    def validate_video(self, video_path: str) -> bool:
        """
        Проверяет качество видео
        
        Args:
            video_path: Путь к видео файлу
            
        Returns:
            True если видео подходит
        """
        try:
            clip = VideoFileClip(video_path)
            width, height = clip.size
            duration = clip.duration
            clip.close()
            
            # Проверки
            if width < self.min_width or height < self.min_height:
                logger.warning(f"Видео слишком маленькое: {width}x{height}")
                return False
            
            if duration < 2:
                logger.warning(f"Видео слишком короткое: {duration}s")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка валидации видео: {e}")
            return False
    
    def smart_resize(self, clip: VideoFileClip, 
                    target_size: Tuple[int, int]) -> VideoFileClip:
        """
        Умное масштабирование с сохранением aspect ratio
        
        Args:
            clip: Видео клип
            target_size: Целевое разрешение (width, height)
            
        Returns:
            Обработанный клип
        """
        current_width, current_height = clip.size
        target_width, target_height = target_size
        
        logger.debug(f"Масштабирование: {current_width}x{current_height} → {target_width}x{target_height}")
        
        # Вычисляем aspect ratios
        current_ratio = current_width / current_height
        target_ratio = target_width / target_height
        
        if abs(current_ratio - target_ratio) < 0.01:
            # Aspect ratio совпадает - простое масштабирование
            return clip.resize(newsize=target_size)
        
        # Aspect ratio отличается - используем crop или letterbox
        if current_ratio > target_ratio:
            # Видео шире - crop по ширине
            new_height = target_height
            new_width = int(new_height * current_ratio)
            resized = clip.resize(height=new_height)
            
            # Центрируем
            x_center = (new_width - target_width) // 2
            return resized.crop(x1=x_center, width=target_width)
        else:
            # Видео выше - crop по высоте
            new_width = target_width
            new_height = int(new_width / current_ratio)
            resized = clip.resize(width=new_width)
            
            # Центрируем
            y_center = (new_height - target_height) // 2
            return resized.crop(y1=y_center, height=target_height)
    
    def optimize_video(self, video_path: str, output_path: str,
                      target_size: Optional[Tuple[int, int]] = None) -> str:
        """
        Оптимизирует видео файл
        
        Args:
            video_path: Исходное видео
            output_path: Путь для сохранения
            target_size: Целевое разрешение
            
        Returns:
            Путь к оптимизированному видео
        """
        try:
            clip = VideoFileClip(video_path)
            
            # Масштабируем если нужно
            if target_size:
                clip = self.smart_resize(clip, target_size)
            
            # Сохраняем оптимизированное видео
            clip.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True,
                verbose=False,
                logger=None
            )
            
            clip.close()
            logger.info(f"✓ Видео оптимизировано: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Ошибка оптимизации видео: {e}")
            return video_path
    
    def get_video_info(self, video_path: str) -> dict:
        """
        Получает информацию о видео
        
        Args:
            video_path: Путь к видео
            
        Returns:
            Словарь с информацией
        """
        try:
            clip = VideoFileClip(video_path)
            info = {
                "width": clip.size[0],
                "height": clip.size[1],
                "duration": clip.duration,
                "fps": clip.fps,
                "aspect_ratio": clip.size[0] / clip.size[1],
            }
            clip.close()
            return info
        except Exception as e:
            logger.error(f"Ошибка получения info: {e}")
            return {}

# Глобальный экземпляр
video_processor = VideoProcessor()

__all__ = ["VideoProcessor", "video_processor"]
