import asyncio
import os

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv 

load_dotenv()

from handlers.booking import booking_router
from handlers.start import start_router
from handlers.user_bookngs import user_booking_router
from handlers.admin import admin_router
from handlers.pro_nas import pro_router
from datebase import init_db
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import zoneinfo 
from aiohttp import web


TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

scheduler = AsyncIOScheduler(timezone = "Europe/Kyiv")

# Підключаємо роутери
dp["scheduler"] = scheduler


dp.include_router(pro_router)
dp.include_router(start_router)
dp.include_router(admin_router)
dp.include_router(booking_router)
dp.include_router(user_booking_router)




# 1. Створюємо простий веб-сервер для "обману" Render
async def handle(request):
    return web.Response(text="Bot is live!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    
    # Render передає номер порту через змінну оточення PORT (за замовчуванням 10000)
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()



    # Запускаємо веб-сервер паралельно з ботом
   



async def main():
    print("Бот запустився!")

    scheduler.start()


    await bot.delete_webhook(drop_pending_updates=True)
    await init_db() 
    await start_web_server()
    print("Веб-сервер запущено для Render!")
    await dp.start_polling(bot)



if __name__ == "__main__":
    asyncio.run(main())