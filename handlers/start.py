
import os

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

from keyboards.inline import main_keyboard, admin_keyboard

load_dotenv()

start_router = Router()

ADMIN_ID = int(os.getenv("ADMIN_ID"))


@start_router.message(CommandStart())
async def cmd_start(message: Message):
    if message.from_user.id == ADMIN_ID:
        await message.answer(
            f"👋 Вітаю, {message.from_user.first_name}!\n\n"
            "⚙️ Ви увійшли як адміністратор.\n"
            "💅 Раді бачити вас у панелі керування салоном!",
            reply_markup=admin_keyboard()
        )
    else:
        await message.answer(
            f"🌸 Привіт, {message.from_user.first_name}!\n\n"
            "💖 Вітаємо у нашому салоні!\n"
            "✨ Оберіть дію в меню нижче:",
            reply_markup=main_keyboard()
        )
