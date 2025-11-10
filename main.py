"""
Точка входа Telegram-бота для командной работы с задачами.

Бот запускается при помощи aiogram и использует SQLite для хранения задач.
Перед стартом мы загружаем настройки (токен бота и часовой пояс) из файла
.env, после чего передаем их обработчикам команд.
"""

import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import load_config
from database.manager import TaskRepository
from handlers import register_handlers

logger = logging.getLogger(__name__)


def setup_logging(storage_dir: Path) -> None:
    """
    Настраивает логирование в файл и консоль.

    Логи сохраняются в storage/bot.log и помогают анализировать ошибки.
    """

    log_file = storage_dir / "bot.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logging.getLogger("aiogram").setLevel(logging.INFO)
    logger.info("Логирование настроено. Файл: %s", log_file)


async def main() -> None:
    """Запускает бота и настраивает обработчики."""
    config = load_config()

    # Подготавливаем базу данных и каталог для логов.
    project_root = Path(__file__).resolve().parent
    storage_dir = project_root / "storage"
    storage_dir.mkdir(exist_ok=True)
    setup_logging(storage_dir)

    database_path = storage_dir / "tasks.sqlite3"
    repository = TaskRepository(db_path=database_path)

    logger.info("Запуск бота...")

    # Создаем экземпляры бота и диспетчера.
    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()

    # Регистрируем все необходимые обработчики и передаем им зависимости.
    register_handlers(
        dispatcher=dispatcher,
        repository=repository,
        timezone=config.timezone,
    )

    # Запускаем обработку обновлений.
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен пользователем.")
    except Exception:
        logger.exception("Необработанная ошибка при работе бота.")
        raise

