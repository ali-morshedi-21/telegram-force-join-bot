import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatMemberStatus
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
)
from aiogram.exceptions import TelegramBadRequest
from config import BOT_TOKEN, CHANNELS, FILE_PATH, FILE_CAPTION, WELCOME_MESSAGE

# ─── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ─── Bot & Dispatcher ────────────────────────────────────────────────────────
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# ─── Helper: check membership in ALL channels ────────────────────────────────
async def check_all_channels(user_id: int) -> list[dict]:
    """
    Returns a list of channels the user has NOT joined yet.
    Each item: {"title": ..., "username": ..., "invite_link": ...}
    """
    not_joined = []
    for ch in CHANNELS:
        try:
            member = await bot.get_chat_member(chat_id=ch["id"], user_id=user_id)
            if member.status in (
                ChatMemberStatus.LEFT,
                ChatMemberStatus.KICKED,
                ChatMemberStatus.RESTRICTED,
            ):
                not_joined.append(ch)
        except TelegramBadRequest as e:
            logger.warning("Could not check channel %s: %s", ch["id"], e)
            # If bot is not admin or channel not found, skip gracefully
    return not_joined


# ─── Helper: build "join channels" keyboard ──────────────────────────────────
def join_keyboard(not_joined: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for ch in not_joined:
        label = f"📢 {ch['title']}"
        url = ch.get("invite_link") or f"https://t.me/{ch['username'].lstrip('@')}"
        buttons.append([InlineKeyboardButton(text=label, url=url)])
    buttons.append(
        [InlineKeyboardButton(text="✅ عضو شدم، بررسی کن", callback_data="check_join")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─── Helper: send the file to user ───────────────────────────────────────────
async def send_file(message: Message | CallbackQuery) -> None:
    target = message if isinstance(message, Message) else message.message
    chat_id = target.chat.id

    if not os.path.exists(FILE_PATH):
        await target.answer("⚠️ فایل مورد نظر پیدا نشد. لطفاً با ادمین تماس بگیرید.")
        logger.error("File not found: %s", FILE_PATH)
        return

    file = FSInputFile(FILE_PATH)
    await bot.send_document(
        chat_id=chat_id,
        document=file,
        caption=FILE_CAPTION,
    )


# ─── /start handler ──────────────────────────────────────────────────────────
@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user_id = message.from_user.id
    not_joined = await check_all_channels(user_id)

    if not_joined:
        text = (
            "👋 سلام!\n\n"
            "برای دریافت فایل، ابتدا باید در کانال‌های زیر عضو شوی:\n\n"
        )
        for ch in not_joined:
            text += f"• {ch['title']}\n"
        text += "\nبعد از عضویت، روی دکمه «✅ عضو شدم، بررسی کن» بزن."
        await message.answer(text, reply_markup=join_keyboard(not_joined))
    else:
        await message.answer(WELCOME_MESSAGE)
        await send_file(message)


# ─── Callback: user clicked "I joined" ───────────────────────────────────────
@dp.callback_query(F.data == "check_join")
async def callback_check_join(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    not_joined = await check_all_channels(user_id)

    if not_joined:
        text = (
            "❌ هنوز در همه کانال‌ها عضو نشدی!\n\n"
            "کانال‌های باقی‌مانده:\n\n"
        )
        for ch in not_joined:
            text += f"• {ch['title']}\n"
        text += "\nبعد از عضویت دوباره بررسی کن."
        await callback.answer("هنوز عضو نشدی! 🚫", show_alert=True)
        try:
            await callback.message.edit_reply_markup(
                reply_markup=join_keyboard(not_joined)
            )
        except TelegramBadRequest:
            pass
    else:
        await callback.answer("✅ عضویت تأیید شد!", show_alert=True)
        try:
            await callback.message.delete()
        except TelegramBadRequest:
            pass
        await callback.message.answer(WELCOME_MESSAGE)
        await send_file(callback)


# ─── Main ────────────────────────────────────────────────────────────────────
async def main() -> None:
    logger.info("Bot is starting...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
