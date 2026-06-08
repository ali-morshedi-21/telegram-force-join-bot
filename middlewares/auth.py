import logging
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest
from config import CHANNELS, NOT_JOINED_MESSAGE, FIRST_JOIN_MESSAGE
from database import upsert_user, is_banned
from utils.keyboards import join_keyboard

logger = logging.getLogger(__name__)

_confirmed: set[int] = set()


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message):
            return await handler(event, data)

        bot = data["bot"]
        user = event.from_user
        if not user:
            return

        # ثبت یا آپدیت کاربر در دیتابیس
        await upsert_user(user.id, user.username, user.first_name)

        # چک ban
        if await is_banned(user.id):
            await event.answer("⛔ شما از ربات مسدود شده‌اید.")
            return

        # چک عضویت کانال‌ها
        not_joined = await _check_channels(bot, user.id)
        if not_joined:
            _confirmed.discard(user.id)
            text = NOT_JOINED_MESSAGE
            for ch in not_joined:
                text += f"• {ch['title']}\n"
            text += "\nبعد از عضویت، روی دکمه بزن."
            await event.answer(text, reply_markup=join_keyboard(not_joined))
            return

        if user.id not in _confirmed:
            _confirmed.add(user.id)
            await event.answer(FIRST_JOIN_MESSAGE)

        data["confirmed_users"] = _confirmed
        return await handler(event, data)


async def _check_channels(bot, user_id: int) -> list[dict]:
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


def get_confirmed() -> set[int]:
    return _confirmed
