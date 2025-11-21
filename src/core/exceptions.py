"""
Кастомные исключения для проекта
"""

class VideoGeneratorException(Exception):
    """Базовое исключение для всех ошибок проекта"""
    pass

class ConfigurationError(VideoGeneratorException):
    """Ошибка конфигурации"""
    pass

class APIError(VideoGeneratorException):
    """Ошибка при работе с API"""
    def __init__(self, provider: str, message: str, status_code: int = None):
        self.provider = provider
        self.status_code = status_code
        super().__init__(f"{provider} API error: {message}")

class MediaNotFoundError(VideoGeneratorException):
    """Медиа не найдено"""
    pass

class DownloadError(VideoGeneratorException):
    """Ошибка скачивания файла"""
    pass

class ProcessingError(VideoGeneratorException):
    """Ошибка обработки медиа"""
    pass

class LLMError(VideoGeneratorException):
    """Ошибка при работе с LLM"""
    pass
