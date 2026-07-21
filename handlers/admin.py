import csv
import io
from aiogram import Router, Bot
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import Command
from datetime import datetime
from config import OWNER_ID
from database import db
from keyboards import admin_applications_keyboard, admin_detail_keyboard
from utils import safe_send_message
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("admin"))
async def admin_command(message: Message):
    if message.from_user.id != OWNER_ID:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    await show_admin_panel(message)

@router.message(Command("export"))
async def export_applications(message: Message):
    if message.from_user.id != OWNER_ID:
        await message.answer("⛔ Нет прав.")
        return
    apps = await db.get_all_applications()
    if not apps:
        await message.answer("📭 Нет заявок для экспорта.")
        return

    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow(["ID", "User ID", "Имя", "Телефон", "Услуга", "Дата", "Время", "Статус", "Создана"])
    for app in apps:
        writer.writerow([
            app["id"], app["user_id"], app["name"], app["phone"],
            app["service"], app["date"], app["time"], app["status"], app["created_at"]
        ])
    filename = f"bookings_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    file_data = output.getvalue().encode('utf-8-sig')
    document = BufferedInputFile(file_data, filename=filename)
    await message.answer_document(document, caption="📊 Экспорт всех заявок")

async def show_admin_panel(message: Message):
    apps = await db.get_applications(limit=10)
    if not apps:
        await message.answer("📭 Нет заявок.")
        return
    text = "📋 Последние заявки:\n\n"
    for app in apps:
        status_emoji = {
            "new": "🟢",
            "confirmed": "🔵",
            "canceled": "🔴",
            "canceled_by_user": "⚪"
        }.get(app["status"], "⚪")
        text += f"{status_emoji} #{app['id']} {app['name']} - {app['date']} {app['time']} (статус: {app['status']})\n"
    await message.answer(text, reply_markup=admin_applications_keyboard(apps))

@router.callback_query(lambda c: c.data.startswith("admin_view_"))
async def admin_view(callback: CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("⛔ Нет прав", show_alert=True)
        return
    app_id = int(callback.data.split("_")[2])
    app = await db.get_application_by_id(app_id)
    if not app:
        await callback.message.answer("❌ Заявка не найдена.")
        await callback.answer()
        return
    text = (
        f"🆔 Заявка #{app['id']}\n"
        f"👤 Имя: {app['name']}\n"
        f"📞 Телефон: {app['phone']}\n"
        f"💼 Услуга: {app['service']}\n"
        f"📅 Дата: {app['date']}\n"
        f"🕒 Время: {app['time']}\n"
        f"📌 Статус: {app['status']}\n"
        f"📅 Создана: {app['created_at']}"
    )
    await callback.message.answer(text, reply_markup=admin_detail_keyboard(app_id))
    await callback.answer()

@router.callback_query(lambda c: c.data.startswith("admin_confirm_"))
async def admin_confirm(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("⛔ Нет прав", show_alert=True)
        return
    app_id = int(callback.data.split("_")[2])
    app = await db.get_application_by_id(app_id)
    if not app:
        await callback.message.answer("❌ Заявка не найдена.")
        await callback.answer()
        return
    await db.update_status(app_id, "confirmed")
    # Уведомление пользователю
    if app["user_id"]:
        await safe_send_message(
            bot, app["user_id"],
            f"✅ Ваша запись подтверждена!\n\n"
            f"📅 Дата: {app['date']}\n"
            f"🕒 Время: {app['time']}\n"
            f"💼 Услуга: {app['service']}"
        )
    await callback.message.answer(f"✅ Заявка #{app_id} подтверждена. Пользователь уведомлён.")
    await show_admin_panel(callback.message)
    await callback.answer()

@router.callback_query(lambda c: c.data.startswith("admin_cancel_"))
async def admin_cancel(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("⛔ Нет прав", show_alert=True)
        return
    app_id = int(callback.data.split("_")[2])
    app = await db.get_application_by_id(app_id)
    if not app:
        await callback.message.answer("❌ Заявка не найдена.")
        await callback.answer()
        return
    await db.update_status(app_id, "canceled")
    if app["user_id"]:
        await safe_send_message(
            bot, app["user_id"],
            f"❌ Ваша запись отменена администратором.\n\n"
            f"📅 Дата: {app['date']}\n"
            f"🕒 Время: {app['time']}"
        )
    await callback.message.answer(f"❌ Заявка #{app_id} отменена. Пользователь уведомлён.")
    await show_admin_panel(callback.message)
    await callback.answer()

@router.callback_query(lambda c: c.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("⛔ Нет прав", show_alert=True)
        return
    await show_admin_panel(callback.message)
    await callback.answer()