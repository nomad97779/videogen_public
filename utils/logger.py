"""
Система логирования на базе Loguru
Версия: 1.0
"""

import sys
from pathlib import Path
from loguru import logger

# Удаляем стандартный handler
logger.remove()

# Console handler с красивым форматом
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True
)

# File handler с ротацией
log_dir = Path("./logs")
log_dir.mkdir(exist_ok=True)

logger.add(
    log_dir / "app_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # Новый файл каждый день
    retention="7 days",  # Хранить 7 дней
    compression="zip",  # Сжимать старые логи
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG",
    encoding="utf-8"
)

# Отдельный файл для ошибок
logger.add(
    log_dir / "errors_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="ERROR",
    encoding="utf-8"
)

# Экспортируем logger
__all__ = ["logger"]
