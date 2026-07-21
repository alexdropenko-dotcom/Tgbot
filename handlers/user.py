from aiogram import Router, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from config import OWNER_ID
from keyboards import main_keyboard
from states import ContactState
from utils import safe_send_message
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("start"))
async def start_command(message: Message):
    await message.answer(
        "👋 Привет! Я бот для записи на услуги.\n\n"
        "Выберите действие:",
        reply_markup=main_keyboard
    )
    logger.info(f"Пользователь {message.from_user.id} запустил бота")

@router.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "📖 Доступные команды:\n"
        "/start - главное меню\n"
        "/help - помощь\n"
        "/info - информация о боте\n"
        "/admin - панель администратора (только для владельца)\n"
        "/export - экспорт всех заявок в CSV (только для владельца)"
    )

@router.message(Command("info"))
async def info_command(message: Message):
    await message.answer(
        "🤖 Бот для записи на услуги.\n"
        "Версия 2.0 с календарём, БД, бэкапами и лимитами.\n"
        "Разработан на aiogram 3."
    )

@router.callback_query(lambda c: c.data in ("about", "help"))
async def about_help(callback: CallbackQuery):
    if callback.data == "about":
        await callback.message.answer(
            "ℹ️ Этот бот помогает записываться на услуги.\n"
            "Все записи сохраняются в базе данных."
        )
    else:
        await callback.message.answer(
            "❓ Используйте кнопки меню или команды:\n"
            "/start, /help, /info, /admin"
        )
    await callback.answer()

@router.callback_query(lambda c: c.data == "contact")
async def contact_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("✍️ Напишите сообщение владельцу:")
    await state.set_state(ContactState.waiting_message)
    await callback.answer()

@router.message(ContactState.waiting_message)
async def contact_send(message: Message, state: FSMContext, bot: Bot):
    text = message.text or "Пользователь отправил не текст."
    await safe_send_message(
        bot, OWNER_ID,
        f"📩 Новое сообщение от {message.from_user.id}:\n\n{text}"
    )
    await message.answer("✅ Сообщение отправлено владельцу.")
    await state.clear()
    logger.info(f"Контактное сообщение от {message.from_user.id}")