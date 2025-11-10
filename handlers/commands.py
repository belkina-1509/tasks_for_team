"""
Обработчики команд Telegram-бота.

Каждая функция реагирует на определенную команду и общается с пользователем.
"""

from __future__ import annotations

import csv
import logging
from datetime import datetime
from io import BytesIO, StringIO

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message
import pytz

from database.manager import TaskRepository
from keyboards import (
    cancel_keyboard,
    edit_options_keyboard,
    edit_prompt_keyboard,
    main_menu_keyboard,
)
from keyboards.menus import (
    BUTTON_ADD,
    BUTTON_CANCEL,
    BUTTON_EDIT,
    BUTTON_EDIT_DUE,
    BUTTON_EDIT_RESPONSIBLE,
    BUTTON_EDIT_STATUS,
    BUTTON_EDIT_TEXT,
    BUTTON_DELETE,
    BUTTON_EXPORT,
    BUTTON_LIST,
    BUTTON_MAIN_MENU,
)
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from utils.time import format_for_humans


class AddTask(StatesGroup):
    """Состояния для сценария добавления задачи."""

    waiting_for_text = State()


class EditTask(StatesGroup):
    """Состояния для редактирования существующей задачи."""

    waiting_for_task_id = State()
    choosing_field = State()
    editing_text = State()
    editing_responsible = State()
    editing_status = State()
    editing_due_date = State()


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
        logger.info(
            "Пользователь %s вызвал /start",
            message.from_user.id if message.from_user else "unknown",
        )
        greeting = (
            "Привет! Я бот для командного списка задач.\n\n"
            "Доступные команды:\n"
            "/add — начать добавление задачи;\n"
            "/list — показать все задачи;\n"
            "/list_csv — получить задачи в виде CSV-файла;\n"
            "/list_xlsx — получить задачи в виде XLSX-файла;\n"
            "/cancel — отменить ввод задачи.\n\n"
            "Также можете использовать кнопки ниже для быстрого доступа."
        )
        await message.answer(greeting, reply_markup=main_menu_keyboard())

    async def start_add_flow(message: Message, state: FSMContext) -> None:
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
            "Подготовить план на неделю. Для отмены воспользуйтесь кнопкой «Отменить».",
            reply_markup=cancel_keyboard(),
        )

    @router.message(Command("add"))
    async def handle_add(message: Message, state: FSMContext) -> None:
        await start_add_flow(message, state)

    @router.message(F.text == BUTTON_ADD)
    async def handle_add_button(message: Message, state: FSMContext) -> None:
        await start_add_flow(message, state)

    @router.message(Command("cancel"))
    async def handle_cancel(message: Message, state: FSMContext) -> None:
        """Отменяет процесс добавления задачи, если он активен."""
        current_state = await state.get_state()
        if current_state is None:
            await message.answer(
                "Нет активного действия, отменять нечего.",
                reply_markup=main_menu_keyboard(),
            )
            logger.debug(
                "Пользователь %s вызвал отмену без активного состояния",
                message.from_user.id if message.from_user else "unknown",
            )
            return

        await state.clear()
        logger.info(
            "Пользователь %s отменил текущее действие",
            message.from_user.id if message.from_user else "unknown",
        )
        await message.answer(
            "Действие отменено. Возвращаемся в главное меню.",
            reply_markup=main_menu_keyboard(),
        )

    @router.message(F.text == BUTTON_CANCEL)
    async def handle_cancel_button(message: Message, state: FSMContext) -> None:
        await handle_cancel(message, state)

    @router.message(F.text == BUTTON_MAIN_MENU)
    async def handle_main_menu(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Главное меню. Выберите действие.",
            reply_markup=main_menu_keyboard(),
        )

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
                "Если хотите отменить действие, используйте кнопку «Отменить».",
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
            f"Время: {formatted_time}",
            reply_markup=main_menu_keyboard(),
        )

    async def send_task_list(message: Message) -> None:
        logger.debug(
            "Пользователь %s запросил список задач",
            message.from_user.id if message.from_user else "unknown",
        )
        tasks = repository.list_tasks()
        if not tasks:
            await message.answer(
                "Пока нет ни одной задачи. Добавьте свою командой /add.",
                reply_markup=main_menu_keyboard(),
            )
            return

        lines = []
        for index, task in enumerate(tasks, start=1):
            formatted_time = format_for_humans(task.created_at, timezone)
            formatted_due = format_for_humans(task.due_date, timezone)
            lines.append(
                f"{index}. {task.text}\n"
                f"ID: {task.id}\n"
                f"Автор: {task.user}\n"
                f"Ответственный: {task.responsible or 'Не назначен'}\n"
                f"Статус: {task.status or 'Не указан'}\n"
                f"Создано: {formatted_time}\n"
                f"Срок: {formatted_due}"
            )
        response_text = "\n\n".join(lines)
        await message.answer(response_text, reply_markup=edit_prompt_keyboard())

    @router.message(Command("list"))
    async def handle_list(message: Message) -> None:
        await send_task_list(message)

    @router.message(F.text == BUTTON_LIST)
    async def handle_list_button(message: Message) -> None:
        await send_task_list(message)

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
            await message.answer(
                "Список задач пуст, CSV пока отправить нечего.",
                reply_markup=main_menu_keyboard(),
            )
            return

        buffer = StringIO()
        writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
        writer.writerow(
            ("id", "text", "user", "responsible", "status", "created_at", "due_date")
        )
        for task in tasks:
            localized_time = format_for_humans(
                task.created_at, timezone, "%Y-%m-%d %H:%M:%S"
            )
            localized_due = format_for_humans(
                task.due_date, timezone, "%Y-%m-%d %H:%M:%S"
            )
            writer.writerow(
                (
                    task.id,
                    task.text,
                    task.user,
                    task.responsible,
                    task.status,
                    localized_time,
                    localized_due,
                )
            )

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
            reply_markup=main_menu_keyboard(),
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
            await message.answer(
                "Список задач пуст, XLSX пока отправить нечего.",
                reply_markup=main_menu_keyboard(),
            )
            return

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Tasks"

        headers = ["id", "text", "user", "responsible", "status", "created_at", "due_date"]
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
                    format_for_humans(task.due_date, timezone, "%Y-%m-%d %H:%M:%S"),
                ]
            )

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
            reply_markup=main_menu_keyboard(),
        )

    @router.message(F.text == BUTTON_EXPORT)
    async def handle_list_xlsx_button(message: Message) -> None:
        await handle_list_xlsx(message)

    @router.message(F.text == BUTTON_EDIT)
    async def handle_edit_request(message: Message, state: FSMContext) -> None:
        """Начинает процесс редактирования задачи."""
        tasks = repository.list_tasks()
        if not tasks:
            await message.answer(
                "Список задач пуст, редактировать нечего.",
                reply_markup=main_menu_keyboard(),
            )
            return

        await state.set_state(EditTask.waiting_for_task_id)
        await message.answer(
            "Введите ID задачи, которую нужно изменить. Его можно увидеть в списке задач.",
            reply_markup=cancel_keyboard(),
        )

    @router.message(EditTask.waiting_for_task_id)
    async def handle_edit_task_id(message: Message, state: FSMContext) -> None:
        """Получает ID задачи для дальнейшего редактирования."""
        raw_id = (message.text or "").strip()
        if not raw_id.isdigit():
            await message.answer("ID должен быть числом. Попробуйте снова.")
            return
        task_id = int(raw_id)
        task = repository.get_task(task_id)
        if task is None:
            await message.answer(
                "Задача с таким ID не найдена. Проверьте список и попробуйте снова."
            )
            return

        await state.update_data(task_id=task_id)
        formatted_due = format_for_humans(task.due_date, timezone)
        await state.set_state(EditTask.choosing_field)
        await message.answer(
            "Выберите, что хотите изменить:\n"
            f"Текущий текст: {task.text}\n"
            f"Ответственный: {task.responsible or 'Не назначен'}\n"
            f"Статус: {task.status or 'Не указан'}\n"
            f"Срок: {formatted_due}",
            reply_markup=edit_options_keyboard(),
        )

    async def _get_task_id_from_state(state: FSMContext) -> int | None:
        data = await state.get_data()
        return data.get("task_id")

    @router.message(EditTask.choosing_field, F.text == BUTTON_EDIT_TEXT)
    async def choose_edit_text(message: Message, state: FSMContext) -> None:
        if await _get_task_id_from_state(state) is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return
        await state.set_state(EditTask.editing_text)
        await message.answer(
            "Отправьте новый текст задачи.",
            reply_markup=cancel_keyboard(),
        )

    @router.message(EditTask.editing_text)
    async def apply_edit_text(message: Message, state: FSMContext) -> None:
        task_id = await _get_task_id_from_state(state)
        if task_id is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return

        new_text = (message.text or "").strip()
        if not new_text:
            await message.answer("Текст не должен быть пустым. Введите новый текст.")
            return

        repository.update_task_text(task_id, new_text)
        await state.clear()
        await message.answer(
            "Текст задачи обновлён.",
            reply_markup=main_menu_keyboard(),
        )

    @router.message(EditTask.choosing_field, F.text == BUTTON_EDIT_RESPONSIBLE)
    async def choose_edit_responsible(message: Message, state: FSMContext) -> None:
        if await _get_task_id_from_state(state) is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return
        await state.set_state(EditTask.editing_responsible)
        await message.answer(
            "Укажите нового ответственного. Например: Иван Петров.",
            reply_markup=cancel_keyboard(),
        )

    @router.message(EditTask.editing_responsible)
    async def apply_edit_responsible(message: Message, state: FSMContext) -> None:
        task_id = await _get_task_id_from_state(state)
        if task_id is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return

        responsible = (message.text or "").strip()
        if not responsible:
            await message.answer("Имя не должно быть пустым. Введите значение.")
            return

        repository.update_task_responsible(task_id, responsible)
        await state.clear()
        await message.answer(
            "Ответственный обновлён.",
            reply_markup=main_menu_keyboard(),
        )

    @router.message(EditTask.choosing_field, F.text == BUTTON_EDIT_STATUS)
    async def choose_edit_status(message: Message, state: FSMContext) -> None:
        if await _get_task_id_from_state(state) is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return
        await state.set_state(EditTask.editing_status)
        await message.answer(
            "Введите новый статус задачи (например: В работе, Готово).",
            reply_markup=cancel_keyboard(),
        )

    @router.message(EditTask.editing_status)
    async def apply_edit_status(message: Message, state: FSMContext) -> None:
        task_id = await _get_task_id_from_state(state)
        if task_id is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return

        status = (message.text or "").strip()
        if not status:
            await message.answer("Статус не должен быть пустым. Введите значение.")
            return

        repository.update_task_status(task_id, status)
        await state.clear()
        await message.answer(
            "Статус обновлён.",
            reply_markup=main_menu_keyboard(),
        )

    @router.message(EditTask.choosing_field, F.text == BUTTON_EDIT_DUE)
    async def choose_edit_due(message: Message, state: FSMContext) -> None:
        if await _get_task_id_from_state(state) is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return
        await state.set_state(EditTask.editing_due_date)
        await message.answer(
            "Введите новую дату и время завершения в формате YYYY-MM-DD HH:MM.",
            reply_markup=cancel_keyboard(),
        )

    @router.message(EditTask.choosing_field, F.text == BUTTON_DELETE)
    async def choose_delete_task(message: Message, state: FSMContext) -> None:
        task_id = await _get_task_id_from_state(state)
        if task_id is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return

        repository.delete_task(task_id)
        await state.clear()
        await message.answer(
            "Задача удалена.",
            reply_markup=main_menu_keyboard(),
        )

    @router.message(EditTask.editing_due_date)
    async def apply_edit_due(message: Message, state: FSMContext) -> None:
        task_id = await _get_task_id_from_state(state)
        if task_id is None:
            await message.answer("ID задачи не найден. Начните редактирование заново.")
            await state.clear()
            return

        raw_value = (message.text or "").strip()
        try:
            parsed = datetime.strptime(raw_value, "%Y-%m-%d %H:%M")
        except ValueError:
            await message.answer(
                "Не удалось распознать дату. Используйте формат YYYY-MM-DD HH:MM."
            )
            return

        if parsed.tzinfo is None:
            due = timezone.localize(parsed)
        else:
            due = parsed.astimezone(timezone)

        repository.update_task_due_date(task_id, due)
        await state.clear()
        await message.answer(
            "Срок выполнения обновлён.",
            reply_markup=main_menu_keyboard(),
        )

    return router

