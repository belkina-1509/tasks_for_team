"""
Инициализация обработчиков бота.
"""

from aiogram import Dispatcher
import pytz

from database.manager import TaskRepository
from .commands import build_router


def register_handlers(
    dispatcher: Dispatcher,
    repository: TaskRepository,
    timezone: pytz.BaseTzInfo,
) -> None:
    """
    Подключает все роутеры к диспетчеру бота.

    Все зависимости (репозиторий и часовой пояс) передаются в роутер,
    чтобы обработчики могли обращаться к базе и форматировать дату.
    """
    router = build_router(repository=repository, timezone=timezone)
    dispatcher.include_router(router)

