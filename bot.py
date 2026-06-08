import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from config import BOT_TOKEN, PROXY_URL
from database import init_db, close_db
from handlers import user_router, admin_router
from middlewares import AuthMiddleware, ThrottleMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/bot.log", encoding="utf-8"),
    ]
)
logger = logging.getLogger(__name__)

os.makedirs("data", exist_ok=True)
os.makedirs("logs", exist_ok=True)


async def main() -> None:
    # init دیتابیس
    await init_db()

    session = AiohttpSession(proxy=PROXY_URL)
    bot = Bot(token=BOT_TOKEN, session=session)

    dp = Dispatcher()

    # middleware ها — ترتیب مهمه: throttle قبل از auth
    dp.message.middleware(ThrottleMiddleware())
    dp.message.middleware(AuthMiddleware())

    # router ها
    dp.include_router(admin_router)   # ادمین اول — اولویت بالاتر
    dp.include_router(user_router)

    logger.info("Bot is starting...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await close_db()
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
