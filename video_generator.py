#!/usr/bin/env python3
"""
Генератор новостных видео с модульной архитектурой
Версия: 4.2 (Исправлены субтитры - оба метода)
"""

import os
import re
import sys
import requests
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
import time
import json

# Импорт модулей
from config import config

try:
    from media_sources import ExtendedMediaSources
except ImportError:
    logger.warning("Модуль media_sources.py не найден")
    ExtendedMediaSources = None

try:
    from tts_manager import TTSManager
except ImportError:
    logger.error("Не найден модуль tts_manager.py")
    sys.exit(1)

try:
    from moviepy.editor import (VideoFileClip, AudioFileClip, concatenate_videoclips, 
                                ImageClip, CompositeVideoClip, VideoClip, TextClip)
except ImportError:
    logger.error("Модуль moviepy не установлен")
    sys.exit(1)

from PIL import Image, ImageDraw, ImageFont, ImageFilter
# Добавьте эту строку после существующих импортов:
try:
    from PIL.Image import Resampling
    LANCZOS = Resampling.LANCZOS
except ImportError:
    # Для старых версий Pillow
    from PIL.Image import ANTIALIAS as LANCZOS
import numpy as np

from video_generator_adapter import adapter

def get_video_clips(text: str, num_clips: int) -> List[str]:
    """Получает видеоклипы через новую систему"""
    # Пробуем новую систему
    try:
        clips = adapter.get_video_clips_new(text, num_clips)
        if clips:
            return clips
    except Exception as e:
        logger.error(f"Ошибка новой системы: {e}")

    # Fallback на старый метод
    return get_video_clips_intelligent(text, num_clips)

try:
    from src.processors.video import video_processor
    VIDEO_PROCESSOR_AVAILABLE = True
except ImportError:
    logger.warning("Модуль video_processor не найден, используется базовая обработка")
    VIDEO_PROCESSOR_AVAILABLE = False

try:
    from media_sources import ExtendedMediaSources
except ImportError:
    logger.warning("Модуль media_sources.py не найден")
    ExtendedMediaSources = None

# Логирование
from utils.logger import logger


# ===== ИНТЕЛЛЕКТУАЛЬНЫЙ ПОИСК МЕДИА =====

class IntelligentMediaSearch:
    """Интеллектуальный поиск медиа через LLM"""

    def __init__(self):
        self.ollama_url = config.OLLAMA_URL
        self.model_name = config.OLLAMA_MODEL
        self.pexels_api_key = config.PEXELS_API_KEY
        self.pixabay_api_key = config.PIXABAY_API_KEY
        self.unsplash_api_key = config.UNSPLASH_API_KEY

        # Инициализация расширенных источников
        self.extended_sources = ExtendedMediaSources(config) if ExtendedMediaSources else None

    def is_ollama_available(self) -> bool:
        """Проверяет доступность Ollama"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=10)
            return response.status_code == 200
        except:
            return False

    def analyze_text_with_llm(self, text: str) -> Dict:
        """Анализирует текст через LLM"""
        logger.info("Анализ текста через LLM...")

        prompt = f"""
        Проанализируй текст и создай поисковые запросы для видео.
        Текст: "{text}"

        Верни JSON:
        {{
            "main_themes": ["тема1", "тема2"],
            "search_queries": ["запрос1", "запрос2", "запрос3"]
        }}
        Запросы на английском.
        """

        try:
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3}
            }

            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json=payload,
                timeout=120
            )

            if response.status_code == 200:
                result = response.json()
                response_text = result.get("response", "").strip()

                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    analysis = json.loads(json_match.group())
                    print(f"✓ Анализ завершен")
                    return {
                        "main_themes": analysis.get("main_themes", []),
                        "content_type": "general",
                        "search_queries": [
                            {"query": q, "priority": i + 1, "type": "video"}
                            for i, q in enumerate(analysis.get("search_queries", []))
                        ]
                    }

                return self._fallback_analysis(text)
            else:
                logger.error(f"Ошибка Ollama API: {response.status_code}")
                return self._fallback_analysis(text)

        except Exception as e:
            logger.error(f"Ошибка анализа: {e}")
            return self._fallback_analysis(text)

    def _fallback_analysis(self, text: str) -> Dict:
        """Fallback анализ"""
        logger.warning("Используем fallback анализ...")

        words = re.findall(r'\b[a-zA-Zа-яА-Я]{4,}\b', text.lower())
        stop_words = {'ученые', 'которые', 'даже', 'потому'}
        filtered_words = [w for w in words if w not in stop_words][:3]

        return {
            "main_themes": filtered_words,
            "content_type": "general",
            "search_queries": [
                {"query": f"{' '.join(filtered_words)} science", "priority": 1, "type": "video"},
                {"query": "technology research", "priority": 2, "type": "video"},
            ]
        }

    def search_media_intelligent(self, text: str, max_results: int = 10) -> List[Dict]:
        """Интеллектуальный поиск медиа"""
        print("\n🔍 ИНТЕЛЛЕКТУАЛЬНЫЙ ПОИСК МЕДИА")
        print("=" * 50)

        analysis = self.analyze_text_with_llm(text)
        search_queries = analysis.get("search_queries", [])

        all_media = []

        for search_item in search_queries:
            if len(all_media) >= max_results:
                break

            query = search_item["query"]
            print(f"\n📋 Запрос: '{query}'")

            videos = self._search_all_video_sources(query, max_results // 2)
            for video in videos:
                video["search_priority"] = search_item["priority"]
                video["source_query"] = query

            all_media.extend(videos)

        unique_media = self._remove_duplicates(all_media)
        unique_media.sort(key=lambda x: x.get("search_priority", 999))

        print(f"\n✓ Найдено {len(unique_media)} уникальных медиа-файлов")
        return unique_media[:max_results]

    def _search_all_video_sources(self, query: str, limit: int = 5) -> List[Dict]:
        """Поиск видео во всех доступных источниках"""
        videos = []

        # 1. Pexels (если есть ключ)
        if self.pexels_api_key:
            pexels_videos = self._search_pexels_videos(query, limit)
            videos.extend(pexels_videos)
            if pexels_videos:
                logger.debug(f"Pexels: найдено {len(pexels_videos)} видео")
        
        # 2. Pixabay (если есть ключ)
        if self.pixabay_api_key:
            pixabay_videos = self._search_pixabay_videos(query, limit)
            videos.extend(pixabay_videos)
            if pixabay_videos:
                logger.debug(f"Pixabay: найдено {len(pixabay_videos)} видео")

        # 3. Расширенные источники (Coverr и др.)
        if (self.extended_sources and config.EXTENDED_SOURCES_ENABLED):
            extended_videos = self.extended_sources.search_all_extended_videos(query, limit)
            videos.extend(extended_videos)
            if extended_videos:
                logger.debug(f"Расширенные источники: найдено {len(extended_videos)} видео")

        return videos

    def _search_pexels_videos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск видео на Pexels"""
        url = "https://api.pexels.com/videos/search"
        headers = {"Authorization": self.pexels_api_key}
        params = {
            "query": query,
            "per_page": per_page,
            "orientation": "landscape"
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                videos = []

                for video in data.get("videos", []):
                    best_file = None
                    for vf in video.get("video_files", []):
                        if vf.get("quality") == "hd" and vf.get("width", 0) >= 1280:
                            best_file = vf
                            break

                    if not best_file and video.get("video_files"):
                        best_file = video["video_files"][0]

                    if best_file:
                        videos.append({
                            "type": "video",
                            "source": "pexels",
                            "id": video["id"],
                            "title": f"Pexels Video {video['id']}",
                            "url": best_file["link"],
                            "download_url": best_file["link"],
                            "provider": "pexels",
                            "relevance_score": 1.0
                        })

                print(f"  ✓ Pexels: {len(videos)} видео")
                return videos
            else:
                print(f"  ⚠️  Pexels API: {response.status_code}")
                return []

        except Exception as e:
            print(f"  ⚠️  Ошибка Pexels: {e}")
            return []


    def _search_pixabay_videos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск видео на Pixabay"""
        from utils.api_helpers import api_retry
        
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": self.pixabay_api_key,
            "q": query,
            "per_page": per_page,
            "video_type": "all",
            "orientation": "horizontal"
        }
        
        @api_retry(max_attempts=2)
        def fetch():
            import requests
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        
        try:
            data = fetch()
            videos = []
            
            for video in data.get("hits", []):
                # Получаем URL самого большого видео
                video_files = video.get("videos", {})
                
                # Приоритет: large > medium > small
                video_url = None
                width = 0
                height = 0
                
                for quality in ["large", "medium", "small"]:
                    if quality in video_files:
                        video_url = video_files[quality]["url"]
                        width = video_files[quality].get("width", 0)
                        height = video_files[quality].get("height", 0)
                        break
                
                if video_url:
                    videos.append({
                        "type": "video",
                        "source": "pixabay",
                        "id": video["id"],
                        "title": video.get("tags", f"Pixabay Video {video['id']}"),
                        "description": f"By {video.get('user', 'Unknown')}",
                        "duration": video.get("duration", 0),
                        "url": video_url,
                        "width": width,
                        "height": height,
                        "download_url": video_url,
                        "provider": "pixabay",
                        "relevance_score": 0.9
                    })
            
            logger.info(f"  ✓ Pixabay: {len(videos)} видео")
            return videos
            
        except Exception as e:
            logger.warning(f"  ⚠️  Pixabay ошибка: {e}")
            return []

    def _remove_duplicates(self, media_list: List[Dict]) -> List[Dict]:
        """Удаляет дубликаты"""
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
        output_path = os.path.join(config.VIDEO_CACHE_DIR, filename)

        if os.path.exists(output_path):
            return output_path

        download_url = media_item.get("download_url") or media_item.get("url")
        if not download_url:
            return None

        try:
            print(f"  📥 Скачивание: {media_item['source']}...")
            response = requests.get(download_url, stream=True, timeout=30)

            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                print(f"  ✓ Скачан: {os.path.basename(output_path)}")
                return output_path
            else:
                print(f"  ❌ Ошибка скачивания: {response.status_code}")
                return None

        except Exception as e:
            print(f"  ❌ Ошибка скачивания: {e}")
            return None

# ===== ФУНКЦИИ СУБТИТРОВ (MOVIEPY) =====

def split_text_into_chunks(text: str, max_chars: int = 60) -> List[str]:
    """Разбивает текст на части для субтитров"""
    sentences = re.split(r'[.!?]\s+', text)
    chunks = []
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        if len(sentence) <= max_chars:
            chunks.append(sentence)
        else:
            words = sentence.split()
            current_chunk = ""
            
            for word in words:
                if len(current_chunk) + len(word) + 1 <= max_chars:
                    current_chunk += word + " "
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = word + " "
            
            if current_chunk:
                chunks.append(current_chunk.strip())
    
    return chunks

def get_font(size: int):
    """Получает шрифт, пробуя разные варианты"""
    font_paths = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/verdana.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size)
            except:
                continue
    
    return ImageFont.load_default()

def create_text_image(text: str, video_size: tuple, font_size: int = 48) -> np.ndarray:
    """Создает изображение с текстом используя PIL"""
    
    img_width = video_size[0]
    img_height = 150
    
    img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    try:
        font = get_font(font_size)
    except:
        font = ImageFont.load_default()
    
    if config.SUBTITLES_BG_OPACITY > 0:
        bg_alpha = int(config.SUBTITLES_BG_OPACITY * 255)
        bg_color = (0, 0, 0, bg_alpha)
        draw.rectangle([(0, 0), (img_width, img_height)], fill=bg_color)
    
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
    except:
        text_width, text_height = draw.textsize(text, font=font)
    
    text_x = (img_width - text_width) // 2
    text_y = (img_height - text_height) // 2
    
    outline_range = config.SUBTITLES_OUTLINE
    for adj_x in range(-outline_range, outline_range + 1):
        for adj_y in range(-outline_range, outline_range + 1):
            draw.text((text_x + adj_x, text_y + adj_y), text, font=font, fill=(0, 0, 0, 255))
    
    text_color = config.SUBTITLES_COLOR
    color_map = {
        "white": (255, 255, 255, 255),
        "black": (0, 0, 0, 255),
        "red": (255, 0, 0, 255),
        "green": (0, 255, 0, 255),
        "blue": (0, 0, 255, 255),
        "yellow": (255, 255, 0, 255),
    }
    rgb_color = color_map.get(text_color, (255, 255, 255, 255))
    draw.text((text_x, text_y), text, font=font, fill=rgb_color)
    
    bg = Image.new('RGB', (img_width, img_height), (0, 0, 0))
    bg.paste(img, (0, 0), img)
    
    return np.array(bg)

def create_typing_effect_clip(text: str, duration: float, video_size: tuple, 
                               start_time: float = 0):
    """Создает клип с эффектом печатания"""
    
    def make_frame(t):
        progress = min(t / duration, 1.0)
        visible_chars = int(len(text) * progress)
        visible_text = text[:visible_chars]
        
        if visible_text:
            return create_text_image(visible_text, video_size, config.SUBTITLES_FONT_SIZE)
        else:
            return np.zeros((150, video_size[0], 3), dtype=np.uint8)
    
    # ИСПРАВЛЕНО: Используем VideoClip вместо VideoFileClip
    clip = VideoClip(make_frame, duration=duration)
    clip = clip.set_start(start_time)
    
    if config.SUBTITLES_POSITION == "bottom":
        position = ('center', video_size[1] - 150)
    elif config.SUBTITLES_POSITION == "top":
        position = ('center', 0)
    else:
        position = ('center', 'center')
    
    clip = clip.set_position(position)
    
    return clip

def create_static_subtitle_clip(text: str, duration: float, video_size: tuple, 
                                start_time: float = 0):
    """Создает статичный клип субтитров"""
    
    img_array = create_text_image(text, video_size, config.SUBTITLES_FONT_SIZE)
    
    # ИСПРАВЛЕНО: Используем set_duration вместо передачи в конструктор
    clip = ImageClip(img_array).set_duration(duration)
    clip = clip.set_start(start_time)
    
    if config.SUBTITLES_POSITION == "bottom":
        position = ('center', video_size[1] - 150)
    elif config.SUBTITLES_POSITION == "top":
        position = ('center', 0)
    else:
        position = ('center', 'center')
    
    clip = clip.set_position(position)
    
    return clip

def add_subtitles_moviepy(video_clip: VideoFileClip, text: str, 
                          audio_duration: float) -> CompositeVideoClip:
    """Добавляет субтитры к видео через MoviePy (с эффектом печати)"""
    
    print("\n📝 Добавление субтитров через MoviePy...")
    
    chunks = split_text_into_chunks(text, max_chars=60)
    
    if not chunks:
        print("  ⚠️  Нет текста для субтитров")
        return video_clip
    
    print(f"  Создано {len(chunks)} субтитров")
    
    chunk_duration = audio_duration / len(chunks)
    subtitle_clips = []
    
    for i, chunk in enumerate(chunks):
        start_time = i * chunk_duration
        
        try:
            if config.SUBTITLES_STYLE == "typing":
                clip = create_typing_effect_clip(
                    chunk,
                    chunk_duration,
                    video_clip.size,
                    start_time
                )
            else:
                clip = create_static_subtitle_clip(
                    chunk,
                    chunk_duration,
                    video_clip.size,
                    start_time
                )
            
            subtitle_clips.append(clip)
            print(f"    ✓ Субтитр {i+1}: '{chunk}'")
            
        except Exception as e:
            print(f"    ⚠️  Ошибка создания субтитра {i+1}: {e}")
            continue
    
    if not subtitle_clips:
        print("  ⚠️  Не удалось создать субтитры")
        return video_clip
    
    try:
        final_video = CompositeVideoClip([video_clip] + subtitle_clips)
        print(f"  ✓ Субтитры добавлены ({len(subtitle_clips)} элементов)")
        return final_video
    except Exception as e:
        print(f"  ⚠️  Ошибка композитинга: {e}")
        return video_clip

# ===== ФУНКЦИИ СУБТИТРОВ (FFMPEG) =====

def format_srt_time(seconds: float) -> str:
    """Форматирует время в формат SRT (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def create_srt_file(text: str, audio_duration: float, output_path: str) -> str:
    """Создает SRT файл с субтитрами"""
    
    chunks = split_text_into_chunks(text, max_chars=60)
    
    if not chunks:
        return None
    
    chunk_duration = audio_duration / len(chunks)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, chunk in enumerate(chunks):
            start_time = i * chunk_duration
            end_time = start_time + chunk_duration
            
            f.write(f"{i + 1}\n")
            f.write(f"{format_srt_time(start_time)} --> {format_srt_time(end_time)}\n")
            f.write(f"{chunk}\n\n")
    
    return output_path

def add_subtitles_ffmpeg(video_path: str, text: str, audio_duration: float, 
                        output_path: str) -> str:
    """Добавляет субтитры через FFmpeg (простой метод)"""
    
    print("\n📝 Добавление субтитров через FFmpeg...")
    
    # Создаем SRT файл
    srt_path = os.path.join(config.OUTPUT_DIR, "temp_subtitles.srt")
    create_srt_file(text, audio_duration, srt_path)
    
    if not os.path.exists(srt_path):
        print("  ⚠️  Не удалось создать SRT файл")
        return video_path
    
    print(f"  ✓ Создан SRT файл: {srt_path}")
    
    # Применяем субтитры через FFmpeg
    try:
        # Определяем стиль субтитров
        font_size = config.SUBTITLES_FONT_SIZE
        font_color = config.SUBTITLES_COLOR.upper()
        bg_opacity = hex(int(config.SUBTITLES_BG_OPACITY * 255))[2:].upper()
        
        # Позиция субтитров
        if config.SUBTITLES_POSITION == "bottom":
            alignment = "2"  # внизу по центру
        elif config.SUBTITLES_POSITION == "top":
            alignment = "6"  # вверху по центру
        else:
            alignment = "5"  # в центре
        
        # Формируем команду FFmpeg
        subtitle_style = (
            f"FontSize={font_size},"
            f"PrimaryColour=&H{font_color},"
            f"OutlineColour=&H000000,"
            f"BackColour=&H{bg_opacity}000000,"
            f"Outline={config.SUBTITLES_OUTLINE},"
            f"Alignment={alignment}"
        )
        
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vf', f"subtitles={srt_path}:force_style='{subtitle_style}'",
            '-c:a', 'copy',
            '-y',
            output_path
        ]
        
        print("  🎬 Рендеринг видео с субтитрами...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print(f"  ✓ Субтитры добавлены")
            # Удаляем временный SRT файл
            try:
                os.remove(srt_path)
            except:
                pass
            return output_path
        else:
            print(f"  ⚠️  Ошибка FFmpeg: {result.stderr}")
            return video_path
            
    except Exception as e:
        print(f"  ⚠️  Ошибка добавления субтитров: {e}")
        return video_path

# ===== ОСНОВНЫЕ ФУНКЦИИ =====

def get_video_clips_intelligent(text: str, num_clips: int) -> List[str]:
    """Получает видеоклипы через интеллектуальный поиск"""
    print("🔍 Интеллектуальный поиск видео...")
    
    if not config.INTELLIGENT_SEARCH_ENABLED:
        return get_video_clips_fallback(text, num_clips)
    
    intelli_search = IntelligentMediaSearch()
    
    if not intelli_search.is_ollama_available():
        logger.warning("Ollama недоступен, используем fallback...")
        return get_video_clips_fallback(text, num_clips)
    
    media_items = intelli_search.search_media_intelligent(text, config.MAX_SEARCH_RESULTS)
    
    video_paths = []
    
    for i, media_item in enumerate(media_items):
        if len(video_paths) >= num_clips:
            break
            
        if media_item["type"] == "video":
            filename = f"intelli_{media_item['source']}_{media_item['id']}.mp4"
            path = intelli_search.download_media(media_item, filename)
            
            if path:
                video_paths.append(path)
                print(f"  ✓ Добавлено видео {len(video_paths)}/{num_clips}")
    
    if len(video_paths) < num_clips:
        logger.warning(f"Найдено только {len(video_paths)}/{num_clips} видео")
        additional_clips = get_video_clips_fallback(text, num_clips - len(video_paths))
        video_paths.extend(additional_clips)
    
    return video_paths[:num_clips]

def get_video_clips_fallback(text: str, num_clips: int) -> List[str]:
    """Fallback метод получения видео"""
    
    if config.USE_LOCAL_VIDEOS:
        print("📁 Поиск локальных видео...")
        local = get_local_videos()
        
        if local:
            print(f"✓ Найдено {len(local)} локальных видео")
            while len(local) < num_clips:
                local.extend(local)
            return local[:num_clips]
    
    return []

def get_local_videos() -> List[str]:
    """Получение локальных видео"""
    extensions = ['.mp4', '.mov', '.avi', '.mkv', '.webm']
    videos = []
    
    for ext in extensions:
        videos.extend(Path(config.LOCAL_VIDEOS_DIR).glob(f"*{ext}"))
    
    return [str(f) for f in videos]

def get_video_clips(text: str, num_clips: int) -> List[str]:
    """Главная функция получения видеоклипов"""
    return get_video_clips_intelligent(text, num_clips)


def create_video_moviepy(audio_path: str, video_clips_paths: List[str],
                         output_filename: str, original_text: str = "") -> str:
    """Создание финального видео с поддержкой субтитров"""

    output_path = os.path.join(config.OUTPUT_DIR, output_filename)

    print(f"\n🎬 Загрузка аудио...")
    audio = AudioFileClip(audio_path)
    audio_duration = audio.duration
    print(f"Длительность аудио: {audio_duration:.1f} сек")

    print(f"\n🎬 Обработка {len(video_clips_paths)} видео...")
    video_clips = []

    for i, video_path in enumerate(video_clips_paths):
        try:
            print(f"  [{i + 1}/{len(video_clips_paths)}] {os.path.basename(video_path)}")

            # === ИСПРАВЛЕННЫЙ БЛОК: ВАЛИДАЦИЯ И ОБРАБОТКА ВИДЕО ===

            # 1. Валидация видео (если доступен video_processor)
            if VIDEO_PROCESSOR_AVAILABLE:
                if not video_processor.validate_video(video_path):
                    logger.warning(f"  ⚠️ Видео не прошло валидацию: {os.path.basename(video_path)}")
                    continue

            # 2. Загрузка видео
            clip = VideoFileClip(video_path)
            original_width, original_height = clip.size
            target_width, target_height = config.VIDEO_RESOLUTION

            print(f"    📐 Исходное разрешение: {original_width}x{original_height}")
            print(f"    🎯 Целевое разрешение: {target_width}x{target_height}")

            # 3. Проверка качества видео
            if original_width < 640 or original_height < 360:
                print(f"    ⚠️  НИЗКОЕ КАЧЕСТВО! Пропускаем видео...")
                clip.close()
                continue

            # 4. Умное масштабирование (если доступен video_processor)
            if VIDEO_PROCESSOR_AVAILABLE:
                try:
                    clip = video_processor.smart_resize(clip, config.VIDEO_RESOLUTION)
                    print(f"    ✅ Умное масштабирование применено")
                except Exception as resize_error:
                    print(f"    ⚠️  Ошибка умного масштабирования: {resize_error}")
                    # Fallback на базовое масштабирование
                    try:
                        clip = clip.resize(newsize=config.VIDEO_RESOLUTION)
                        print(f"    ✅ Базовое масштабирование применено")
                    except Exception as basic_error:
                        print(f"    ❌ Базовое масштабирование не сработало: {basic_error}")
                        print(f"    ⚠️  Используем оригинальный размер")
            else:
                # Базовое масштабирование если video_processor недоступен
                try:
                    clip = clip.resize(newsize=config.VIDEO_RESOLUTION)
                    print(f"    ✅ Базовое масштабирование применено")
                except Exception as basic_error:
                    print(f"    ❌ Масштабирование не сработало: {basic_error}")
                    print(f"    ⚠️  Используем оригинальный размер")

            # 5. Обрезка и установка FPS
            clip_duration = min(config.CLIP_DURATION, clip.duration)
            clip = clip.subclip(0, clip_duration).set_fps(config.VIDEO_FPS)

            video_clips.append(clip)
            print(f"    ✅ Успешно обработан")

        except Exception as e:
            print(f"    ❌ Ошибка обработки: {e}")
            continue

    if not video_clips:
        raise Exception("Не удалось загрузить ни одного видео")

    print(f"\n✓ Успешно обработано {len(video_clips)} клипов")

    # ... остальная часть функции без изменений
    print(f"\n🎬 Сборка финального видео...")

    final_clips = []
    total_duration = 0
    idx = 0

    while total_duration < audio_duration:
        clip = video_clips[idx % len(video_clips)]
        final_clips.append(clip)
        total_duration += clip.duration
        idx += 1

    base_video = concatenate_videoclips(final_clips, method="compose")
    base_video = base_video.subclip(0, audio_duration)
    base_video = base_video.set_audio(audio)

    # Добавляем субтитры если включены
    if config.SUBTITLES_ENABLED and original_text:
        
        # Проверяем метод добавления субтитров
        if config.SUBTITLES_METHOD == "moviepy":
            # MoviePy метод - с эффектом печати
            try:
                final_video = add_subtitles_moviepy(base_video, original_text, audio_duration)
            except Exception as e:
                logger.warning(f"Ошибка добавления субтитров MoviePy: {e}")
                print(f"   Продолжаем без субтитров...")
                final_video = base_video
        
        elif config.SUBTITLES_METHOD == "ffmpeg":
            # FFmpeg метод - простые субтитры, добавим после рендеринга
            final_video = base_video
        
        else:
            logger.warning(f"Неизвестный метод субтитров: {config.SUBTITLES_METHOD}")
            final_video = base_video
    else:
        final_video = base_video
        if config.SUBTITLES_ENABLED and not original_text:
            logger.warning(f"Субтитры включены, но текст не предоставлен")

    print(f"\n🎬 Рендеринг финального видео...")
    print(f"Это может занять несколько минут...")

    # Создаем временный файл если используем FFmpeg субтитры
    if config.SUBTITLES_ENABLED and original_text and config.SUBTITLES_METHOD == "ffmpeg":
        temp_output = os.path.join(config.OUTPUT_DIR, "temp_" + output_filename)
    else:
        temp_output = output_path

    final_video.write_videofile(
        temp_output,
        fps=config.VIDEO_FPS,
        codec='libx264',
        audio_codec='aac',
        bitrate=config.VIDEO_BITRATE,
        temp_audiofile='temp-audio.m4a',
        remove_temp=True,
        threads=4,
        preset=config.VIDEO_PRESET,
        verbose=False,
        logger=None
    )

    final_video.close()
    audio.close()
    for clip in video_clips:
        clip.close()

    # Если используем FFmpeg субтитры - добавляем их сейчас
    if config.SUBTITLES_ENABLED and original_text and config.SUBTITLES_METHOD == "ffmpeg":
        final_output = add_subtitles_ffmpeg(temp_output, original_text, audio_duration, output_path)
        
        # Удаляем временный файл если субтитры успешно добавлены
        if final_output == output_path and os.path.exists(temp_output):
            try:
                os.remove(temp_output)
            except:
                pass
        
        return final_output
    
    return temp_output

def generate_news_video(text: str, output_name: str = "news_video.mp4"):
    """Главная функция генерации видео"""
    
    print("\n" + "=" * 70)
    print("🎬 ГЕНЕРАТОР НОВОСТНЫХ ВИДЕО v4.2 (Исправлены субтитры)")
    print("=" * 70)
    
    # Показываем статус системы
    show_system_status()
    
    start_time = time.time()
    
    try:
        # Генерация аудио
        print("\n" + "="*60)
        print("[1/4] 🎙️  ГЕНЕРАЦИЯ ОЗВУЧКИ")
        print("="*60)
        
        tts_manager = TTSManager(config)
        engine, voice = tts_manager.select_engine_and_voice_interactive()
        
        audio_approved = False
        audio_path = None
        
        while not audio_approved:
            audio_path = tts_manager.generate_audio(text, engine, voice)
            audio_approved = tts_manager.check_audio_quality(audio_path)
            
            if not audio_approved:
                engine, voice = tts_manager.select_engine_and_voice_interactive()
        
        audio_clip = AudioFileClip(audio_path)
        duration = audio_clip.duration
        audio_clip.close()
        
        print(f"\n✓ Аудио готово ({duration:.1f} сек)")
        
        # Получение видео
        print("\n" + "="*60)
        print("[2/4] 🎥 ПОЛУЧЕНИЕ ВИДЕОКЛИПОВ")
        print("="*60)
        
        num_clips = max(4, int(duration / config.CLIP_DURATION) + 1)
        print(f"Требуется ~{num_clips} клипов для {duration:.1f} сек аудио")
        
        video_clips = get_video_clips(text, num_clips)
        
        if not video_clips:
            raise Exception("Не удалось получить видеоклипы")
        
        print(f"✓ Получено {len(video_clips)} видеоклипов")
        
        # Создание видео
        print("\n" + "="*60)
        print("[3/4] 🎬 СОЗДАНИЕ ФИНАЛЬНОГО ВИДЕО")
        print("="*60)

        result_path = create_video_moviepy(audio_path, video_clips, output_name, text)
        
        # Завершение
        elapsed = time.time() - start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        
        print("\n" + "=" * 70)
        print("✅ ВИДЕО УСПЕШНО СОЗДАНО!")
        print("=" * 70)
        print(f"⏱️  Время выполнения: {minutes}:{seconds:02d}")
        print(f"📁 Файл: {os.path.abspath(result_path)}")
        print(f"📊 Размер: {os.path.getsize(result_path) / 1024 / 1024:.1f} MB")
        
        # Показываем информацию о субтитрах
        if config.SUBTITLES_ENABLED:
            print(f"📝 Субтитры: Включены (метод: {config.SUBTITLES_METHOD})")
        else:
            print(f"📝 Субтитры: Отключены")
        
        print("=" * 70)
        
        return result_path
        
    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        raise

def show_system_status():
    """Показывает статус системы"""
    print("\n📊 СТАТУС СИСТЕМЫ:")
    print("-" * 40)

    # API ключи
    api_status = config.get_api_keys_status()
    print("🔑 API ключи:")
    for service, available in api_status.items():
        status = "✅" if available else "❌"
        print(f"  {status} {service}")

    # Источники поиска
    search_status = config.get_search_sources_status()
    print("\n🔍 Источники поиска:")
    for source, enabled in search_status.items():
        status = "✅" if enabled else "❌"
        print(f"  {status} {source}")

    # Субтитры
    print(f"\n📝 Субтитры:")
    subtitles_status = "✅ Включены" if config.SUBTITLES_ENABLED else "❌ Выключены"
    print(f"  {subtitles_status}")
    if config.SUBTITLES_ENABLED:
        print(f"  Метод: {config.SUBTITLES_METHOD}")
        if config.SUBTITLES_METHOD == "moviepy":
            print(f"  Стиль: {config.SUBTITLES_STYLE}")
        print(f"  Позиция: {config.SUBTITLES_POSITION}")
        print(f"  Размер шрифта: {config.SUBTITLES_FONT_SIZE}")
        print(f"  Цвет: {config.SUBTITLES_COLOR}")

    # FFmpeg
    if check_ffmpeg():
        print("\n✅ FFmpeg доступен")
    else:
        print("\n⚠️  FFmpeg не найден")

def check_ffmpeg():
    """Проверка FFmpeg"""
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=5)
        return result.returncode == 0
    except:
        return False

# ===== ТОЧКА ВХОДА =====

if __name__ == "__main__":
    sample_text = """
    Ночью в Японии, в городе Оита произошел масштабный пожар, который распространился на жилой район и близлежащую лесопарковую зону. На утро в огне оказались более 170 зданий. Пожар тушат уже более 12 часов, но ликвидировать его не удается.

Люди говорят, что все было уничтожено моментально: дома горели один за другим, а искры разносились ветром все дальше.
    """
    
    try:
        generate_news_video(sample_text.strip(), "test_video.mp4")
    except Exception as e:
        print(f"\n❌ Не удалось создать видео: {e}")
        sys.exit(1)