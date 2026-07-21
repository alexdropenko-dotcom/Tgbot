import asyncio
import logging
import os
import shutil
from logging.handlers import RotatingFileHandler
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN, DB_PATH, LOG_FILE, LOG_MAX_SIZE_MB, LOG_BACKUP_COUNT, BACKUP_DIR, BACKUP_HOUR
from database import db
from handlers import user, booking, my_bookings, admin

# ----- Настройка логирования с ротацией -----
def setup_logging():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    max_bytes = LOG_MAX_SIZE_MB * 1024 * 1024
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=max_bytes, backupCount=LOG_BACKUP_COUNT
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    return logger

logger = setup_logging()

# ----- Фоновая задача бэкапа -----
async def backup_task():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    while True:
        now = datetime.now()
        target = now.replace(hour=BACKUP_HOUR, minute=0, second=0, microsecond=0)
        if now >= target:
            target += timedelta(days=1)
        wait_seconds = (target - now).total_seconds()
        logger.info(f"Следующий бэкап в {target.strftime('%Y-%m-%d %H:%M:%S')} (через {wait_seconds//3600:.0f} ч)")
        await asyncio.sleep(wait_seconds)

        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"bookings_{timestamp}.db"
            backup_path = os.path.join(BACKUP_DIR, backup_name)
            if os.path.exists(DB_PATH):
                shutil.copy2(DB_PATH, backup_path)
                logger.info(f"✅ Бэкап создан: {backup_path}")
            else:
                logger.warning("Файл БД не найден для бэкапа")
        except Exception as e:
            logger.exception(f"Ошибка при создании бэкапа: {e}")

async def main():
    db.db_path = DB_PATH
    await db.init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.include_router(user.router)
    dp.include_router(booking.router)
    dp.include_router(my_bookings.router)
    dp.include_router(admin.router)

    asyncio.create_task(backup_task())

    logger.info("Бот запущен")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.exception(f"Критическая ошибка: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())