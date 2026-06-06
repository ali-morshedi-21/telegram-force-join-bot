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
from aiogram.client.session.aiohttp import AiohttpSession
from config import (
    BOT_TOKEN, CHANNELS, RESPONSES, DEFAULT_RESPONSE, DEFAULT_BUTTONS,DEEP_LINK_FILES,
    NOT_JOINED_MESSAGE, FIRST_JOIN_MESSAGE, PROXY_URL
)
from aiogram.filters import CommandStart
from aiogram.filters.command import CommandObject 

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

dp = Dispatcher()
bot: Bot = None
confirmed_users: set[int] = set()


# ─── Helper: چک عضویت ────────────────────────────────────────────────────────
async def check_all_channels(user_id: int) -> list[dict]:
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
    return not_joined


# ─── Helper: کیبورد عضویت اجباری ─────────────────────────────────────────────
def join_keyboard(not_joined: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for ch in not_joined:
        url = ch.get("invite_link") or f"https://t.me/{ch['username'].lstrip('@')}"
        buttons.append([InlineKeyboardButton(text=f"📢 {ch['title']}", url=url)])
    buttons.append(
        [InlineKeyboardButton(text="✅ عضو شدم، بررسی کن", callback_data="check_join")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─── Helper: ساخت کیبورد از config ──────────────────────────────────────────
def build_keyboard(buttons_config: list[list[dict]] | None) -> InlineKeyboardMarkup | None:
    if not buttons_config:
        return None
    rows = []
    for row in buttons_config:
        btn_row = []
        for btn in row:
            btn_row.append(
                InlineKeyboardButton(
                    text=btn["label"],
                    callback_data=f"kw:{btn['keyword']}",
                )
            )
        rows.append(btn_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─── Helper: پیدا کردن پاسخ مناسب ───────────────────────────────────────────
def find_response(text: str) -> dict | None:
    text_lower = text.lower().strip()
    for item in RESPONSES:
        for kw in item["keywords"]:
            if kw.lower() in text_lower:
                return item
    return None


# ─── Helper: ارسال پاسخ ──────────────────────────────────────────────────────
async def send_response(chat_id: int, item: dict) -> None:
    keyboard = build_keyboard(item.get("buttons"))

    if item.get("file"):
        if not os.path.exists(item["file"]):
            await bot.send_message(chat_id=chat_id, text="⚠️ فایل پیدا نشد. با ادمین تماس بگیرید.")
            logger.error("File not found: %s", item["file"])
            return
        # اگه هم متن هم فایل داریم، اول متن بفرست بعد فایل
        if item.get("text"):
            await bot.send_message(chat_id=chat_id, text=item["text"])
        file = FSInputFile(item["file"])
        await bot.send_document(
            chat_id=chat_id,
            document=file,
            caption=item.get("caption") or "",
            reply_markup=keyboard,
        )
    else:
        # فقط متن
        if item.get("text"):
            await bot.send_message(
                chat_id=chat_id,
                text=item["text"],
                reply_markup=keyboard,
            )


# ─── Helper: gate check ──────────────────────────────────────────────────────
async def gate_check(message: Message) -> bool:
    user_id = message.from_user.id
    not_joined = await check_all_channels(user_id)

    if not_joined:
        confirmed_users.discard(user_id)
        text = NOT_JOINED_MESSAGE
        for ch in not_joined:
            text += f"• {ch['title']}\n"
        text += "\nبعد از عضویت، روی دکمه بزن."
        await message.answer(text, reply_markup=join_keyboard(not_joined))
        return False

    if user_id not in confirmed_users:
        confirmed_users.add(user_id)
        await message.answer(FIRST_JOIN_MESSAGE)

    return True


# ─── /start ──────────────────────────────────────────────────────────────────
@dp.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject) -> None:
    if not await gate_check(message):
        return

    # بررسی deep link
    deep_arg = command.args  # همون عددی که بعد از ?start= میاد
    if deep_arg and deep_arg in DEEP_LINK_FILES:
        item = DEEP_LINK_FILES[deep_arg]
        await send_response(message.chat.id, item)
        return

    # رفتار عادی
    item = find_response("start")
    if item:
        await send_response(message.chat.id, item)

# ─── پیام‌های متنی ───────────────────────────────────────────────────────────
@dp.message(F.text)
async def handle_message(message: Message) -> None:
    if not await gate_check(message):
        return

    item = find_response(message.text or "")
    if item:
        await send_response(message.chat.id, item)
    else:
        keyboard = build_keyboard(DEFAULT_BUTTONS)
        await message.answer(DEFAULT_RESPONSE, reply_markup=keyboard)


# ─── Callback: دکمه‌های کلمه کلیدی ──────────────────────────────────────────
@dp.callback_query(F.data.startswith("kw:"))
async def callback_keyword(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    not_joined = await check_all_channels(user_id)

    if not_joined:
        confirmed_users.discard(user_id)
        await callback.answer("ابتدا باید عضو کانال‌ها بشی! 🚫", show_alert=True)
        return

    keyword = callback.data.split("kw:", 1)[1]
    item = find_response(keyword)

    await callback.answer()

    if item:
        await send_response(callback.message.chat.id, item)
    else:
        keyboard = build_keyboard(DEFAULT_BUTTONS)
        await callback.message.answer(DEFAULT_RESPONSE, reply_markup=keyboard)


# ─── Callback: دکمه عضویت اجباری ─────────────────────────────────────────────
@dp.callback_query(F.data == "check_join")
async def callback_check_join(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    not_joined = await check_all_channels(user_id)

    if not_joined:
        text = "❌ هنوز در همه کانال‌ها عضو نشدی!\n\nکانال‌های باقی‌مانده:\n\n"
        for ch in not_joined:
            text += f"• {ch['title']}\n"
        await callback.answer("هنوز عضو نشدی! 🚫", show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=join_keyboard(not_joined))
        except TelegramBadRequest:
            pass
    else:
        confirmed_users.add(user_id)
        await callback.answer("✅ عضویت تأیید شد!", show_alert=True)
        try:
            await callback.message.delete()
        except TelegramBadRequest:
            pass
        await callback.message.answer(FIRST_JOIN_MESSAGE)
        item = find_response("start")
        if item:
            await send_response(callback.message.chat.id, item)


# ─── Main ────────────────────────────────────────────────────────────────────
async def main() -> None:
    global bot
    session = AiohttpSession(proxy=PROXY_URL)
    bot = Bot(token=BOT_TOKEN, session=session)
    logger.info("Bot is starting...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())