# Быстрый старт

Краткая инструкция, чтобы запустить бота и проверить его работу за несколько минут.

## 1. Подготовьте окружение
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS / Linux
```

## 2. Установите зависимости
```bash
pip install aiogram python-dotenv pytz openpyxl
```

> При желании сформируйте `requirements.txt` командой `pip freeze > requirements.txt`.

## 3. Настройте переменные окружения
Создайте файл `.env` в директории `tasks_for_team` со следующим содержимым:
```
BOT_TOKEN=ВАШ_TELEGRAM_BOT_TOKEN
DEFAULT_TZ=Europe/Moscow
```

- `BOT_TOKEN` — токен, полученный у [@BotFather](https://t.me/BotFather).
- `DEFAULT_TZ` — часовой пояс по умолчанию (используется pytz). Можно заменить, например, на `Europe/Kaliningrad` или `Asia/Novosibirsk`.

## 4. Запустите бота
```bash
python main.py
```

После запуска бот начнет получать обновления. Откройте чат с ботом и протестируйте команды:
- `/start`
- `/add Подготовить еженедельный отчет`
- `/list`
- `/list_csv`
- `/list_xlsx`

## 5. Где искать данные
- База данных создается автоматически в `storage/tasks.sqlite3`.
- Логи пишутся в консоль и файл `storage/bot.log`.

## Полезные советы
- Настройте проценты в Docker или CI/CD, добавив `.env` в секреты, а не кладя его в репозиторий.
- Добавляйте новые команды в `handlers/commands.py`, не забывая документировать их для команды.
- Регулярно делайте резервную копию файла `storage/tasks.sqlite3`, если задачи критичны.

