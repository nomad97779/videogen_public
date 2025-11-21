"""
Менеджер TTS с поддержкой multiple движков и голосов
Версия: 2.1 (совместимость с объектом конфига)
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import tempfile
import shutil
import subprocess
from utils.logger import logger

try:
    from moviepy.audio.io.AudioFileClip import AudioFileClip
except ImportError:
    try:
        from moviepy.editor import AudioFileClip
    except ImportError:
        pass


class TTSEngine:
    """Базовый класс для TTS движков"""
    
    def __init__(self, config):
        self.config = config
        # Поддержка как словаря, так и объекта конфига
        if hasattr(config, 'AUDIO_DIR'):
            self.output_dir = config.AUDIO_DIR
        else:
            self.output_dir = config["AUDIO_DIR"]
        
    def get_available_voices(self) -> List[Tuple[str, str]]:
        """Получить список доступных голосов (id, название)"""
        raise NotImplementedError
    
    def generate(self, text: str, voice_id: str = None) -> str:
        """Генерация аудио. Возвращает путь к файлу."""
        raise NotImplementedError
    
    def is_available(self) -> bool:
        """Проверка доступности движка"""
        raise NotImplementedError


class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge TTS с выбором голосов"""
    
    def is_available(self) -> bool:
        try:
            import edge_tts
            return True
        except ImportError:
            return False
    
    def get_available_voices(self) -> List[Tuple[str, str]]:
        """Получить список доступных русских голосов"""
        return [
            ("ru-RU-SvetlanaNeural", "Светлана (женский)"),
            ("ru-RU-DariyaNeural", "Дарья (женский)"),
            ("ru-RU-RUS-ANNeural", "Анна (женский)"),
            ("ru-RU-RUS-DariyaNeural", "Дарья 2 (женский)"),
            ("ru-RU-RUS-SvetlanaNeural", "Светлана 2 (женский)"),
            ("ru-RU-DmitryNeural", "Дмитрий (мужской)"),
        ]
    
    def generate(self, text: str, voice_id: str = None) -> str:
        import asyncio
        import edge_tts
        
        if voice_id is None:
            voice_id = "ru-RU-SvetlanaNeural"
        
        # Создаем уникальное имя файла на основе голоса
        voice_slug = voice_id.split('-')[-1].lower()
        mp3_path = os.path.join(self.output_dir, f"audio_edge_{voice_slug}.mp3")
        wav_path = os.path.join(self.output_dir, f"audio_edge_{voice_slug}.wav")
        
        print(f"🎙️  Генерация через Microsoft Edge TTS...")
        print(f"  Голос: {voice_id}")
        
        async def generate_async():
            communicate = edge_tts.Communicate(text, voice_id)
            await communicate.save(mp3_path)
        
        try:
            # Генерация MP3
            asyncio.run(generate_async())
            print(f"  ✓ MP3 создан: {os.path.basename(mp3_path)}")
            
            # Конвертация в WAV
            result_path = self._convert_to_wav(mp3_path, wav_path)
            
            # Удаляем MP3 если создали WAV
            if result_path == wav_path and os.path.exists(mp3_path):
                try:
                    os.remove(mp3_path)
                except:
                    pass
            
            print(f"✓ Аудио готово: {os.path.basename(result_path)}")
            return result_path
            
        except Exception as e:
            raise Exception(f"Ошибка Edge TTS: {e}")
    
    def _convert_to_wav(self, input_path: str, output_path: str) -> str:
        """Конвертация в WAV через FFmpeg"""
        try:
            cmd = [
                'ffmpeg', '-i', input_path,
                '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '2', '-y',
                output_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return output_path if result.returncode == 0 else input_path
        except:
            return input_path


class SileroEngine(TTSEngine):
    """Silero TTS - оффлайн нейросетевой TTS"""
    
    def is_available(self) -> bool:
        try:
            import torch
            import soundfile
            return True
        except ImportError:
            return False
    
    def get_available_voices(self) -> List[Tuple[str, str]]:
        """Получить список доступных русских голосов"""
        return [
            ("aidar", "Айдар (мужской)"),
            ("baya", "Бая (женский)"),
            ("kseniya", "Ксения (женский)"),
            ("xenia", "Ксения 2 (женский)"),
            ("eugene", "Евгений (мужской)"),
        ]
    
    def generate(self, text: str, voice_id: str = None) -> str:
        import torch
        import soundfile as sf
        
        if voice_id is None:
            voice_id = "aidar"
        
        output_path = os.path.join(self.output_dir, f"audio_silero_{voice_id}.wav")
        print("🎙️  Генерация через Silero TTS...")
        print(f"  Голос: {voice_id}")
        
        try:
            device = torch.device('cpu')
            torch.set_num_threads(4)
            
            # Загрузка модели
            print("  Загрузка модели Silero...")
            model, _ = torch.hub.load(
                repo_or_dir='snakers4/silero-models',
                model='silero_tts',
                language='ru',
                speaker='ru_v3'
            )
            model.to(device)
            
            # Генерация
            print(f"  Синтез речи...")
            audio = model.apply_tts(
                text=text,
                speaker=voice_id,
                sample_rate=48000,
                put_accent=True,
                put_yo=True
            )
            
            # Сохранение
            sf.write(output_path, audio, 48000)
            
            logger.info(f"Аудио создано: {os.path.basename(output_path)}")
            return output_path
            
        except Exception as e:
            raise Exception(f"Ошибка Silero TTS: {e}")


class PiperTTSEngine(TTSEngine):
    """Piper TTS - использует бинарный файл"""
    
    def is_available(self) -> bool:
        """Проверяет доступность бинарного Piper"""
        piper_paths = [
            "piper/piper.exe",  # Windows
            "piper/piper",      # Linux/Mac
            "./piper.exe",      # В корне проекта
            "./piper"           # В корне проекта
        ]
        
        for path in piper_paths:
            if os.path.exists(path):
                return True
        return False
    
    def get_available_voices(self) -> List[Tuple[str, str]]:
        """Получить список доступных русских голосов"""
        return [
            ("irina", "Ирина (женский)"),
            ("dmitry", "Дмитрий (мужской)"), 
            ("ruslan", "Руслан (мужской)"),
        ]
    
    def generate(self, text: str, voice_id: str = None) -> str:
        if voice_id is None:
            voice_id = "irina"
        
        output_path = os.path.join(self.output_dir, f"audio_piper_{voice_id}.wav")
        print("🎙️  Генерация через Piper TTS (бинарный)...")
        print(f"  Голос: {voice_id}")
        
        try:
            # Пути к бинарнику Piper
            piper_paths = [
                "piper/piper.exe",
                "piper/piper", 
                "./piper.exe",
                "./piper"
            ]
            
            piper_binary = None
            for path in piper_paths:
                if os.path.exists(path):
                    piper_binary = path
                    break
            
            if not piper_binary:
                raise Exception("Бинарный файл Piper не найден. Убедитесь, что piper.exe в корне проекта")
            
            # Пути к моделям голосов
            voice_models = {
                "irina": "C:/Users/rinerte.CBZEYA/videogenerator/piper/ru_RU/irina/ru_RU-irina-medium.onnx",
                "dmitry": "https://github.com/rhasspy/piper/releases/download/2024.10.01-2/ru_RU-dmitry-medium.onnx",
                "ruslan": "https://github.com/rhasspy/piper/releases/download/2024.10.01-2/ru_RU-ruslan-medium.onnx",
            }
            
            model_filename = f"ru_RU-{voice_id}-medium.onnx"
            model_path = os.path.join("piper", "models", model_filename)
            
            # Скачиваем модель если её нет
            if not os.path.exists(model_path):
                print(f"  📥 Скачивание модели {voice_id}...")
                os.makedirs(os.path.dirname(model_path), exist_ok=True)
                
                import urllib.request
                model_url = voice_models.get(voice_id)
                if model_url:
                    try:
                        urllib.request.urlretrieve(model_url, model_path)
                        print(f"  ✓ Модель скачана: {model_filename}")
                    except Exception as e:
                        raise Exception(f"Не удалось скачать модель: {e}")
                else:
                    raise Exception(f"Модель для голоса '{voice_id}' не найдена")
            
            # Команда для генерации аудио
            cmd = [
                piper_binary,
                "--model", model_path,
                "--output_file", output_path
            ]
            
            print(f"  Запуск Piper...")
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Передаем текст в Piper
            stdout, stderr = process.communicate(input=text)
            
            if process.returncode != 0:
                raise Exception(f"Ошибка Piper: {stderr}")
            
            # Проверяем что файл создан и не пустой
            if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
                raise Exception("Piper не создал аудиофайл")
            
            logger.info(f"Аудио создано: {os.path.basename(output_path)}")
            return output_path
            
        except Exception as e:
            raise Exception(f"Ошибка Piper TTS: {e}")


class GTTSEngine(TTSEngine):
    """Google Text-to-Speech (базовый, без выбора голосов)"""
    
    def is_available(self) -> bool:
        try:
            import gtts
            return True
        except ImportError:
            return False
    
    def get_available_voices(self) -> List[Tuple[str, str]]:
        """Google TTS не поддерживает выбор голосов для русского"""
        return [("default", "Стандартный (женский)")]
    
    def generate(self, text: str, voice_id: str = None) -> str:
        from gtts import gTTS
        
        mp3_path = os.path.join(self.output_dir, "audio_gtts.mp3")
        wav_path = os.path.join(self.output_dir, "audio_gtts.wav")
        
        print("🎙️  Генерация через Google TTS...")
        
        try:
            # Генерация MP3
            tts = gTTS(text=text, lang='ru', slow=False)
            tts.save(mp3_path)
            print(f"  ✓ MP3 создан: {os.path.basename(mp3_path)}")
            
            # Конвертация в WAV
            result_path = self._convert_to_wav(mp3_path, wav_path)
            
            # Удаляем MP3 если создали WAV
            if result_path == wav_path and os.path.exists(mp3_path):
                try:
                    os.remove(mp3_path)
                except:
                    pass
            
            print(f"✓ Аудио готово: {os.path.basename(result_path)}")
            return result_path
            
        except Exception as e:
            raise Exception(f"Ошибка Google TTS: {e}")
    
    def _convert_to_wav(self, input_path: str, output_path: str) -> str:
        """Конвертация в WAV через FFmpeg"""
        try:
            cmd = [
                'ffmpeg', '-i', input_path,
                '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '2', '-y',
                output_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return output_path if result.returncode == 0 else input_path
        except:
            return input_path


class TTSManager:
    """Менеджер для работы с TTS движками"""
    
    def __init__(self, config):
        self.config = config
        self.engines = {
            "edge": EdgeTTSEngine(config),
            "silero": SileroEngine(config),
            "piper": PiperTTSEngine(config),
            "gtts": GTTSEngine(config),
        }
    
    def get_available_engines(self) -> Dict[str, bool]:
        """Получить список доступных движков"""
        return {name: engine.is_available() 
                for name, engine in self.engines.items()}
    
    def get_engine_info(self) -> Dict[str, Dict]:
        """Получить информацию о всех движках и их голосах"""
        info = {}
        for name, engine in self.engines.items():
            if engine.is_available():
                info[name] = {
                    'name': name.upper(),
                    'voices': engine.get_available_voices(),
                    'description': self._get_engine_description(name)
                }
        return info
    
    def _get_engine_description(self, engine_name: str) -> str:
        """Получить описание движка"""
        descriptions = {
            "edge": "Microsoft Edge TTS - онлайн, отличное качество",
            "silero": "Silero TTS - оффлайн, нейросеть",
            "piper": "Piper TTS - легковесный оффлайн", 
            "gtts": "Google TTS - онлайн, стабильный",
        }
        return descriptions.get(engine_name, "")
    
    def select_engine_and_voice_interactive(self) -> Tuple[str, str]:
        """Интерактивный выбор движка и голоса"""
        print("\n" + "="*60)
        print("🎙️  ВЫБОР СИСТЕМЫ ОЗВУЧКИ И ГОЛОСА")
        print("="*60)
        
        available_info = self.get_engine_info()
        
        if not available_info:
            print("\n❌ Ни один TTS движок не доступен!")
            print("Установите зависимости (см. README.md)")
            sys.exit(1)
        
        # Показываем доступные движки
        engine_options = {}
        option_num = 1
        
        print("\nДоступные TTS движки:")
        print("-" * 40)
        
        for engine_id, info in available_info.items():
            engine_options[str(option_num)] = engine_id
            print(f"{option_num}. {info['name']} - {info['description']}")
            option_num += 1
        
        # Выбор движка
        while True:
            choice = input(f"\nВыберите движок (1-{len(engine_options)}): ").strip()
            
            if choice in engine_options:
                selected_engine = engine_options[choice]
                break
            else:
                print("⚠️  Неверный выбор")
        
        # Выбор голоса для выбранного движка
        engine_info = available_info[selected_engine]
        voices = engine_info['voices']
        
        print(f"\nДоступные голосы для {engine_info['name']}:")
        print("-" * 40)
        
        voice_options = {}
        for i, (voice_id, voice_name) in enumerate(voices, 1):
            voice_options[str(i)] = voice_id
            print(f"{i}. {voice_name}")
        
        # Если только один голос, выбираем автоматически
        if len(voices) == 1:
            selected_voice = voices[0][0]
            print(f"Автоматически выбран: {voices[0][1]}")
        else:
            # Выбор голоса
            while True:
                choice = input(f"\nВыберите голос (1-{len(voices)}): ").strip()
                
                if choice in voice_options:
                    selected_voice = voice_options[choice]
                    break
                else:
                    print("⚠️  Неверный выбор")
        
        voice_name = dict(voices)[selected_voice]
        print(f"\n✓ Выбрано: {engine_info['name']} -> {voice_name}")
        
        return selected_engine, selected_voice
    
    def generate_audio(self, text: str, engine_name: str, voice_id: str = None) -> str:
        """Генерация аудио с указанным движком и голосом"""
        if engine_name not in self.engines:
            raise ValueError(f"Неизвестный движок: {engine_name}")
        
        engine = self.engines[engine_name]
        
        if not engine.is_available():
            raise Exception(f"Движок {engine_name} не установлен")
        
        return engine.generate(text, voice_id)
    
    def check_audio_quality(self, audio_path: str) -> bool:
        """Проверка качества аудио с возможностью пересоздания"""
        # Получаем настройку из конфига
        audio_check_pause = (
            self.config.AUDIO_CHECK_PAUSE 
            if hasattr(self.config, 'AUDIO_CHECK_PAUSE') 
            else self.config.get("AUDIO_CHECK_PAUSE", True)
        )
        
        if not audio_check_pause:
            return True
        
        print("\n" + "="*60)
        print("🔊 ПРОВЕРКА КАЧЕСТВА АУДИО")
        print("="*60)
        print(f"Файл: {os.path.basename(audio_path)}")
        
        # Информация о файле
        size_mb = os.path.getsize(audio_path) / 1024 / 1024
        print(f"Размер: {size_mb:.2f} MB")
        
        # Пытаемся получить длительность
        try:
            audio_clip = AudioFileClip(audio_path)
            duration = audio_clip.duration
            audio_clip.close()
            print(f"Длительность: {duration:.1f} сек")
        except Exception as e:
            logger.warning(f"Не удалось получить длительность: {e}")
        
        print(f"\n📍 Путь к файлу:\n{os.path.abspath(audio_path)}")
        
        while True:
            print("\n" + "-"*60)
            print("Ваши действия:")
            print("1. ✅ Качество устраивает - продолжить")
            print("2. 🔄 Попробовать другой голос/движок")
            print("3. ❌ Прервать выполнение")
            
            choice = input("\nВыбор (1-3): ").strip()
            
            if choice == "1":
                return True
            elif choice == "2":
                return False
            elif choice == "3":
                print("\n❌ Выполнение прервано пользователем")
                sys.exit(0)
            else:
                print("⚠️  Неверный ввод, попробуйте снова")