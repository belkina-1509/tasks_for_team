"""
Обработчики команд Telegram-бота.

Каждая функция реагирует на определенную команду и общается с пользователем.
"""

from __future__ import annotations

import csv
from datetime import datetime
from io import StringIO

import logging
from io import BytesIO

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message
import pytz

from database.manager import TaskRepository
from utils.time import format_for_humans
from openpyxl import Workbook
from openpyxl.utils import get_column_letter


class AddTask(StatesGroup):
    """Состояния для сценария добавления задачи."""

    waiting_for_text = State()


logger = logging.getLogger("tasks.handlers")


def build_router(
    repository: TaskRepository,
    timezone: pytz.BaseTzInfo,
) -> Router:
    """
    Создает экземпляр Router с привязкой зависимостей (репозиторий, часовой пояс).

    Router — это объект aiogram, который знает, какие обработчики вызывать
    при получении той или иной команды.
    """

    router = Router()

    @router.message(CommandStart())
    async def handle_start(message: Message) -> None:
        """Приветственное сообщение с краткой инструкцией."""
        logger.info("Пользователь %s вызвал /start", message.from_user.id if message.from_user else "unknown")
        greeting = (
            "Привет! Я бот для командного списка задач.\n\n"
            "Доступные команды:\n"
            "/add — начать добавление задачи;\n"
            "/list — показать все задачи;\n"
            "/list_csv — получить задачи в виде CSV-файла;\n"
            "/list_xlsx — получить задачи в виде XLSX-файла;\n"
            "/cancel — отменить ввод задачи."
        )
        await message.answer(greeting)

    @router.message(Command("add"))
    async def handle_add(message: Message, state: FSMContext) -> None:
        """
        Инициирует добавление задачи и просит пользователя ввести текст.
        """
        logger.info(
            "Пользователь %s начал добавление задачи",
            message.from_user.id if message.from_user else "unknown",
        )
        await state.set_state(AddTask.waiting_for_text)
        await message.answer(
            "Напишите текст задачи следующим сообщением. Например: "
            "Подготовить план на неделю. Для отмены введите команду /cancel."
        )

    @router.message(Command("cancel"))
    async def handle_cancel(message: Message, state: FSMContext) -> None:
        """Отменяет процесс добавления задачи, если он активен."""
        current_state = await state.get_state()
        if current_state is None:
            await message.answer("Нет активного действия, отменять нечего.")
            logger.debug(
                "Пользователь %s вызвал /cancel без активного состояния",
                message.from_user.id if message.from_user else "unknown",
            )
            return

        await state.clear()
        logger.info(
            "Пользователь %s отменил добавление задачи",
            message.from_user.id if message.from_user else "unknown",
        )
        await message.answer("Добавление задачи отменено.")

    @router.message(AddTask.waiting_for_text)
    async def handle_add_text(message: Message, state: FSMContext) -> None:
        """Принимает текст задачи после команды /add и сохраняет её."""
        task_text = (message.text or "").strip()
        if not task_text:
            await message.answer(
                "Похоже, сообщение пустое. Пожалуйста, отправьте текст задачи."
            )
            return

        if task_text.startswith("/"):
            logger.debug(
                "Пользователь %s отправил команду вместо текста задачи: %s",
                message.from_user.id if message.from_user else "unknown",
                task_text,
            )
            await message.answer(
                "Сейчас ожидается текст задачи, а не команда. "
                "Если хотите отменить добавление, отправьте /cancel."
            )
            return

        user_name = message.from_user.full_name if message.from_user else "Неизвестно"
        now = datetime.now(timezone)
        repository.add_task(text=task_text, user=user_name, created_at=now)
        formatted_time = format_for_humans(now, timezone)
        await state.clear()
        logger.info(
            "Пользователь %s добавил задачу: %s",
            message.from_user.id if message.from_user else "unknown",
            task_text,
        )
        await message.answer(
            f"Задача добавлена ✅\n"
            f"Текст: {task_text}\n"
            f"Автор: {user_name}\n"
            f"Время: {formatted_time}"
        )

    @router.message(Command("list"))
    async def handle_list(message: Message) -> None:
        """
        Выводит список всех задач.

        Формат: порядковый номер, текст задачи, автор и время создания.
        """
        logger.debug(
            "Пользователь %s запросил список задач",
            message.from_user.id if message.from_user else "unknown",
        )
        tasks = repository.list_tasks()
        if not tasks:
            await message.answer("Пока нет ни одной задачи. Добавьте свою командой /add.")
            return

        lines = []
        for index, task in enumerate(tasks, start=1):
            formatted_time = format_for_humans(task.created_at, timezone)
            lines.append(
                f"{index}. {task.text}\n"
                f"Автор: {task.user}\n"
                f"Ответственный: {task.responsible or 'Не назначен'}\n"
                f"Статус: {task.status or 'Не указан'}\n"
                f"Создано: {formatted_time}"
            )
        response_text = "\n\n".join(lines)
        await message.answer(response_text)

    @router.message(Command("list_csv"))
    async def handle_list_csv(message: Message) -> None:
        """
        Отправляет CSV-файл со всеми задачами.

        Файл удобно открывать в Excel или Google Sheets.
        """
        logger.debug(
            "Пользователь %s запросил CSV со списком задач",
            message.from_user.id if message.from_user else "unknown",
        )
        tasks = repository.list_tasks()
        if not tasks:
            await message.answer("Список задач пуст, CSV пока отправить нечего.")
            return

        # Используем точку с запятой в качестве разделителя — так Excel/LibreOffice
        # в русской локали сразу открывают файл как таблицу.
        buffer = StringIO()
        writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
        writer.writerow(("id", "text", "user", "responsible", "status", "created_at"))
        for task in tasks:
            localized_time = format_for_humans(task.created_at, timezone, "%Y-%m-%d %H:%M:%S")
            writer.writerow(
                (
                    task.id,
                    task.text,
                    task.user,
                    task.responsible,
                    task.status,
                    localized_time,
                )
            )

        # Excel на Windows корректно распознает UTF-8, если добавить BOM (utf-8-sig).
        csv_bytes = buffer.getvalue().encode("utf-8-sig")
        document = BufferedInputFile(csv_bytes, filename="tasks.csv")
        logger.info(
            "Пользователь %s получил CSV-файл на %s задач",
            message.from_user.id if message.from_user else "unknown",
            len(tasks),
        )
        await message.answer_document(
            document=document,
            caption="Список задач в формате CSV.",
        )

    @router.message(Command("list_xlsx"))
    async def handle_list_xlsx(message: Message) -> None:
        """
        Отправляет XLSX-файл со всеми задачами и автошириной колонок.
        """
        logger.debug(
            "Пользователь %s запросил XLSX со списком задач",
            message.from_user.id if message.from_user else "unknown",
        )
        tasks = repository.list_tasks()
        if not tasks:
            await message.answer("Список задач пуст, XLSX пока отправить нечего.")
            return

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Tasks"

        headers = ["id", "text", "user", "responsible", "status", "created_at"]
        sheet.append(headers)

        for task in tasks:
            localized_time = format_for_humans(
                task.created_at,
                timezone,
                "%Y-%m-%d %H:%M:%S",
            )
            sheet.append(
                [
                    task.id,
                    task.text,
                    task.user,
                    task.responsible,
                    task.status,
                    localized_time,
                ]
            )

        # Рассчитываем ширину колонок по максимальной длине содержимого.
        for column_idx, column_title in enumerate(headers, start=1):
            max_length = len(column_title)
            for row in sheet.iter_rows(
                min_row=2, max_row=sheet.max_row, min_col=column_idx, max_col=column_idx
            ):
                cell_value = row[0].value
                length = len(str(cell_value)) if cell_value is not None else 0
                if length > max_length:
                    max_length = length
            sheet.column_dimensions[get_column_letter(column_idx)].width = min(
                max_length + 2, 60
            )

        buffer = BytesIO()
        workbook.save(buffer)
        buffer.seek(0)

        document = BufferedInputFile(buffer.getvalue(), filename="tasks.xlsx")
        logger.info(
            "Пользователь %s получил XLSX-файл на %s задач",
            message.from_user.id if message.from_user else "unknown",
            len(tasks),
        )
        await message.answer_document(
            document=document,
            caption="Список задач в формате XLSX.",
        )

    return router

