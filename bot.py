import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database.db import init_db
from handlers.admin import router as admin_router
from handlers.dehqon import router as dehqon_router
from handlers.savdogor import router as savdogor_router
from handlers.start import router as start_router


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    )

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN .env faylida ko'rsatilmagan!")

    # Korporativ proksi SSL muammosini hal qilish
    session = AiohttpSession()
    session._connector_init["ssl"] = False

    bot = Bot(
        token=BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    await init_db()

    dp.include_router(start_router)
    dp.include_router(dehqon_router)
    dp.include_router(savdogor_router)
    dp.include_router(admin_router)

    logging.info("🚀 Ko'kdala Agro Bot ishga tushdi!")

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logging.info("Bot to'xtatildi.")


if __name__ == "__main__":
    asyncio.run(main())
