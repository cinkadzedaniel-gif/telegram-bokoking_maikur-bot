from aiogram.types import CallbackQuery, Message
from aiogram import F, Router
from keyboards.inline import main_keyboard

pro_router = Router()

@pro_router.message(F.text == "Про нас")
async def information(message: Message):

    text = (
        "Адреса: м.Київ вул.Шевченка 12\n\n"
        "Номер телефону майстра: +380 (98) 376 88 28\n\n"
        "Telegram: @Shevchenko_Olena \n\n"
        "Instagram: @SuperSalon10 \n\n"
    )

    await message.answer(text, parse_mode="Markdown", reply_markup=main_keyboard())