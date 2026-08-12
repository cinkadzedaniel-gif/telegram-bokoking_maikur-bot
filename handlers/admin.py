from aiogram.types import CallbackQuery, Message
from aiogram import F, Router
from aiogram.filters import Command 
from keyboards.inline import admin_keyboard
from datebase import get_booking

admin_router = Router()


@admin_router.message(F.text == "👥 Усі записи / Клієнти")
async def admin_start(message: Message):
    bookings = await get_booking()

    if not bookings:
        await message.answer("📁 Наразі немає жодного активного запису.")
        return

    text = f"📋 **Усі записи ({len(bookings)}):**\n\n"

    for i, b in enumerate(bookings, 1):
        phone_str = b["phone"] if b["phone"] else "Не вказано"

        text += (
            f"**{i}. Клієнт (ID: `{b['user_id']}`)**\n"
            f"💅 Послуга: {b['service']}\n"
            f"📅 Дата: {b['date']}\n"
            f"⏰ Час: {b['time']}\n"
            f"📞 Телефон: `{phone_str}`\n"
            f"-----------------------------------\n"
        )

    await message.answer(text, parse_mode="Markdown")