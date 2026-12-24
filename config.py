import os
from dotenv import load_dotenv

load_dotenv()

from constants import BOT_TOKEN, SUPERADMIN_IDS

# Ensure SUPERADMIN_IDS is not empty in production
if not SUPERADMIN_IDS:
    print("ВНИМАНИЕ: SUPERADMIN_IDS не установлен или некорректен! Функции суперадмина могут быть недоступны.")
    print("Пример: export SUPERADMIN_IDS='ВАШ_ID_1,ВАШ_ID_2'")

# Путь к файлу базы данных SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///bot_database.db")  # Для SQLAlchemy, если будете использовать ORM

# Часовой пояс Москвы
MOSCOW_TZ = "Europe/Moscow"

# Настройки планировщика (APScheduler)
# Интервал проверки напоминаний (в секундах)
REMINDER_CHECK_INTERVAL_SECONDS = 60

MORNING_REMINDER_TIME = "09:00"

PAYMENT_REMINDER_TIME = "20:00"

LESSON_REMINDER_DAYS_BEFORE = 1

LESSON_REMINDER_TIME = "10:00"

# Прочие настройки
DEFAULT_LESSON_DURATION_MINUTES = 60  # Длительность урока по умолчанию

# Настройки для предотвращения конфликтов
POLLING_TIMEOUT = 30
MAX_RETRIES = 3
RETRY_DELAY = 5
