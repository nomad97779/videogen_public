#!/usr/bin/env python3
"""
CLI для управления кэшем
Команды: stats, clear, cleanup
"""

import sys
from src.cache import cache

def show_stats():
    """Показывает статистику кэша"""
    stats = cache.get_stats()
    
    print("\n" + "="*60)
    print("📊 СТАТИСТИКА КЭША")
    print("="*60)
    
    print(f"\nОбщий размер: {stats['total_size_mb']:.2f} MB\n")
    
    for cache_type, data in stats['cache_types'].items():
        print(f"  {cache_type.upper()}:")
        print(f"    Записей: {data['count']}")
        print(f"    Размер: {data['size_mb']:.2f} MB")
    
    print("\n" + "="*60)

def clear_cache(cache_type: str = None):
    """Очищает кэш"""
    if cache_type:
        print(f"\n🗑️  Очистка кэша: {cache_type}...")
        cache.clear(cache_type)
        print(f"✓ Кэш {cache_type} очищен")
    else:
        print("\n🗑️  Очистка всего кэша...")
        cache.clear()
        print("✓ Весь кэш очищен")

def cleanup_expired(hours: int = 24):
    """Удаляет устаревшие записи"""
    ttl = hours * 3600
    print(f"\n🧹 Очистка записей старше {hours} часов...")
    removed = cache.cleanup_expired(ttl)
    print(f"✓ Удалено {removed} записей")

def main():
    if len(sys.argv) < 2:
        print("""
Использование: python cache_cli.py <command> [args]

Команды:
  stats              - Показать статистику кэша
  clear [type]       - Очистить кэш (llm/search/media/audio или все)
  cleanup [hours]    - Удалить записи старше N часов (по умолчанию 24)

Примеры:
  python cache_cli.py stats
  python cache_cli.py clear llm
  python cache_cli.py cleanup 48
        """)
        return
    
    command = sys.argv[1]
    
    if command == "stats":
        show_stats()
    
    elif command == "clear":
        cache_type = sys.argv[2] if len(sys.argv) > 2 else None
        if cache_type and cache_type not in ["llm", "search", "media", "audio"]:
            print(f"❌ Неизвестный тип кэша: {cache_type}")
            print("   Доступные: llm, search, media, audio")
            return
        clear_cache(cache_type)
    
    elif command == "cleanup":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        cleanup_expired(hours)
    
    else:
        print(f"❌ Неизвестная команда: {command}")

if __name__ == "__main__":
    main()
