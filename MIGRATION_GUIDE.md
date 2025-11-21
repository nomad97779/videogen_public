# Руководство по миграции на новую архитектуру

## 📦 Новая структура

```
src/
├── core/           # Базовые классы и исключения
├── providers/      # Медиа-провайдеры
├── ai/             # LLM провайдеры
├── processors/     # Обработка медиа
└── cache/          # Кэширование
```

## 🔄 Как использовать новые провайдеры

### Старый код:
```python
from video_generator import IntelligentMediaSearch

search = IntelligentMediaSearch()
media = search.search_media_intelligent(text, 10)
```

### Новый код:
```python
from src.providers import registry

# Поиск во всех провайдерах
items = registry.search_all(query="technology", limit=10)

# Скачивание
for item in items:
    path = registry.download_media(item, f"./cache/{item.id}.mp4")
```

## ✅ Преимущества новой архитектуры

1. **Единый интерфейс** - все провайдеры работают одинаково
2. **Легко добавлять** - новый провайдер = 1 файл
3. **Автоматическая регистрация** - провайдеры сами регистрируются
4. **Приоритеты** - можно настроить порядок поиска
5. **Валидация** - автоматическая проверка качества

## 🎯 Следующие шаги

1. Протестировать новые провайдеры: `python test_new_providers.py`
2. Постепенно мигрировать старый код
3. Добавить новые провайдеры (Unsplash, Coverr, Local)
4. Обновить video_generator.py для использования registry

## 💡 Добавление нового провайдера

```python
# src/providers/my_provider.py
from .base import BaseMediaProvider, MediaItem, MediaType

class MyProvider(BaseMediaProvider):
    @property
    def name(self) -> str:
        return "MyProvider"
    
    def search_videos(self, query: str, limit: int) -> List[MediaItem]:
        # Ваш код поиска
        pass
    
    def download(self, media: MediaItem, output_path: str) -> str:
        # Ваш код скачивания
        pass
```

Затем зарегистрируйте в `providers/__init__.py`:
```python
from .my_provider import MyProvider

providers_config = [
    (MyProvider, config.MY_API_KEY),
    # ...
]
```

Готово! Провайдер автоматически используется.
