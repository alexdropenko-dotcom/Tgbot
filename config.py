import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не задан в .env")

OWNER_ID = int(os.getenv("OWNER_ID", 0))
if not OWNER_ID:
    raise ValueError("OWNER_ID не задан в .env")

# База данных
DB_PATH = os.getenv("DB_PATH", "bookings.db")

# Лимиты
MAX_USER_DAILY_BOOKINGS = int(os.getenv("MAX_USER_DAILY_BOOKINGS", 3))
MAX_GLOBAL_DAILY_BOOKINGS = int(os.getenv("MAX_GLOBAL_DAILY_BOOKINGS", 100))

# Логи
LOG_FILE = os.getenv("LOG_FILE", "logs/bot.log")
LOG_MAX_SIZE_MB = int(os.getenv("LOG_MAX_SIZE_MB", 10))
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", 5))

# Бэкап
BACKUP_DIR = os.getenv("BACKUP_DIR", "backups")
BACKUP_HOUR = int(os.getenv("BACKUP_HOUR", 3))

# Список услуг
SERVICES = [
    "Стрижка",
    "Маникюр",
    "Педикюр",
    "Массаж",
    "Косметология",
    "Другое (введите вручную)"
]