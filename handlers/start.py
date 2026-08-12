from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from keyboards.inline import main_keyboard, admin_keyboard
from dotenv import load_dotenv
import os

start_router = Router()

#ADMIN_ID = os.getenv("ADMIN_ID")

ADMIN_ID = 6891700467 #7


@start_router.message(CommandStart())
async def cmd_start(message: Message):
    if message.from_user.id == ADMIN_ID:
        await message.answer(f"Вітаю {message.from_user.first_name}!", reply_markup=admin_keyboard() )
        

    else:     
        await message.answer(
        f"Привіт {message.from_user.first_name}! Обери дію",
        reply_markup=main_keyboard(),
    )