import aiosqlite
import logging
import asyncio
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.max_retries = 3
        self.retry_delay = 0.5

    async def _execute_with_retry(self, func, *args, **kwargs):
        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            except (aiosqlite.Error, aiosqlite.OperationalError) as e:
                if attempt == self.max_retries - 1:
                    logger.error(f"Ошибка БД после {self.max_retries} попыток: {e}")
                    raise
                logger.warning(f"Ошибка БД (попытка {attempt+1}): {e}. Повтор через {self.retry_delay}с.")
                await asyncio.sleep(self.retry_delay * (attempt + 1))
        return None

    async def init_db(self):
        async def _init():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    CREATE TABLE IF NOT EXISTS applications (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        name TEXT NOT NULL,
                        phone TEXT NOT NULL,
                        service TEXT NOT NULL,
                        date TEXT NOT NULL,
                        time TEXT NOT NULL,
                        status TEXT DEFAULT 'new',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                await db.commit()
        await self._execute_with_retry(_init)
        logger.info("База данных инициализирована")

    async def add_application(self, user_id: int, name: str, phone: str,
                              service: str, date: str, time: str) -> int:
        async def _add():
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "INSERT INTO applications (user_id, name, phone, service, date, time, status) "
                    "VALUES (?, ?, ?, ?, ?, ?, 'new')",
                    (user_id, name, phone, service, date, time)
                )
                await db.commit()
                return cursor.lastrowid
        app_id = await self._execute_with_retry(_add)
        logger.info(f"Создана заявка #{app_id} от user {user_id}")
        return app_id

    async def get_applications(self, limit: int = 10, status: Optional[str] = None) -> List[Dict]:
        async def _get():
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                if status:
                    cursor = await db.execute(
                        "SELECT * FROM applications WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                        (status, limit)
                    )
                else:
                    cursor = await db.execute(
                        "SELECT * FROM applications ORDER BY created_at DESC LIMIT ?",
                        (limit,)
                    )
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
        return await self._execute_with_retry(_get)

    async def get_all_applications(self, status: Optional[str] = None) -> List[Dict]:
        async def _get():
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                if status:
                    cursor = await db.execute(
                        "SELECT * FROM applications WHERE status = ? ORDER BY created_at DESC",
                        (status,)
                    )
                else:
                    cursor = await db.execute(
                        "SELECT * FROM applications ORDER BY created_at DESC"
                    )
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
        return await self._execute_with_retry(_get)

    async def get_application_by_id(self, app_id: int) -> Optional[Dict]:
        async def _get():
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(
                    "SELECT * FROM applications WHERE id = ?",
                    (app_id,)
                )
                row = await cursor.fetchone()
                return dict(row) if row else None
        return await self._execute_with_retry(_get)

    async def get_user_applications(self, user_id: int, status: Optional[str] = None) -> List[Dict]:
        async def _get():
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                if status:
                    cursor = await db.execute(
                        "SELECT * FROM applications WHERE user_id = ? AND status = ? ORDER BY created_at DESC",
                        (user_id, status)
                    )
                else:
                    cursor = await db.execute(
                        "SELECT * FROM applications WHERE user_id = ? ORDER BY created_at DESC",
                        (user_id,)
                    )
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
        return await self._execute_with_retry(_get)

    async def update_status(self, app_id: int, new_status: str):
        async def _update():
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE applications SET status = ? WHERE id = ?",
                    (new_status, app_id)
                )
                await db.commit()
        await self._execute_with_retry(_update)
        logger.info(f"Статус заявки #{app_id} изменён на {new_status}")

    async def cancel_application(self, app_id: int, user_id: int) -> bool:
        async def _cancel():
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "SELECT status FROM applications WHERE id = ? AND user_id = ?",
                    (app_id, user_id)
                )
                row = await cursor.fetchone()
                if not row:
                    return False
                status = row[0]
                if status not in ('new', 'confirmed'):
                    return False
                await db.execute(
                    "UPDATE applications SET status = 'canceled_by_user' WHERE id = ?",
                    (app_id,)
                )
                await db.commit()
                return True
        result = await self._execute_with_retry(_cancel)
        if result:
            logger.info(f"Заявка #{app_id} отменена пользователем {user_id}")
        return result

    async def is_slot_available(self, date: str, time: str, exclude_id: Optional[int] = None) -> bool:
        async def _check():
            async with aiosqlite.connect(self.db_path) as db:
                query = """
                    SELECT COUNT(*) FROM applications 
                    WHERE date = ? AND time = ? AND status IN ('new', 'confirmed')
                """
                params = [date, time]
                if exclude_id is not None:
                    query += " AND id != ?"
                    params.append(exclude_id)
                cursor = await db.execute(query, params)
                count = (await cursor.fetchone())[0]
                return count == 0
        return await self._execute_with_retry(_check)

    async def get_user_daily_count(self, user_id: int, date_str: str) -> int:
        async def _count():
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "SELECT COUNT(*) FROM applications WHERE user_id = ? AND date = ? AND status IN ('new', 'confirmed')",
                    (user_id, date_str)
                )
                return (await cursor.fetchone())[0]
        return await self._execute_with_retry(_count)

    async def get_global_daily_count(self, date_str: str) -> int:
        async def _count():
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "SELECT COUNT(*) FROM applications WHERE date = ? AND status IN ('new', 'confirmed')",
                    (date_str,)
                )
                return (await cursor.fetchone())[0]
        return await self._execute_with_retry(_count)

# Глобальный экземпляр БД (будет инициализирован в main)
db = Database("")