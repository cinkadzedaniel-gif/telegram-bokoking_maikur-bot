
from aiogram.types import Message
from aiogram import F, Router

from keyboards.inline import main_keyboard

pro_router = Router()


@pro_router.message(F.text.in_(["ℹ️ Про нас", "Про нас"]))
async def information(message: Message):

    text = (
        "💅 <b>ПРО НАС</b>\n\n"
        "📍 <b>Наша адреса:</b>\n"
        "м. Київ, вул. Шевченка, 12\n\n"
        "📞 <b>Телефон майстра:</b>\n"
        "+380 (98) 376 88 28\n\n"
        "✈️ <b>Telegram:</b>\n"
        "@Shevchenkoolena\n\n"
        "📸 <b>Instagram:</b>\n"
        "@SuperSalon10\n\n"
        "💖 Будемо раді бачити вас!"
    )

    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=main_keyboard()
    )
