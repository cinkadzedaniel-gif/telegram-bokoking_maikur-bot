import os

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from datebase import delete_booking, get_booking
from google_service import CALENDAR_ID, delete_event
from keyboards.inline import cancel_booking_inline_keyboard, main_keyboard
from apscheduler.schedulers.asyncio import AsyncIOScheduler  

user_booking_router = Router()
ADMIN_ID = os.getenv("ADMIN_ID")


@user_booking_router.message(F.text == "Мої записи / Скасувати")
async def show_user_booking(message: Message):
    user_id = message.from_user.id
    booking = await get_booking(user_id)

    if booking:
        text = (
            "📅 **Ваш поточний запис:**\n\n"
            f"💅 **Послуга:** {booking['service']}\n"
            f"📆 **Дата:** {booking['date']}\n"
            f"⏰ **Час:** {booking['time']}\n\n"
            "Бажаєте скасувати?"
        )
        await message.answer(
            text,
            parse_mode="Markdown",
            reply_markup=cancel_booking_inline_keyboard(),
        )
    else:
        await message.answer(
            "У вас немає активних записів", reply_markup=main_keyboard()
        )

@user_booking_router.callback_query(F.data == "delete_my_booking")
async def delete_booking_callback(callback: CallbackQuery, scheduler: AsyncIOScheduler):
    user_id = callback.from_user.id
    booking = await get_booking(user_id)

    if booking:
        # Отримуємо event_id залежно від типу даних booking:
        if isinstance(booking, dict):
            event_id = booking.get("event_id")
        elif hasattr(booking, "event_id"):
            event_id = booking.event_id
        else:
            # Якщо це tuple з БД, вкажи правильний індекс колонки event_id (наприклад, -1 або 6)
            event_id = booking[-1]

        # 1. Видаляємо з Google Calendar
        if event_id and CALENDAR_ID:
            try:
                delete_event(CALENDAR_ID, event_id)
            except Exception as e:
                print(f"Помилка видалення з Google Calendar: {e}")

        # 2. Видаляємо з бази SQLite
        await delete_booking(user_id)

        # 3. Видаляємо заплановане нагадування з APScheduler
        try:
            scheduler.remove_job(f"reminder_{user_id}")
            print(f"Нагадування для user_id {user_id} успішно видалено")
        except Exception:
            pass  # Якщо нагадування не було або воно вже спрацювало

        await callback.message.edit_text("Запис успішно скасовано!")
    else:
        await callback.message.answer("У вас немає активного запису.")

    await callback.answer()