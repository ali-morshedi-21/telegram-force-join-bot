import logging
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.filters.command import CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest
from config import DEEP_LINK_FILES, DEFAULT_RESPONSE, DEFAULT_BUTTONS, FIRST_JOIN_MESSAGE
from database import log_download
from middlewares.auth import get_confirmed, _check_channels
from utils import find_response, send_response, response_keyboard, join_keyboard

logger = logging.getLogger(__name__)
user_router = Router()


@user_router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, bot) -> None:
    deep_arg = command.args
    if deep_arg and deep_arg in DEEP_LINK_FILES:
        item = DEEP_LINK_FILES[deep_arg]
        await send_response(bot, message.chat.id, item)
        return

    item = find_response("start")
    if item:
        await send_response(bot, message.chat.id, item)


@user_router.message(F.text)
async def handle_message(message: Message, bot) -> None:
    item = find_response(message.text or "")
    if item:
        # لاگ دانلود اگه فایل داره
        if item.get("file"):
            await log_download(message.from_user.id, message.text.strip())
        await send_response(bot, message.chat.id, item)
    else:
        keyboard = response_keyboard(DEFAULT_BUTTONS)
        await message.answer(DEFAULT_RESPONSE, reply_markup=keyboard)


@user_router.callback_query(F.data.startswith("kw:"))
async def callback_keyword(callback: CallbackQuery, bot) -> None:
    user_id = callback.from_user.id
    not_joined = await _check_channels(bot, user_id)
    if not_joined:
        get_confirmed().discard(user_id)
        await callback.answer("ابتدا باید عضو کانال‌ها بشی! 🚫", show_alert=True)
        return

    keyword = callback.data.split("kw:", 1)[1]
    item = find_response(keyword)
    await callback.answer()

    if item:
        if item.get("file"):
            await log_download(user_id, keyword)
        await send_response(bot, callback.message.chat.id, item)
    else:
        keyboard = response_keyboard(DEFAULT_BUTTONS)
        await callback.message.answer(DEFAULT_RESPONSE, reply_markup=keyboard)


@user_router.callback_query(F.data == "check_join")
async def callback_check_join(callback: CallbackQuery, bot) -> None:
    user_id = callback.from_user.id
    not_joined = await _check_channels(bot, user_id)

    if not_joined:
        await callback.answer("هنوز عضو نشدی! 🚫", show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=join_keyboard(not_joined))
        except TelegramBadRequest:
            pass
    else:
        get_confirmed().add(user_id)
        await callback.answer("✅ عضویت تأیید شد!", show_alert=True)
        try:
            await callback.message.delete()
        except TelegramBadRequest:
            pass
        await callback.message.answer(FIRST_JOIN_MESSAGE)
        item = find_response("start")
        if item:
            await send_response(bot, callback.message.chat.id, item)
