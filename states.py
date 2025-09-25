from aiogram.fsm.state import State, StatesGroup

class ClipState(StatesGroup):
    waiting_for_link = State()
    waiting_for_start = State()
    waiting_for_end = State()

class ConvertState(StatesGroup):
    waiting_for_format = State()