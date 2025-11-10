"""
Вспомогательные функции для работы с датой и временем.
"""

from datetime import datetime
from typing import Optional

import pytz


def to_timezone(dt: datetime, timezone: pytz.BaseTzInfo) -> datetime:
    """
    Переводит datetime в переданный часовой пояс.

    Если объект времени "наивный" (без tzinfo), мы предполагаем,
    что он записан в UTC, и добавляем пояс по умолчанию.
    """
    if dt.tzinfo is None:
        return pytz.UTC.localize(dt).astimezone(timezone)
    return dt.astimezone(timezone)


def format_for_humans(
    dt: datetime,
    timezone: pytz.BaseTzInfo,
    fmt: Optional[str] = "%d.%m.%Y %H:%M",
) -> str:
    """
    Возвращает строку с датой для отображения в сообщении.

    По умолчанию формат: 31.12.2025 23:59. Можно передать свой формат.
    """
    localized = to_timezone(dt, timezone)
    return localized.strftime(fmt or "%d.%m.%Y %H:%M")

