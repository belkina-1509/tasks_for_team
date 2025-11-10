"""
Простые функции для работы с базой данных SQLite.

Задачи хранятся в таблице tasks с полями:
id (INTEGER PRIMARY KEY AUTOINCREMENT), text, user, created_at.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import logging
import sqlite3
from pathlib import Path
from typing import List


@dataclass
class Task:
    """Модель задачи, возвращаемой из базы данных."""

    id: int
    text: str
    user: str
    responsible: str
    status: str
    created_at: datetime


class TaskRepository:
    """
    Класс-обертка над базой данных, скрывающий детали SQL-запросов.

    Благодаря отдельному классу код обработчиков остается простым и понятным.
    """

    _logger = logging.getLogger("tasks.repository")

    def __init__(self, db_path: Path) -> None:
        # Преобразуем путь в Path на случай, если передали строку.
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()
        self._ensure_additional_columns()
        self._logger.info("Инициализирована база данных: %s", self._db_path)

    def _connect(self) -> sqlite3.Connection:
        """Создает новое соединение с базой данных."""
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _ensure_schema(self) -> None:
        """Создает таблицу tasks, если ее еще нет."""
        create_table_query = """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user TEXT NOT NULL,
                responsible TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
        """
        with self._connect() as connection:
            connection.execute(create_table_query)
            connection.commit()

    def _ensure_additional_columns(self) -> None:
        """
        Добавляет недостающие колонки (responsible, status) при обновлении схемы.
        """
        columns = self._get_table_columns()
        with self._connect() as connection:
            cursor = connection.cursor()
            if "responsible" not in columns:
                cursor.execute(
                    "ALTER TABLE tasks ADD COLUMN responsible TEXT NOT NULL DEFAULT '';"
                )
                self._logger.info("В таблицу tasks добавлена колонка responsible")
            if "status" not in columns:
                cursor.execute(
                    "ALTER TABLE tasks ADD COLUMN status TEXT NOT NULL DEFAULT '';"
                )
                self._logger.info("В таблицу tasks добавлена колонка status")
            connection.commit()

    def _get_table_columns(self) -> List[str]:
        with self._connect() as connection:
            rows = connection.execute("PRAGMA table_info(tasks);").fetchall()
        return [row["name"] for row in rows]

    def add_task(self, text: str, user: str, created_at: datetime) -> int:
        """
        Добавляет новую задачу в список.

        Возвращает ID созданной записи, чтобы можно было при желании его использовать.
        """
        insert_query = """
            INSERT INTO tasks (text, user, responsible, status, created_at)
            VALUES (?, ?, ?, ?, ?);
        """
        created_iso = created_at.isoformat()
        with self._connect() as connection:
            cursor = connection.execute(
                insert_query,
                (
                    text,
                    user,
                    user,  # по умолчанию ответственный совпадает с автором
                    "Новая",
                    created_iso,
                ),
            )
            connection.commit()
            task_id = cursor.lastrowid
            self._logger.info(
                "Добавлена задача id=%s пользователем '%s': %s", task_id, user, text
            )
            return task_id

    def list_tasks(self) -> List[Task]:
        """
        Возвращает все задачи в порядке добавления (по возрастанию ID).
        """
        select_query = """
            SELECT id, text, user, responsible, status, created_at
            FROM tasks
            ORDER BY id ASC;
        """
        with self._connect() as connection:
            rows = connection.execute(select_query).fetchall()

        tasks: List[Task] = []
        for row in rows:
            created_at = datetime.fromisoformat(row["created_at"])
            tasks.append(
                Task(
                    id=row["id"],
                    text=row["text"],
                    user=row["user"],
                    responsible=row["responsible"],
                    status=row["status"],
                    created_at=created_at,
                )
            )
        self._logger.debug("Загружено задач: %s", len(tasks))
        return tasks

