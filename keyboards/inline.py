from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton, Message,  ReplyKeyboardMarkup




def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💅 Записатись на прийом")],
            [KeyboardButton(text="📋 Мої записи / Скасувати")],
            [KeyboardButton(text="ℹ️ Про нас")]
        ],
        resize_keyboard=True
    )


def cancel_booking_inline_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Скасувати цей запис", callback_data="delete_my_booking")]
        ]
    )


def servce_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💅 Манікюр з покриттям")],
            [KeyboardButton(text="🦶 Педикюр")],
            [KeyboardButton(text="✨ Зняття")],
            [KeyboardButton(text="❌ Скасувати")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def сancel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[

            [KeyboardButton(text= "Скасувати")]
        ], 
        resize_keyboard=True,
        one_time_keyboard=True
    )


def time_keyboard(busy_hours: list[str] = None):
    if busy_hours is None:
        busy_hours = []

    all_times = [
        "08:00",
        "09:00",
        "10:00",
        "11:00",
        "12:00",
        "13:00",
        "14:00",
        "15:00",
        "16:00",
        "17:00",
        "18:00",
    ]

    keyboard_buttons = []

    for time_slot in all_times:
        # Показуємо тільки вільні слоти
        if time_slot not in busy_hours:
            keyboard_buttons.append([KeyboardButton(text=time_slot)])

    keyboard_buttons.append([KeyboardButton(text="Скасувати")])

    return ReplyKeyboardMarkup(
        keyboard=keyboard_buttons, resize_keyboard=True, one_time_keyboard=True
    )


def phone_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Надіслати номер телефону", request_contact = True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def admin_keyboard():
    return ReplyKeyboardMarkup(
        keyboard = [
            [KeyboardButton(text = "👥 Усі записи / Клієнти")]
        ],
              resize_keyboard=True
    )

