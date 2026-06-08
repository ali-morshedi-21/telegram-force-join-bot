import time
import logging
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
from config import THROTTLE_RATE

logger = logging.getLogger(__name__)

# user_id → timestamp آخرین پیام
_last_message: dict[int, float] = {}


class ThrottleMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message):
            return await handler(event, data)

        user = event.from_user
        if not user:
            return await handler(event, data)

        now = time.monotonic()
        last = _last_message.get(user.id, 0)

        if now - last < THROTTLE_RATE:
            logger.warning("Throttled user %s", user.id)
            await event.answer("⏳ کمی صبر کن...")
            return

        _last_message[user.id] = now
        return await handler(event, data)
