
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
        await message.answer(
            "📂 <b>Список записів порожній</b>\n\n"
            "Поки що немає жодного активного запису.",
            parse_mode="HTML"
        )
        return

    text = (
        f"📋 <b>УСІ ЗАПИСИ</b>\n"
        f"👥 Кількість клієнтів: <b>{len(bookings)}</b>\n\n"
    )

    for i, b in enumerate(bookings, 1):
        phone_str = b["phone"] if b["phone"] else "Не вказано"

        text += (
            f"━━━━━━━━━━━━━━━━━━\n"
            f"👤 <b>Клієнт №{i}</b>\n"
            f"🆔 ID: <code>{b['user_id']}</code>\n"
            f"💅 Послуга: <b>{b['service']}</b>\n"
            f"📅 Дата: {b['date']}\n"
            f"🕒 Час: {b['time']}\n"
            f"📞 Телефон: <code>{phone_str}</code>\n\n"
        )

    await message.answer(text, parse_mode="HTML")
