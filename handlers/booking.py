from datetime import datetime, timedelta
import os
import zoneinfo

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram_calendar import SimpleCalendar, SimpleCalendarCallback
from apscheduler.schedulers.asyncio import AsyncIOScheduler  

from datebase import add_booking
from google_service import CALENDAR_ID, create_event, get_busy_hours
from keyboards.inline import main_keyboard, servce_keyboard, time_keyboard, phone_keyboard

booking_router = Router()

ADMIN_ID = os.getenv("ADMIN_ID")


async def send_reminder(bot, user_id: int, service: str, date: str, time: str):
    try:
        text = (
            "🔔 **НАГАДУВАННЯ ПРО ЗАПИС!**\n\n"
            f"Завтра у вас запис на послугу: **{service}**\n"
            f"📆 Дата: **{date}**\n"
            f"⏰ Час: **{time}**\n\n"
            "Чекаємо на вас! Якщо плани змінилися, будь ласка, скасуйте запис у меню."
        )

        await bot.send_message(chat_id=user_id, text=text, parse_mode="Markdown")

    except Exception as e:
        print(f"Не вдалося надіслати нагадування користувачу {user_id}: {e}")


class Booking(StatesGroup):
    waiting_for_service = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_number = State()


@booking_router.message(F.text.lower() == "скасувати", State("*"))
async def cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        return

    await state.clear()
    await message.answer("Запис скасовано", reply_markup=main_keyboard())


@booking_router.message(F.text == "Записатись на прийом")
async def start_registration(message: Message, state: FSMContext):
    await state.set_state(Booking.waiting_for_service)
    await message.answer(
        "Оберіть яку послугу бажаєте:", reply_markup=servce_keyboard()
    )


@booking_router.message(Booking.waiting_for_service)
async def waiting_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await state.set_state(Booking.waiting_for_date)
    calendar_keyboard = await SimpleCalendar().start_calendar()
    await message.answer(
        "Оберіть дату прийому", reply_markup=calendar_keyboard
    )


@booking_router.callback_query(
    SimpleCalendarCallback.filter(), StateFilter(Booking.waiting_for_date)
)
async def process_date(
    callback: CallbackQuery,
    callback_data: SimpleCalendarCallback,
    state: FSMContext,
):
    calendar = SimpleCalendar()
    selected, date = await calendar.process_selection(callback, callback_data)

    if selected:
        date_str = date.strftime("%Y-%m-%d")
        await state.update_data(date=date_str)

        busy_hours = get_busy_hours(date_str)

        # Переходимо у стан очікування ЧАСУ
        await state.set_state(Booking.waiting_for_time)

        await callback.message.answer(
            f"Ви обрали дату: {date_str}\nОберіть вільний час:",
            reply_markup=time_keyboard(busy_hours=busy_hours),
        )


@booking_router.message(Booking.waiting_for_time)
async def waiting_time(message: Message, state: FSMContext):
    # Зберігаємо обраний ЧАС
    await state.update_data(time=message.text)
    
    # Переходимо у стан очікування НОМЕРУ
    await state.set_state(Booking.waiting_for_number)
    await message.answer(
        "Задля того щоб майстер зв'язався з вами для перевірки бронювання, надішліть свій номер",
        reply_markup=phone_keyboard(),
    )


@booking_router.message(Booking.waiting_for_number)
async def waiting_number(
    message: Message, state: FSMContext, scheduler: AsyncIOScheduler
):
    # Зберігаємо НОМЕР ТЕЛЕФОНУ (з контакту або тексту)
    phone_number = message.contact.phone_number if message.contact else message.text
    await state.update_data(phone=phone_number)

    user_data = await state.get_data()
    service = user_data.get("service")
    date_str = user_data.get("date")
    time_str = user_data.get("time")
    phone = user_data.get("phone")

    tz = zoneinfo.ZoneInfo("Europe/Kyiv")

    try:
        start_datetime = datetime.strptime(
            f"{date_str} {time_str}", "%Y-%m-%d %H:%M"
        ).replace(tzinfo=tz)
    except (ValueError, TypeError):
        busy_hours = get_busy_hours(date_str) if date_str else []
        await message.answer(
            "❌ Некоректний формат часу або час введено неправильно.\nБудь ласка, оберіть час із кнопок нижче:",
            reply_markup=time_keyboard(busy_hours=busy_hours),
        )
        # Повертаємо стан вибору часу, якщо була помилка
        await state.set_state(Booking.waiting_for_time)
        return

    await message.answer("⏳ Записуємо вас у календар...")

    try:
        client_name = message.from_user.full_name
        username = (
            f"@{message.from_user.username}"
            if message.from_user.username
            else "немає username"
        )

        # 1. Створюємо подію у Google Календарі
        calendar_id_to_use = CALENDAR_ID or os.getenv("CALENDAR_ID")
        
        event_id = create_event(
            calendar_id=calendar_id_to_use,
            summary=f"{service}: {client_name}",
            description=f"Клієнт: {client_name}\nTelegram: {username}\nНомер телефону: {phone}",
            start_time=start_datetime,
            duration_minutes=60,
        )

        # 2. Зберігаємо у базу даних (без параметра name)
        await add_booking(
            user_id=message.from_user.id,
            name=client_name,
            service=service,
            date=date_str,
            time=time_str,
            phone=phone,
            event_id=event_id,
        )

        # 3. Плануємо нагадування у календарі
        reminder_datetime = start_datetime - timedelta(days=1)
        now = datetime.now(tz=tz)

        if reminder_datetime > now:
            scheduler.add_job(
                send_reminder,
                trigger="date",
                run_date=reminder_datetime,
                kwargs={
                    "bot": message.bot,
                    "user_id": message.from_user.id,
                    "service": service,
                    "date": date_str,
                    "time": time_str,
                },
                id=f"reminder_{message.from_user.id}",
                replace_existing=True,
            )
            print(f"Нагадування успішно заплановано на: {reminder_datetime}")

        text_for_user = (
            "🎉 **Заявку успішно оформлено!**\n\n"
            f"📌 Послуга: {service}\n"
            f"📅 Дата: {date_str}\n"
            f"⏰ Час: {time_str}\n\n"
            "Чекаємо на вас! (Нагадування надійде за день до прийому)"
        )
        await message.answer(
            text_for_user, parse_mode="Markdown", reply_markup=main_keyboard()
        )

        text_for_admin = (
            "🔔 **НОВИЙ ЗАПИС У КАЛЕНДАРІ!**\n\n"
            f"👤 **Клієнт:** {client_name} ({username})\n"
            f"🆔 **Номер телефону:** `{phone}`\n"
            f"💅 **Послуга:** {service}\n"
            f"📅 **Дата:** {date_str}\n"
            f"⏰ **Час:** {time_str}\n"
        )

        admin_id_to_use = ADMIN_ID or os.getenv("ADMIN_ID")
        if admin_id_to_use:
            await message.bot.send_message(
                chat_id=int(admin_id_to_use),
                text=text_for_admin,
                parse_mode="Markdown",
            )

    except Exception as e:
        print(f"Помилка створення події: {e}")
        return 
        #await message.answer(
            #"Виникла помилка під час запису в календар.",
           # reply_markup=main_keyboard(),
        #)

    await state.clear()