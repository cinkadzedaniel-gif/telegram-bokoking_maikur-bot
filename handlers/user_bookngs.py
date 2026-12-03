import os

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from datebase import delete_booking, get_booking
from google_service import CALENDAR_ID, delete_event
from keyboards.inline import cancel_booking_inline_keyboard, main_keyboard
from apscheduler.schedulers.asyncio import AsyncIOScheduler


user_booking_router = Router()
ADMIN_ID = os.getenv("ADMIN_ID")


@user_booking_router.message(
    F.text.in_(["📋 Мої записи / Скасувати", "Мої записи / Скасувати"])
)
async def show_user_booking(message: Message):
    user_id = message.from_user.id
    booking = await get_booking(user_id)

    if booking:
        text = (
            "📋 <b>ВАШ ПОТОЧНИЙ ЗАПИС</b>\n\n"
            f"💅 <b>Послуга:</b> {booking['service']}\n"
            f"📅 <b>Дата:</b> {booking['date']}\n"
            f"🕒 <b>Час:</b> {booking['time']}\n\n"
            "❓ Бажаєте скасувати запис?"
        )

        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=cancel_booking_inline_keyboard(),
        )

    else:
        await message.answer(
            "📂 <b>У вас поки немає активних записів.</b>\n\n"
            "💅 Саме час обрати зручну процедуру!",
            parse_mode="HTML",
            reply_markup=main_keyboard()
        )


@user_booking_router.callback_query(F.data == "delete_my_booking")
async def delete_booking_callback(
    callback: CallbackQuery,
    scheduler: AsyncIOScheduler
):
    user_id = callback.from_user.id
    booking = await get_booking(user_id)

    if booking:
        # Отримуємо event_id залежно від типу даних booking
        if isinstance(booking, dict):
            event_id = booking.get("event_id")
        elif hasattr(booking, "event_id"):
            event_id = booking.event_id
        else:
            event_id = booking[-1]

        # 1. Видаляємо подію з Google Calendar
        if event_id and CALENDAR_ID:
            try:
                delete_event(CALENDAR_ID, event_id)
            except Exception as e:
                print(f"Помилка видалення з Google Calendar: {e}")

        # 2. Видаляємо запис із SQLite
        await delete_booking(user_id)

        # 3. Видаляємо заплановане нагадування
        try:
            scheduler.remove_job(f"reminder_{user_id}")
            print(f"Нагадування для user_id {user_id} успішно видалено")
        except Exception:
            pass

        await callback.message.edit_text(
            "✅ <b>ЗАПИС УСПІШНО СКАСОВАНО!</b>\n\n"
            "💖 Дякуємо, що повідомили нас.\n"
            "Будемо раді бачити вас знову!",
            parse_mode="HTML"
        )

    else:
        await callback.message.answer(
            "📂 У вас немає активного запису.",
            reply_markup=main_keyboard()
        )

    await callback.answer()
