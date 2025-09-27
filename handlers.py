import os
import uuid
from aiogram import Router, F
from aiogram.types import (
    Message, InlineKeyboardMarkup, InlineKeyboardButton,
    FSInputFile, CallbackQuery
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from utils import parse_timecode, download_youtube, cut_video, convert_audio

router = Router()
DOWNLOADS = "downloads"
os.makedirs(DOWNLOADS, exist_ok=True)


class ClipState(StatesGroup):
    waiting_for_link = State()
    waiting_for_file = State()
    waiting_for_start = State()
    waiting_for_end = State()
    waiting_for_format = State()


# ========== YouTube Лінк ==========
@router.message(F.text.startswith("http"))
async def handle_link(message: Message, state: FSMContext):
    """Отримуємо посилання на YouTube"""
    await state.update_data(link=message.text.strip())
    await message.answer("🔗 Посилання отримано.\nВведіть час початку фрагменту (наприклад 0:10):")
    await state.set_state(ClipState.waiting_for_start)


# ========== Відео/Документ ==========
@router.message(F.video | F.document)
async def handle_file(message: Message, state: FSMContext):
    """Отримуємо файл напряму"""
    file = message.video or message.document
    uid = uuid.uuid4().hex[:8]
    input_filename = f"{message.from_user.id}_{uid}.mp4"
    input_path = os.path.join(DOWNLOADS, input_filename)

    await message.answer("⏳ Завантажую файл...")
    await message.bot.download(file, destination=input_path)

    await state.update_data(input_path=input_path)
    await message.answer("✍️ Вкажи час початку (наприклад 0:30 або 1:02:05):")
    await state.set_state(ClipState.waiting_for_start)


# ========== START ==========
@router.message(ClipState.waiting_for_start)
async def handle_start(message: Message, state: FSMContext):
    """Обробляємо час початку"""
    start = parse_timecode(message.text.strip())
    if start is None:
        await message.answer("❌ Невірний формат. Наприклад: 0:30 або 1:02:05")
        return

    await state.update_data(start=start)
    await message.answer("✅ Старт збережено.\nВведіть час кінця фрагменту (наприклад 0:41):")
    await state.set_state(ClipState.waiting_for_end)


# ========== END ==========
@router.message(ClipState.waiting_for_end)
async def handle_end(message: Message, state: FSMContext):
    """Обробляємо час кінця, завантажуємо та обрізаємо"""
    end = parse_timecode(message.text.strip())
    if end is None:
        await message.answer("❌ Невірний формат. Наприклад: 0:41 або 1:05:10")
        return

    data = await state.get_data()
    start = data.get("start")
    link = data.get("link")
    input_path = data.get("input_path")

    # унікальні імена
    uid = uuid.uuid4().hex[:8]
    output_filename = f"{message.from_user.id}_{uid}_clip.mp4"
    output_path = os.path.join(DOWNLOADS, output_filename)

    if link:  # якщо це YouTube
        await message.answer("⏳ Завантажую відео...")
        input_filename = f"{message.from_user.id}_{uid}.mp4"
        input_path = os.path.join(DOWNLOADS, input_filename)
        await download_youtube(link, input_filename)

    await message.answer("✂️ Обрізаю фрагмент...")
    cut_video(input_path, start, end, output_path)

    # зберігаємо шлях
    await state.update_data(last_video=output_path)

    # клавіатура для аудіо
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎵 MP3", callback_data="convert_mp3"),
            InlineKeyboardButton(text="🎶 M4A", callback_data="convert_m4a")
        ]
    ])

    video_file = FSInputFile(output_path)
    await message.answer_video(video=video_file, caption="🎬 Готово! Обери формат для аудіо:", reply_markup=kb)

    await state.update_data(video_path=output_path)
    await state.set_state(ClipState.waiting_for_format)

    # очистка
    await state.update_data(start=None, end=None, link=None, input_path=None)


# ========== КОНВЕРТ ==========
@router.callback_query(F.data.startswith("convert_"))
async def handle_convert(call: CallbackQuery, state: FSMContext):
    await call.answer()
    format = call.data.split("_")[1]  # mp3/m4a

    data = await state.get_data()
    video_path = data.get("last_video")
    if not video_path or not os.path.exists(video_path):
        await call.message.answer("❌ Відео не знайдено для конвертації.")
        return

    audio_path = video_path.rsplit(".", 1)[0] + f".{format}"

    await call.message.answer("⏳ Конвертую в аудіо...")
    convert_audio(video_path, audio_path, format)

    audio_file = FSInputFile(audio_path)
    await call.message.answer_document(audio_file, caption=f"✅ Готово! Формат: {format.upper()}")


def register_handlers(dp):
    dp.include_router(router)
