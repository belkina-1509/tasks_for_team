"""
Готовые Reply-клавиатуры, которые помогают пользователю работать с ботом.
"""

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove


BUTTON_ADD = "Добавить задачу"
BUTTON_LIST = "Список задач"
BUTTON_EXPORT = "Выгрузка задач в XLSX"
BUTTON_EDIT = "Редактировать задачу"
BUTTON_CANCEL = "Отменить"
BUTTON_MAIN_MENU = "В главное меню"
BUTTON_EDIT_TEXT = "Редактировать текст задачи"
BUTTON_EDIT_RESPONSIBLE = "Назначить ответственного"
BUTTON_EDIT_STATUS = "Изменить статус"
BUTTON_EDIT_DUE = "Установить срок"
BUTTON_DELETE = "Удалить задачу"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Основное меню с быстрым доступом к ключевым действиям."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BUTTON_ADD)],
            [KeyboardButton(text=BUTTON_LIST)],
            [KeyboardButton(text=BUTTON_EXPORT)],
        ],
        resize_keyboard=True,
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с единственной кнопкой отмены."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BUTTON_CANCEL)]],
        resize_keyboard=True,
    )


def edit_prompt_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура, предлагающая перейти к редактированию или вернуться в меню."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BUTTON_EDIT)],
            [KeyboardButton(text=BUTTON_MAIN_MENU)],
        ],
        resize_keyboard=True,
    )


def edit_options_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с вариантами изменения задачи."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BUTTON_EDIT_TEXT)],
            [KeyboardButton(text=BUTTON_EDIT_RESPONSIBLE)],
            [KeyboardButton(text=BUTTON_EDIT_STATUS)],
            [KeyboardButton(text=BUTTON_EDIT_DUE)],
            [KeyboardButton(text=BUTTON_DELETE)],
            [KeyboardButton(text=BUTTON_CANCEL)],
        ],
        resize_keyboard=True,
    )


def remove_keyboard() -> ReplyKeyboardRemove:
    """Убирает клавиатуру из чата."""
    return ReplyKeyboardRemove()

