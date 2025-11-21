# intelligent_media_search.py
"""
Интеллектуальный поиск медиа с использованием Ollama Phi-3 Mini
Версия: 1.0
"""

import os
import re
import json
import requests
from typing import List, Dict, Optional, Tuple
import subprocess
import time


class IntelligentMediaSearch:
    """Интеллектуальный поиск медиа через LLM с поддержкой Pexels, Pixabay, Unsplash"""
    
    def __init__(self, config: dict):
        self.config = config
        self.ollama_url = config.get("OLLAMA_URL", "http://localhost:11434")
        self.model_name = config.get("OLLAMA_MODEL", "phi3:mini")
        
        # API ключи
        self.pexels_api_key = config.get("PEXELS_API_KEY", "")
        self.pixabay_api_key = config.get("PIXABAY_API_KEY", "")
        self.unsplash_api_key = config.get("UNSPLASH_API_KEY", "")
        
        # Кэш запросов
        self.query_cache = {}
    
    def is_ollama_available(self) -> bool:
        """Проверяет доступность Ollama"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=10)
            return response.status_code == 200
        except:
            return False
    
    def analyze_text_with_llm(self, text: str) -> Dict:
        """
        Анализирует текст через LLM и извлекает ключевые темы и поисковые запросы
        """
        print("🧠 Анализ текста через Phi-3 Mini...")
        
        prompt = f"""
        Проанализируй следующий новостной текст и определи основные темы для поиска визуального контента.
        
        ТЕКСТ:
        {text}
        
        ВАША ЗАДАЧА:
        1. Определи 3-5 основных тем/концептов из текста
        2. Сгенерируй 5-7 конкретных поисковых запросов для поиска видео и фото
        3. Укажи тип контента (природа, технология, наука, бизнес, медицина и т.д.)
        
        Формат ответа JSON:
        {{
            "main_themes": ["тема1", "тема2", "тема3"],
            "content_type": "тип контента",
            "search_queries": [
                {{
                    "query": "конкретный запрос 1",
                    "priority": 1,
                    "type": "video/photo/both"
                }},
                {{
                    "query": "конкретный запрос 2", 
                    "priority": 2,
                    "type": "video/photo/both"
                }}
            ]
        }}
        
        Запросы должны быть на английском для лучшего поиска!
        """
        
        try:
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "top_p": 0.9,
                }
            }
            
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json=payload,
                timeout=120
            )
            
            if response.status_code == 200:
                result = response.json()
                response_text = result.get("response", "").strip()
                
                # Извлекаем JSON из ответа
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    analysis = json.loads(json_match.group())
                    print(f"✓ Анализ завершен: {analysis.get('content_type', 'unknown')}")
                    print(f"  Темы: {', '.join(analysis.get('main_themes', []))}")
                    return analysis
                else:
                    print("⚠️  Не удалось извлечь JSON из ответа LLM")
                    return self._fallback_analysis(text)
            else:
                print(f"❌ Ошибка Ollama API: {response.status_code}")
                return self._fallback_analysis(text)
                
        except Exception as e:
            print(f"❌ Ошибка анализа через LLM: {e}")
            return self._fallback_analysis(text)
    
    def _fallback_analysis(self, text: str) -> Dict:
        """Fallback анализ если LLM недоступен"""
        print("⚠️  Используем fallback анализ...")
        
        # Простая логика извлечения ключевых слов
        words = re.findall(r'\b[a-zA-Zа-яА-Я]{4,}\b', text.lower())
        stop_words = {'ученые', 'которые', 'даже', 'потому', 'человек', 'людей', 'исследование'}
        filtered_words = [w for w in words if w not in stop_words][:5]
        
        return {
            "main_themes": filtered_words,
            "content_type": "general",
            "search_queries": [
                {
                    "query": " ".join(filtered_words[:2]) + " science",
                    "priority": 1,
                    "type": "both"
                },
                {
                    "query": "technology research",
                    "priority": 2, 
                    "type": "both"
                },
                {
                    "query": "medical innovation",
                    "priority": 3,
                    "type": "both"
                }
            ]
        }
    
    def search_media_intelligent(self, text: str, max_results: int = 10) -> List[Dict]:
        """
        Интеллектуальный поиск медиа на основе анализа текста
        """
        print("\n🔍 ИНТЕЛЛЕКТУАЛЬНЫЙ ПОИСК МЕДИА")
        print("=" * 50)
        
        # Анализ текста
        analysis = self.analyze_text_with_llm(text)
        search_queries = analysis.get("search_queries", [])
        
        all_media = []
        
        # Выполняем поиск по каждому запросу
        for search_item in search_queries:
            if len(all_media) >= max_results:
                break
                
            query = search_item["query"]
            content_type = search_item["type"]
            priority = search_item["priority"]
            
            print(f"\n📋 Запрос {priority}: '{query}' ({content_type})")
            
            # Поиск видео
            if content_type in ["video", "both"]:
                videos = self._search_all_video_sources(query, max_results // 2)
                for video in videos:
                    video["search_priority"] = priority
                    video["source_query"] = query
                all_media.extend(videos)
            
            # Поиск фото (если нужно)
            if content_type in ["photo", "both"] and len(all_media) < max_results:
                photos = self._search_all_photo_sources(query, max_results // 3)
                for photo in photos:
                    photo["search_priority"] = priority
                    photo["source_query"] = query
                all_media.extend(photos)
        
        # Сортируем по приоритету и убираем дубликаты
        unique_media = self._remove_duplicates(all_media)
        unique_media.sort(key=lambda x: x.get("search_priority", 999))
        
        print(f"\n✓ Найдено {len(unique_media)} уникальных медиа-файлов")
        return unique_media[:max_results]
    
    def _search_all_video_sources(self, query: str, limit: int = 5) -> List[Dict]:
        """Поиск видео во всех доступных источниках"""
        videos = []
        
        # Pexels
        if self.pexels_api_key:
            pexels_videos = self._search_pexels_videos(query, limit)
            videos.extend(pexels_videos)
        
        # Pixabay
        if self.pixabay_api_key:
            pixabay_videos = self._search_pixabay_videos(query, limit)
            videos.extend(pixabay_videos)
        
        return videos
    
    def _search_all_photo_sources(self, query: str, limit: int = 5) -> List[Dict]:
        """Поиск фото во всех доступных источниках"""
        photos = []
        
        # Unsplash
        if self.unsplash_api_key:
            unsplash_photos = self._search_unsplash_photos(query, limit)
            photos.extend(unsplash_photos)
        
        # Pixabay photos
        if self.pixabay_api_key:
            pixabay_photos = self._search_pixabay_photos(query, limit)
            photos.extend(pixabay_photos)
        
        return photos
    
    def _search_pexels_videos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск видео на Pexels"""
        url = "https://api.pexels.com/videos/search"
        headers = {"Authorization": self.pexels_api_key}
        params = {
            "query": query,
            "per_page": per_page,
            "orientation": "landscape",
            "size": "large",  # Ищем большие видео
            "min_width": 1280,  # Минимальная ширина
            "min_height": 720   # Минимальная высота
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                videos = []
                
                for video in data.get("videos", []):
                    # Выбираем лучшее качество
                    best_file = None
                    best_width = 0

                    for video_file in video.get("video_files", []):
                        width = video_file.get("width", 0)
                        height = video_file.get("height", 0)
                        quality = video_file.get("quality", "")

                        # Отдаем приоритет Full HD (1080p)
                        if width >= 1920 and height >= 1080:
                            best_file = video_file
                            best_width = width
                            break
                        # Затем HD (720p)
                        elif width >= 1280 and height >= 720 and width > best_width:
                            best_file = video_file
                            best_width = width
                        # Или любое HD качество
                        elif quality == "hd" and width > best_width:
                            best_file = video_file
                            best_width = width

                    # Если не нашли HD, берем лучшее доступное (но не меньше 640px)
                    if not best_file and video.get("video_files"):
                        for video_file in video.get("video_files", []):
                            width = video_file.get("width", 0)
                            if width >= 640 and width > best_width:
                                best_file = video_file
                                best_width = width
                    
                    if best_file:
                        videos.append({
                            "type": "video",
                            "source": "pexels",
                            "id": video["id"],
                            "title": f"Pexels Video {video['id']}",
                            "description": video.get("description", ""),
                            "duration": video.get("duration", 0),
                            "url": best_file["link"],
                            "width": best_file.get("width", 0),
                            "height": best_file.get("height", 0),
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
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": self.pixabay_api_key,
            "q": query,
            "per_page": per_page,
            "video_type": "film",
            "orientation": "horizontal"
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                videos = []
                
                for video in data.get("hits", []):
                    # Получаем URL самого большого видео
                    largest_video = video.get("videos", {}).get("large", {})
                    if not largest_video:
                        largest_video = video.get("videos", {}).get("medium", {})
                    
                    if largest_video.get("url"):
                        videos.append({
                            "type": "video",
                            "source": "pixabay",
                            "id": video["id"],
                            "title": video.get("tags", f"Pixabay Video {video['id']}"),
                            "description": f"Video by {video.get('user', 'Unknown')}",
                            "duration": video.get("duration", 0),
                            "url": largest_video["url"],
                            "width": largest_video.get("width", 0),
                            "height": largest_video.get("height", 0),
                            "download_url": largest_video["url"],
                            "provider": "pixabay",
                            "relevance_score": 0.9
                        })
                
                print(f"  ✓ Pixabay: {len(videos)} видео")
                return videos
            else:
                print(f"  ⚠️  Pixabay API: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"  ⚠️  Ошибка Pixabay: {e}")
            return []
    
    def _search_unsplash_photos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск фото на Unsplash"""
        url = "https://api.unsplash.com/search/photos"
        headers = {"Authorization": f"Client-ID {self.unsplash_api_key}"}
        params = {
            "query": query,
            "per_page": per_page,
            "orientation": "landscape"
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                photos = []
                
                for photo in data.get("results", []):
                    photos.append({
                        "type": "photo",
                        "source": "unsplash",
                        "id": photo["id"],
                        "title": photo.get("description", f"Unsplash Photo {photo['id']}"),
                        "description": f"Photo by {photo['user'].get('name', 'Unknown')}",
                        "url": photo["urls"]["regular"],
                        "width": photo["width"],
                        "height": photo["height"],
                        "download_url": photo["urls"]["regular"],
                        "provider": "unsplash",
                        "relevance_score": 0.8
                    })
                
                print(f"  ✓ Unsplash: {len(photos)} фото")
                return photos
            else:
                print(f"  ⚠️  Unsplash API: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"  ⚠️  Ошибка Unsplash: {e}")
            return []
    
    def _search_pixabay_photos(self, query: str, per_page: int = 5) -> List[Dict]:
        """Поиск фото на Pixabay"""
        url = "https://pixabay.com/api/"
        params = {
            "key": self.pixabay_api_key,
            "q": query,
            "per_page": per_page,
            "image_type": "photo",
            "orientation": "horizontal"
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                photos = []
                
                for photo in data.get("hits", []):
                    photos.append({
                        "type": "photo",
                        "source": "pixabay",
                        "id": photo["id"],
                        "title": photo.get("tags", f"Pixabay Photo {photo['id']}"),
                        "description": f"Photo by {photo.get('user', 'Unknown')}",
                        "url": photo["webformatURL"],
                        "width": photo["webformatWidth"],
                        "height": photo["webformatHeight"],
                        "download_url": photo["webformatURL"],
                        "provider": "pixabay",
                        "relevance_score": 0.7
                    })
                
                print(f"  ✓ Pixabay Photos: {len(photos)} фото")
                return photos
            else:
                print(f"  ⚠️  Pixabay Photos API: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"  ⚠️  Ошибка Pixabay Photos: {e}")
            return []
    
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
        output_path = os.path.join(self.config["VIDEO_CACHE_DIR"], filename)
        
        if os.path.exists(output_path):
            return output_path
        
        download_url = media_item.get("download_url") or media_item.get("url")
        if not download_url:
            return None
        
        try:
            print(f"  📥 Скачивание: {media_item['source']} {media_item['type']}...")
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


# ===== ОБНОВЛЕННАЯ КОНФИГУРАЦИЯ =====

def get_updated_config():
    """Возвращает обновленную конфигурацию с интеллектуальным поиском"""
    config = {
        # Ollama настройки
        "OLLAMA_URL": "http://localhost:11434",
        "OLLAMA_MODEL": "phi3:mini",
        
        # API ключи
        "PEXELS_API_KEY": "fSPMcJahTaUpT246hYaKLODqLdGKBUND7yfLqimwkk7NLj6nYpnHoJv2",
        "PIXABAY_API_KEY": "",  # Добавьте свой ключ
        "UNSPLASH_API_KEY": "",  # Добавьте свой ключ
        
        # Настройки интеллектуального поиска
        "INTELLIGENT_SEARCH_ENABLED": True,
        "MAX_SEARCH_RESULTS": 15,
        
        # Остальные настройки из оригинального конфига
        "USE_LOCAL_VIDEOS": True,
        "LOCAL_VIDEOS_DIR": "./local_videos",
        "VIDEO_RESOLUTION": (1280, 720),
        "VIDEO_FPS": 30,
        "CLIP_DURATION": 5,
        "VIDEO_BITRATE": "4000k",
        "VIDEO_PRESET": "fast",
        "TTS_ENGINE": "edge",
        "TTS_VOICE": None,
        "AUDIO_CHECK_PAUSE": True,
        "SUBTITLES_ENABLED": False,
        "SUBTITLES_METHOD": "moviepy",
        "SUBTITLES_STYLE": "typing",
        "SUBTITLES_POSITION": "bottom",
        "SUBTITLES_FONT_SIZE": 32,
        "SUBTITLES_COLOR": "white",
        "SUBTITLES_BG_COLOR": "black",
        "SUBTITLES_BG_OPACITY": 0.5,
        "SUBTITLES_OUTLINE": 2,
        "VIDEO_CACHE_DIR": "./video_cache",
        "OUTPUT_DIR": "./output",
        "AUDIO_DIR": "./audio",
    }
    
    # Создание директорий
    for dir_path in [config["VIDEO_CACHE_DIR"], config["OUTPUT_DIR"], 
                     config["AUDIO_DIR"], config["LOCAL_VIDEOS_DIR"]]:
        os.makedirs(dir_path, exist_ok=True)
    
    return config


# ===== ОБНОВЛЕННЫЕ ФУНКЦИИ ДЛЯ VIDEO_GENERATOR.PY =====

def get_video_clips_intelligent(text: str, num_clips: int) -> List[str]:
    """Получает видеоклипы через интеллектуальный поиск"""
    print("🔍 Интеллектуальный поиск релевантных видео...")
    
    config = get_updated_config()
    
    if not config["INTELLIGENT_SEARCH_ENABLED"]:
        return get_video_clips_fallback(text, num_clips)
    
    # Создаем интеллектуальный поиск
    intelli_search = IntelligentMediaSearch(config)
    
    # Проверяем доступность Ollama
    if not intelli_search.is_ollama_available():
        print("⚠️  Ollama недоступен, используем fallback поиск...")
        return get_video_clips_fallback(text, num_clips)
    
    print("✓ Ollama доступен, начинаем интеллектуальный поиск...")
    
    # Ищем медиа
    media_items = intelli_search.search_media_intelligent(
        text, 
        max_results=config["MAX_SEARCH_RESULTS"]
    )
    
    video_paths = []
    
    # Скачиваем видео
    for i, media_item in enumerate(media_items):
        if len(video_paths) >= num_clips:
            break
            
        if media_item["type"] == "video":
            filename = f"intelli_{media_item['source']}_{media_item['id']}.mp4"
            path = intelli_search.download_media(media_item, filename)
            
            if path:
                video_paths.append(path)
                print(f"  ✓ Добавлено видео {len(video_paths)}/{num_clips}")
    
    # Если не хватает, дополняем через fallback
    if len(video_paths) < num_clips:
        print(f"⚠️  Найдено только {len(video_paths)}/{num_clips} видео")
        print("   Дополняем через fallback...")
        additional_clips = get_video_clips_fallback(text, num_clips - len(video_paths))
        video_paths.extend(additional_clips)
    
    return video_paths[:num_clips]


def get_video_clips_fallback(text: str, num_clips: int) -> List[str]:
    """Fallback метод получения видео (оставлен из оригинального кода)"""
    config = get_updated_config()
    
    if config["USE_LOCAL_VIDEOS"]:
        print("📁 Поиск локальных видео (fallback)...")
        local = get_local_videos(config)
        
        if local:
            print(f"✓ Найдено {len(local)} локальных видео")
            while len(local) < num_clips:
                local.extend(local)
            return local[:num_clips]
    
    print("🔍 Поиск видео на Pexels (fallback)...")
    return get_video_clips_pexels(text, num_clips, config)


def get_local_videos(config: dict) -> List[str]:
    """Получение локальных видео"""
    extensions = ['.mp4', '.mov', '.avi', '.mkv', '.webm']
    videos = []
    
    for ext in extensions:
        videos.extend(Path(config["LOCAL_VIDEOS_DIR"]).glob(f"*{ext}"))
    
    return [str(f) for f in videos]


def get_video_clips_pexels(text: str, num_clips: int, config: dict) -> List[str]:
    """Поиск на Pexels (упрощенная версия)"""
    queries = extract_keywords_from_text(text)
    video_paths = []
    
    for query in queries:
        if len(video_paths) >= num_clips:
            break
        
        videos = search_pexels_videos(query, per_page=2, config=config)
        
        for video in videos:
            if len(video_paths) >= num_clips:
                break
            
            video_files = video.get("video_files", [])
            if not video_files:
                continue
            
            hd_video = None
            best_width = 0
            
            for vf in video_files:
                width = vf.get("width", 0)
                quality = vf.get("quality", "")
                
                if width >= 1920 and width > best_width:
                    hd_video = vf
                    best_width = width
                elif hd_video is None and quality == "hd":
                    hd_video = vf
                    best_width = width
            
            suitable = hd_video if hd_video else video_files[0]
            
            if suitable:
                video_id = video.get("id")
                filename = f"pexels_{query}_{video_id}.mp4"
                path = download_video(suitable["link"], filename, config)
                
                if path:
                    video_paths.append(path)
    
    return video_paths


def search_pexels_videos(query: str, per_page: int, config: dict) -> List[Dict]:
    """Поиск видео на Pexels"""
    url = "https://api.pexels.com/videos/search"
    headers = {"Authorization": config["PEXELS_API_KEY"]}
    params = {
        "query": query,
        "per_page": per_page,
        "orientation": "landscape",
        "size": "large"
    }
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            return response.json().get("videos", [])
        else:
            print(f"⚠️  Pexels API ответил {response.status_code} для '{query}'")
            return []
    except Exception as e:
        print(f"⚠️  Ошибка Pexels: {e}")
        return []


def download_video(url: str, filename: str, config: dict) -> Optional[str]:
    """Скачивание видео"""
    output_path = os.path.join(config["VIDEO_CACHE_DIR"], filename)
    
    if os.path.exists(output_path):
        return output_path
    
    print(f"  📥 Скачивание: {filename}...")
    
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        return output_path
        
    except Exception as e:
        print(f"  ❌ Ошибка скачивания: {e}")
        return None


def extract_keywords_from_text(text: str, max_keywords: int = 5) -> List[str]:
    """Упрощенное извлечение ключевых слов (из оригинального кода)"""
    stop_words = {
        "ученые", "из", "нашли", "которые", "это", "что", "даже", "если", "не",
        "по", "на", "в", "с", "они", "их", "его", "ее", "им", "под", "над", "при",
    }
    
    clean_text = re.sub(r'[^\w\s]', ' ', text.lower())
    words = clean_text.split()
    
    word_freq = {}
    for word in words:
        if (word not in stop_words and 
            len(word) > 3 and 
            not word.isdigit()):
            word_freq[word] = word_freq.get(word, 0) + 1
    
    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    keywords = [word for word, freq in sorted_words[:max_keywords]]
    
    return keywords


# ===== ТЕСТИРОВАНИЕ =====

if __name__ == "__main__":
    # Тестирование интеллектуального поиска
    test_text = """
    Ученые из Пенсильванского университета нашли 13 аномальных генов, которые связаны с ожирением. 
    Пять из них науке раньше даже не снились – это редкие мутации, из-за которых организм 
    буквально склонен накапливать лишний вес.
    """
    
    print("🧪 ТЕСТ ИНТЕЛЛЕКТУАЛЬНОГО ПОИСКА")
    print("=" * 50)
    
    config = get_updated_config()
    intelli_search = IntelligentMediaSearch(config)
    
    # Проверка Ollama
    if intelli_search.is_ollama_available():
        print("✓ Ollama доступен")
        
        # Тестовый анализ
        analysis = intelli_search.analyze_text_with_llm(test_text)
        print(f"Анализ: {json.dumps(analysis, indent=2, ensure_ascii=False)}")
        
        # Тестовый поиск
        media_items = intelli_search.search_media_intelligent(test_text, max_results=5)
        print(f"Найдено медиа: {len(media_items)}")
        
    else:
        print("❌ Ollama недоступен")