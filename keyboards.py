from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from datetime import datetime, timedelta
from config import SERVICES

# ---------- Основная клавиатура ----------
main_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📅 Записаться", callback_data="booking")],
        [InlineKeyboardButton(text="📩 Связаться с владельцем", callback_data="contact")],
        [InlineKeyboardButton(text="📋 Мои записи", callback_data="my_bookings")],
        [
            InlineKeyboardButton(text="ℹ️ О боте", callback_data="about"),
            InlineKeyboardButton(text="❓ Помощь", callback_data="help"),
        ],
    ]
)

# ---------- Клавиатура для телефона ----------
phone_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Отправить номер телефона", request_contact=True)]],
    resize_keyboard=True,
    one_time_keyboard=True,
)

# ---------- Клавиатура выбора услуги ----------
def service_keyboard():
    buttons = []
    for service in SERVICES:
        buttons.append([InlineKeyboardButton(text=service, callback_data=f"service_{service}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ---------- Клавиатура подтверждения ----------
def confirmation_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_yes")],
            [InlineKeyboardButton(text="✏️ Изменить", callback_data="confirm_edit")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="confirm_cancel")],
        ]
    )

# ---------- Админские клавиатуры ----------
def admin_applications_keyboard(apps):
    buttons = []
    for app in apps[:10]:
        status_emoji = {
            "new": "🟢",
            "confirmed": "🔵",
            "canceled": "🔴",
            "canceled_by_user": "⚪"
        }.get(app["status"], "⚪")
        buttons.append([InlineKeyboardButton(
            text=f"{status_emoji} #{app['id']} {app['name']} - {app['date']} {app['time']}",
            callback_data=f"admin_view_{app['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def admin_detail_keyboard(app_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"admin_confirm_{app_id}")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{app_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")],
        ]
    )

# ---------- Клавиатура "Мои записи" ----------
def my_bookings_keyboard(bookings):
    buttons = []
    for b in bookings:
        status_emoji = {
            "new": "🟢",
            "confirmed": "🔵",
            "canceled": "🔴",
            "canceled_by_user": "⚪"
        }.get(b["status"], "⚪")
        buttons.append([InlineKeyboardButton(
            text=f"{status_emoji} #{b['id']} {b['date']} {b['time']} - {b['status']}",
            callback_data=f"my_view_{b['id']}"
        )])
    if buttons:
        buttons.append([InlineKeyboardButton(text="❌ Отменить запись", callback_data="my_cancel")])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="my_back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def my_detail_keyboard(app_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отменить запись", callback_data=f"my_cancel_confirm_{app_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="my_back")],
        ]
    )

# ---------- Календарь ----------
def generate_calendar(year: int, month: int):
    now = datetime.now()
    month_names = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
                   "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
    first_day = datetime(year, month, 1)
    last_day = (datetime(year, month + 1, 1) - timedelta(days=1)) if month < 12 else datetime(year, 12, 31)
    days_in_month = last_day.day
    start_weekday = first_day.weekday()  # 0=пн, 6=вс

    header = f"{month_names[month-1]} {year}"

    nav_buttons = [
        InlineKeyboardButton(text="◀️", callback_data=f"cal_prev_{year}_{month}"),
        InlineKeyboardButton(text=header, callback_data="cal_ignore"),
        InlineKeyboardButton(text="▶️", callback_data=f"cal_next_{year}_{month}"),
    ]

    week_days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    week_row = [InlineKeyboardButton(text=d, callback_data="cal_ignore") for d in week_days]

    rows = [week_row]
    week = []
    for _ in range(start_weekday):
        week.append(InlineKeyboardButton(text=" ", callback_data="cal_ignore"))

    for day in range(1, days_in_month + 1):
        date_obj = datetime(year, month, day)
        is_past = date_obj.date() < now.date()
        day_str = str(day)
        if is_past:
            week.append(InlineKeyboardButton(text=day_str, callback_data="cal_ignore"))
        else:
            callback_data = f"cal_day_{year}_{month}_{day:02d}"
            week.append(InlineKeyboardButton(text=day_str, callback_data=callback_data))
        if len(week) == 7:
            rows.append(week)
            week = []
    if week:
        while len(week) < 7:
            week.append(InlineKeyboardButton(text=" ", callback_data="cal_ignore"))
        rows.append(week)

    rows.append(nav_buttons)
    return InlineKeyboardMarkup(inline_keyboard=rows)