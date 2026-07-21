import asyncio
import logging
from aiogram import Bot

logger = logging.getLogger(__name__)

async def safe_send_message(bot: Bot, chat_id: int, text: str, **kwargs) -> bool:
    """
    Отправляет сообщение с повторными попытками при ошибках Telegram API.
    Возвращает True в случае успеха, иначе False.
    """
    max_retries = 3
    for attempt in range(max_retries):
        try:
            await bot.send_message(chat_id, text, **kwargs)
            return True
        except Exception as e:
            logger.warning(f"Ошибка отправки сообщения в {chat_id} (попытка {attempt+1}/{max_retries}): {e}")
            if attempt == max_retries - 1:
                logger.error(f"Не удалось отправить сообщение в {chat_id} после {max_retries} попыток")
                return False
            await asyncio.sleep(1.5 ** (attempt + 1))
    return False