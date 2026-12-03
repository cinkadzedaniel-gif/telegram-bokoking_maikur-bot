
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
            "🔔 <b>НАГАДУВАННЯ ПРО ЗАПИС!</b>\n\n"
            f"💅 Завтра у вас запис на послугу: <b>{service}</b>\n"
            f"📅 Дата: <b>{date}</b>\n"
            f"🕒 Час: <b>{time}</b>\n\n"
            "💖 Чекаємо на вас!\n"
            "Якщо плани змінилися, будь ласка, скасуйте запис у меню."
        )

        await bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode="HTML"
        )

    except Exception as e:
        print(f"Не вдалося надіслати нагадування користувачу {user_id}: {e}")


class Booking(StatesGroup):
    waiting_for_service = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_number = State()


@booking_router.message(F.text.in_(["❌ Скасувати", "Скасувати"]), State("*"))
async def cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()

    if current_state is None:
        return

    await state.clear()

    await message.answer(
        "❌ Запис скасовано.\n\n"
        "🏠 Ви повернулися до головного меню.",
        reply_markup=main_keyboard()
    )


@booking_router.message(F.text.in_(["💅 Записатись на прийом", "Записатись на прийом"]))
async def start_registration(message: Message, state: FSMContext):
    await state.set_state(Booking.waiting_for_service)

    await message.answer(
        "💅 <b>Запис на прийом</b>\n\n"
        "✨ Оберіть послугу, яку бажаєте отримати:",
        reply_markup=servce_keyboard(),
        parse_mode="HTML"
    )


@booking_router.message(Booking.waiting_for_service)
async def waiting_service(message: Message, state: FSMContext):
    service = message.text

    await state.update_data(service=service)
    await state.set_state(Booking.waiting_for_date)

    calendar_keyboard = await SimpleCalendar().start_calendar()

    await message.answer(
        "📅 <b>Оберіть дату прийому</b>\n\n"
        "Будь ласка, виберіть зручний для вас день:",
        reply_markup=calendar_keyboard,
        parse_mode="HTML"
    )


@booking_router.callback_query(
    SimpleCalendarCallback.filter(),
    StateFilter(Booking.waiting_for_date)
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

        await state.set_state(Booking.waiting_for_time)

        await callback.message.answer(
            f"📅 Ви обрали дату: <b>{date_str}</b>\n\n"
            "🕒 Тепер оберіть вільний час:",
            reply_markup=time_keyboard(busy_hours=busy_hours),
            parse_mode="HTML"
        )


@booking_router.message(Booking.waiting_for_time)
async def waiting_time(message: Message, state: FSMContext):
    time_str = message.text.replace("🕒 ", "").strip()

    await state.update_data(time=time_str)
    await state.set_state(Booking.waiting_for_number)

    await message.answer(
        "📱 <b>Залишився останній крок!</b>\n\n"
        "Надішліть свій номер телефону, щоб майстер міг "
        "зв'язатися з вами та підтвердити бронювання.",
        reply_markup=phone_keyboard(),
        parse_mode="HTML"
    )


@booking_router.message(Booking.waiting_for_number)
async def waiting_number(
    message: Message,
    state: FSMContext,
    scheduler: AsyncIOScheduler
):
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
            "❌ Некоректний формат дати або часу.\n\n"
            "🕒 Будь ласка, оберіть час із кнопок нижче:",
            reply_markup=time_keyboard(busy_hours=busy_hours)
        )

        await state.set_state(Booking.waiting_for_time)
        return

    await message.answer(
        "⏳ <b>Обробляємо ваше бронювання...</b>\n"
        "📅 Перевіряємо та додаємо запис у календар.",
        parse_mode="HTML"
    )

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
            description=(
                f"Клієнт: {client_name}\n"
                f"Telegram: {username}\n"
                f"Номер телефону: {phone}"
            ),
            start_time=start_datetime,
            duration_minutes=60,
        )

        # 2. Зберігаємо запис у базу даних
        await add_booking(
            user_id=message.from_user.id,
            name=client_name,
            service=service,
            date=date_str,
            time=time_str,
            phone=phone,
            event_id=event_id,
        )

        # 3. Плануємо нагадування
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

        # Повідомлення клієнту
        text_for_user = (
            "🎉 <b>ЗАЯВКУ УСПІШНО ОФОРМЛЕНО!</b>\n\n"
            f"💅 Послуга: <b>{service}</b>\n"
            f"📅 Дата: <b>{date_str}</b>\n"
            f"🕒 Час: <b>{time_str}</b>\n\n"
            "💖 Дякуємо за довіру!\n"
            "🔔 Нагадування надійде за день до прийому."
        )

        await message.answer(
            text_for_user,
            parse_mode="HTML",
            reply_markup=main_keyboard()
        )

        # Повідомлення адміністратору
        text_for_admin = (
            "🔔 <b>НОВИЙ ЗАПИС У КАЛЕНДАРІ!</b>\n\n"
            f"👤 <b>Клієнт:</b> {client_name} ({username})\n"
            f"🆔 <b>Telegram ID:</b> <code>{message.from_user.id}</code>\n"
            f"📞 <b>Телефон:</b> <code>{phone}</code>\n"
            f"💅 <b>Послуга:</b> {service}\n"
            f"📅 <b>Дата:</b> {date_str}\n"
            f"🕒 <b>Час:</b> {time_str}\n"
        )

        admin_id_to_use = ADMIN_ID or os.getenv("ADMIN_ID")

        if admin_id_to_use:
            await message.bot.send_message(
                chat_id=int(admin_id_to_use),
                text=text_for_admin,
                parse_mode="HTML",
            )

    except Exception as e:
        print(f"Помилка створення події: {e}")

        await message.answer(
            "❌ <b>Не вдалося оформити запис.</b>\n\n"
            "Будь ласка, спробуйте ще раз або зв'яжіться з майстром.",
            parse_mode="HTML",
            reply_markup=main_keyboard()
        )

        await state.clear()
        return

    await state.clear()
