"""
Модуль для загрузки конфигурации бота.

Считывает переменные окружения из файла .env и подготавливает структуру
с полезными настройками: токен бота и часовой пояс.
"""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv
import pytz


@dataclass
class Config:
    """Простая структура для передачи настроек по приложению."""

    bot_token: str
    timezone: pytz.BaseTzInfo


def load_config() -> Config:
    """
    Загружает настройки из файла .env и возвращает объект Config.

    Возвращаемое значение включает:
    - bot_token — токен Telegram-бота для авторизации;
    - timezone — объект pytz для корректного отображения времени.
    """

    # Находим .env относительно корня проекта (папка с main.py).
    project_root = Path(__file__).resolve().parent.parent
    env_path = project_root / ".env"
    load_dotenv(env_path)

    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise RuntimeError(
            "Не удалось найти BOT_TOKEN в .env. Заполните значение и повторите запуск."
        )

    timezone_name = os.getenv("DEFAULT_TZ", "Europe/Moscow")
    try:
        timezone = pytz.timezone(timezone_name)
    except pytz.UnknownTimeZoneError:
        # Если указан неизвестный часовой пояс — фиксируем предупреждение и
        # возвращаемся к значению по умолчанию (Москва, UTC+3).
        print(
            f"Предупреждение: неизвестный часовой пояс '{timezone_name}'. "
            "Используем Europe/Moscow (UTC+3)."
        )
        timezone = pytz.timezone("Europe/Moscow")

    return Config(bot_token=bot_token, timezone=timezone)

