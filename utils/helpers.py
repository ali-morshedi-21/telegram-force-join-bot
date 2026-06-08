import os
import logging
from aiogram.types import FSInputFile
from config import RESPONSES

logger = logging.getLogger(__name__)


def find_response(text: str) -> dict | None:
    text_lower = text.lower().strip()
    for item in RESPONSES:
        for kw in item["keywords"]:
            if kw.lower() in text_lower:
                return item
    return None


async def send_response(bot, chat_id: int, item: dict, keyboard=None) -> None:
    from utils.keyboards import response_keyboard
    kb = keyboard or response_keyboard(item.get("buttons"))

    if item.get("file"):
        if not os.path.exists(item["file"]):
            await bot.send_message(chat_id=chat_id, text="⚠️ فایل پیدا نشد. با ادمین تماس بگیرید.")
            logger.error("File not found: %s", item["file"])
            return
        if item.get("text"):
            await bot.send_message(chat_id=chat_id, text=item["text"])
        file = FSInputFile(item["file"])
        await bot.send_document(
            chat_id=chat_id,
            document=file,
            caption=item.get("caption") or "",
            reply_markup=kb,
        )
    else:
        if item.get("text"):
            await bot.send_message(chat_id=chat_id, text=item["text"], reply_markup=kb)
