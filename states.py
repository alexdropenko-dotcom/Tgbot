from aiogram.fsm.state import State, StatesGroup

class BookingState(StatesGroup):
    waiting_name = State()
    waiting_phone = State()
    waiting_service = State()
    waiting_date = State()
    waiting_time = State()

class ContactState(StatesGroup):
    waiting_message = State()

class ConfirmationState(StatesGroup):
    showing = State()

class EditState(StatesGroup):
    choosing_field = State()
    editing_name = State()
    editing_phone = State()
    editing_service = State()
    editing_date = State()
    editing_time = State()

class MyBookingsState(StatesGroup):
    viewing = State()