from aiogram import Router, Bot
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from config import OWNER_ID
from database import db
from keyboards import my_bookings_keyboard, my_detail_keyboard, main_keyboard
from utils import safe_send_message
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.callback_query(lambda c: c.data == "my_bookings")
async def show_my_bookings(callback: CallbackQuery):
    user_id = callback.from_user.id
    bookings = await db.get_user_applications(user_id)
    if not bookings:
        await callback.message.answer(
            "📭 У вас нет записей.",
            reply_markup=main_keyboard
        )
        await callback.answer()
        return
    text = "📋 Ваши записи:\n\n"
    for b in bookings:
        status_emoji = {
            "new": "🟢",
            "confirmed": "🔵",
            "canceled": "🔴",
            "canceled_by_user": "⚪"
        }.get(b["status"], "⚪")
        text += f"{status_emoji} #{b['id']} {b['date']} {b['time']} - {b['status']}\n"
    await callback.message.answer(text, reply_markup=my_bookings_keyboard(bookings))
    await callback.answer()

@router.callback_query(lambda c: c.data.startswith("my_view_"))
async def view_my_booking(callback: CallbackQuery):
    app_id = int(callback.data.split("_")[2])
    app = await db.get_application_by_id(app_id)
    if not app or app["user_id"] != callback.from_user.id:
        await callback.answer("Заявка не найдена", show_alert=True)
        return
    text = (
        f"📋 Заявка #{app['id']}\n"
        f"📅 Дата: {app['date']}\n"
        f"🕒 Время: {app['time']}\n"
        f"💼 Услуга: {app['service']}\n"
        f"📌 Статус: {app['status']}"
    )
    if app["status"] in ("new", "confirmed"):
        await callback.message.answer(text, reply_markup=my_detail_keyboard(app_id))
    else:
        await callback.message.answer(text)
    await callback.answer()

@router.callback_query(lambda c: c.data.startswith("my_cancel_confirm_"))
async def cancel_my_booking(callback: CallbackQuery, bot: Bot):
    app_id = int(callback.data.split("_")[3])
    user_id = callback.from_user.id
    app = await db.get_application_by_id(app_id)
    if not app or app["user_id"] != user_id:
        await callback.answer("Заявка не найдена", show_alert=True)
        return
    if app["status"] not in ("new", "confirmed"):
        await callback.answer("Эту заявку уже нельзя отменить", show_alert=True)
        return

    success = await db.cancel_application(app_id, user_id)
    if success:
        await callback.message.answer(f"✅ Заявка #{app_id} отменена.")
        await safe_send_message(
            bot, OWNER_ID,
            f"❌ Пользователь {user_id} отменил заявку #{app_id}.\n\n"
            f"Имя: {app['name']}\n"
            f"Телефон: {app['phone']}\n"
            f"Услуга: {app['service']}\n"
            f"Дата: {app['date']}\n"
            f"Время: {app['time']}"
        )
        await show_my_bookings(callback)
    else:
        await callback.message.answer("❌ Не удалось отменить заявку.")
    await callback.answer()

@router.callback_query(lambda c: c.data == "my_back")
async def back_to_main(callback: CallbackQuery):
    await callback.message.answer("Главное меню:", reply_markup=main_keyboard)
    await callback.answer()