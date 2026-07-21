from aiogram import Router, Bot
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from datetime import datetime
import re
import logging

from config import OWNER_ID, MAX_USER_DAILY_BOOKINGS, MAX_GLOBAL_DAILY_BOOKINGS
from database import db
from states import BookingState, ConfirmationState, EditState
from keyboards import phone_keyboard, service_keyboard, generate_calendar, confirmation_keyboard
from utils import safe_send_message

router = Router()
logger = logging.getLogger(__name__)

# ---------- Начало записи ----------
@router.callback_query(lambda c: c.data == "booking")
async def booking_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📝 Начнём запись.\n\nВведите ваше имя:"
    )
    await state.set_state(BookingState.waiting_name)
    await callback.answer()

# ---------- Имя ----------
@router.message(BookingState.waiting_name)
async def booking_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if not name or len(name) < 2 or not re.fullmatch(r"[А-Яа-яЁёA-Za-z ]+", name):
        await message.answer("❌ Введите корректное имя (только буквы, минимум 2 символа).")
        return
    await state.update_data(name=name)
    await message.answer(
        "📱 Нажмите кнопку ниже, чтобы отправить номер телефона.",
        reply_markup=phone_keyboard
    )
    await state.set_state(BookingState.waiting_phone)

# ---------- Телефон ----------
@router.message(BookingState.waiting_phone)
async def booking_phone(message: Message, state: FSMContext):
    if message.contact:
        phone = message.contact.phone_number
    elif message.text:
        phone = message.text.strip()
    else:
        await message.answer("Пожалуйста, отправьте номер через кнопку или текстом.")
        return

    clean_phone = phone.replace(" ", "").replace("-", "")
    if not re.fullmatch(r"(\+7|8)\d{10}", clean_phone):
        await message.answer("❌ Телефон должен быть в формате:\n+79991234567 или 89991234567")
        return

    await state.update_data(phone=clean_phone)
    await message.answer(
        f"✅ Номер получен: {clean_phone}",
        reply_markup=ReplyKeyboardRemove()
    )
    await message.answer(
        "💼 Выберите услугу:",
        reply_markup=service_keyboard()
    )
    await state.set_state(BookingState.waiting_service)

# ---------- Услуга (через кнопки) ----------
@router.callback_query(BookingState.waiting_service)
async def booking_service_callback(callback: CallbackQuery, state: FSMContext):
    service = callback.data.replace("service_", "")
    if service == "Другое (введите вручную)":
        await callback.message.answer("✍️ Введите название услуги вручную:")
        await state.set_state(BookingState.waiting_service)
        await callback.answer()
        return
    await state.update_data(service=service)
    now = datetime.now()
    await callback.message.answer(
        "🗓 Выберите дату:",
        reply_markup=generate_calendar(now.year, now.month)
    )
    await state.set_state(BookingState.waiting_date)
    await callback.answer()

@router.message(BookingState.waiting_service)
async def booking_service_text(message: Message, state: FSMContext):
    service = message.text.strip()
    if len(service) < 2:
        await message.answer("❌ Укажите услугу (минимум 2 символа).")
        return
    await state.update_data(service=service)
    now = datetime.now()
    await message.answer(
        "🗓 Выберите дату:",
        reply_markup=generate_calendar(now.year, now.month)
    )
    await state.set_state(BookingState.waiting_date)

# ---------- Календарь ----------
@router.callback_query(BookingState.waiting_date)
async def calendar_handler(callback: CallbackQuery, state: FSMContext):
    data = callback.data
    if data.startswith("cal_prev_") or data.startswith("cal_next_"):
        parts = data.split("_")
        year = int(parts[2])
        month = int(parts[3])
        if data.startswith("cal_prev_"):
            if month == 1:
                year -= 1
                month = 12
            else:
                month -= 1
        else:
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1
        await callback.message.edit_reply_markup(reply_markup=generate_calendar(year, month))
        await callback.answer()
        return

    if data == "cal_ignore":
        await callback.answer()
        return

    if data.startswith("cal_day_"):
        parts = data.split("_")
        year = int(parts[2])
        month = int(parts[3])
        day = int(parts[4])
        date_str = f"{day:02d}.{month:02d}.{year}"
        now = datetime.now().date()
        selected_date = datetime(year, month, day).date()
        if selected_date < now:
            await callback.answer("Эта дата уже прошла", show_alert=True)
            return
        await state.update_data(date=date_str)
        await callback.message.edit_text(
            f"📅 Выбрана дата: {date_str}\n\nВведите время в формате:\n17:30"
        )
        await state.set_state(BookingState.waiting_time)
        await callback.answer()

# ---------- Время ----------
@router.message(BookingState.waiting_time)
async def booking_time(message: Message, state: FSMContext):
    time_str = message.text.strip()
    if not re.fullmatch(r"\d{2}\:\d{2}", time_str):
        await message.answer("❌ Используйте формат ЧЧ:ММ, например 17:30")
        return
    try:
        datetime.strptime(time_str, "%H:%M")
    except ValueError:
        await message.answer("❌ Некорректное время.")
        return

    data = await state.get_data()
    date = data.get("date")
    if not await db.is_slot_available(date, time_str):
        await message.answer(
            f"⛔ Время {time_str} уже занято. Пожалуйста, выберите другое время."
        )
        return

    await state.update_data(time=time_str)
    await show_confirmation(message, state)

# ---------- Подтверждение ----------
async def show_confirmation(message: Message, state: FSMContext):
    data = await state.get_data()
    text = (
        "📋 Проверьте данные:\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"📞 Телефон: {data.get('phone')}\n"
        f"💼 Услуга: {data.get('service')}\n"
        f"📅 Дата: {data.get('date')}\n"
        f"🕒 Время: {data.get('time')}\n\n"
        "✅ Всё верно?"
    )
    await message.answer(text, reply_markup=confirmation_keyboard())
    await state.set_state(ConfirmationState.showing)

@router.callback_query(ConfirmationState.showing, lambda c: c.data.startswith("confirm_"))
async def confirmation_handler(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = callback.data
    user_data = await state.get_data()
    user_id = callback.from_user.id

    if data == "confirm_yes":
        # Проверка лимита на пользователя
        daily_count = await db.get_user_daily_count(user_id, user_data["date"])
        if daily_count >= MAX_USER_DAILY_BOOKINGS:
            await callback.message.answer(
                f"⛔ Вы уже создали {MAX_USER_DAILY_BOOKINGS} заявок на эту дату. Больше нельзя."
            )
            await state.clear()
            await callback.answer()
            return

        # Глобальный лимит
        global_count = await db.get_global_daily_count(user_data["date"])
        if global_count >= MAX_GLOBAL_DAILY_BOOKINGS:
            await callback.message.answer(
                f"⛔ Извините, на эту дату уже достигнут лимит заявок ({MAX_GLOBAL_DAILY_BOOKINGS}). Попробуйте другую дату."
            )
            await state.clear()
            await callback.answer()
            return

        # Проверка занятости
        if not await db.is_slot_available(user_data["date"], user_data["time"]):
            await callback.message.answer(
                "⛔ К сожалению, это время уже занято. Пожалуйста, выберите другое время."
            )
            await state.set_state(BookingState.waiting_time)
            await callback.answer()
            return

        app_id = await db.add_application(
            user_id=user_id,
            name=user_data["name"],
            phone=user_data["phone"],
            service=user_data["service"],
            date=user_data["date"],
            time=user_data["time"]
        )
        text = (
            "📥 Новая запись!\n\n"
            f"👤 Имя: {user_data['name']}\n"
            f"📞 Телефон: {user_data['phone']}\n"
            f"💼 Услуга: {user_data['service']}\n"
            f"📅 Дата: {user_data['date']}\n"
            f"🕒 Время: {user_data['time']}\n"
            f"🆔 ID: {app_id}"
        )
        await safe_send_message(bot, OWNER_ID, text)
        await callback.message.answer(
            "✅ Заявка успешно создана!\n\n"
            "Ждите подтверждения от владельца."
        )
        await state.clear()
        logger.info(f"Заявка #{app_id} создана пользователем {user_id}")

    elif data == "confirm_edit":
        await callback.message.answer(
            "✏️ Выберите, что хотите изменить:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="👤 Имя", callback_data="edit_name")],
                    [InlineKeyboardButton(text="📞 Телефон", callback_data="edit_phone")],
                    [InlineKeyboardButton(text="💼 Услуга", callback_data="edit_service")],
                    [InlineKeyboardButton(text="📅 Дата", callback_data="edit_date")],
                    [InlineKeyboardButton(text="🕒 Время", callback_data="edit_time")],
                    [InlineKeyboardButton(text="🔙 Вернуться к подтверждению", callback_data="edit_back")],
                ]
            )
        )
        await state.set_state(EditState.choosing_field)

    elif data == "confirm_cancel":
        await callback.message.answer("❌ Запись отменена.")
        await state.clear()
        logger.info(f"Пользователь {user_id} отменил запись")

    await callback.answer()

# ---------- Редактирование ----------
@router.callback_query(EditState.choosing_field)
async def edit_field_choice(callback: CallbackQuery, state: FSMContext):
    field = callback.data.replace("edit_", "")
    if field == "back":
        await show_confirmation(callback.message, state)
        await state.set_state(ConfirmationState.showing)
        await callback.answer()
        return
    await state.update_data(editing_field=field)
    prompts = {
        "name": "Введите новое имя:",
        "phone": "Введите новый номер телефона (формат +79991234567 или 89991234567):",
        "service": "Введите новую услугу:",
        "date": "Введите новую дату в формате ДД.ММ.ГГГГ (например, 25.12.2025):",
        "time": "Введите новое время в формате ЧЧ:ММ (например, 17:30):",
    }
    await callback.message.answer(prompts.get(field, "Введите новое значение:"))
    state_map = {
        "name": EditState.editing_name,
        "phone": EditState.editing_phone,
        "service": EditState.editing_service,
        "date": EditState.editing_date,
        "time": EditState.editing_time,
    }
    await state.set_state(state_map[field])
    await callback.answer()

@router.message(EditState.editing_name)
async def edit_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if not name or len(name) < 2 or not re.fullmatch(r"[А-Яа-яЁёA-Za-z ]+", name):
        await message.answer("❌ Введите корректное имя (буквы, минимум 2 символа).")
        return
    await state.update_data(name=name)
    await show_confirmation(message, state)

@router.message(EditState.editing_phone)
async def edit_phone(message: Message, state: FSMContext):
    phone = message.text.strip().replace(" ", "").replace("-", "")
    if not re.fullmatch(r"(\+7|8)\d{10}", phone):
        await message.answer("❌ Неверный формат. Используйте +79991234567 или 89991234567.")
        return
    await state.update_data(phone=phone)
    await show_confirmation(message, state)

@router.message(EditState.editing_service)
async def edit_service(message: Message, state: FSMContext):
    service = message.text.strip()
    if len(service) < 2:
        await message.answer("❌ Укажите услугу (минимум 2 символа).")
        return
    await state.update_data(service=service)
    await show_confirmation(message, state)

@router.message(EditState.editing_date)
async def edit_date(message: Message, state: FSMContext):
    date_str = message.text.strip()
    try:
        datetime.strptime(date_str, "%d.%m.%Y")
    except ValueError:
        await message.answer("❌ Неверный формат. Используйте ДД.ММ.ГГГГ, например 25.12.2025")
        return
    now = datetime.now().date()
    selected = datetime.strptime(date_str, "%d.%m.%Y").date()
    if selected < now:
        await message.answer("❌ Нельзя выбрать прошедшую дату.")
        return
    await state.update_data(date=date_str)
    await show_confirmation(message, state)

@router.message(EditState.editing_time)
async def edit_time(message: Message, state: FSMContext):
    time_str = message.text.strip()
    if not re.fullmatch(r"\d{2}\:\d{2}", time_str):
        await message.answer("❌ Используйте формат ЧЧ:ММ, например 17:30")
        return
    try:
        datetime.strptime(time_str, "%H:%M")
    except ValueError:
        await message.answer("❌ Некорректное время.")
        return
    data = await state.get_data()
    date = data.get("date")
    if not await db.is_slot_available(date, time_str):
        await message.answer(f"⛔ Время {time_str} уже занято. Выберите другое.")
        return
    await state.update_data(time=time_str)
    await show_confirmation(message, state)