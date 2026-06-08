import asyncio
import logging
from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
from database import get_all_user_ids, save_broadcast

logger = logging.getLogger(__name__)


async def send_broadcast(bot: Bot, admin_id: int, text: str) -> tuple[int, int]:
    """
    پیام همگانی به تمام کاربران ارسال می‌کنه.
    برمی‌گردونه: (sent_count, failed_count)
    """
    user_ids = await get_all_user_ids()
    sent, failed = 0, 0

    for user_id in user_ids:
        try:
            await bot.send_message(user_id, text)
            sent += 1
        except TelegramForbiddenError:
            # کاربر ربات رو بلاک کرده
            failed += 1
            logger.info("User %s has blocked the bot", user_id)
        except TelegramBadRequest as e:
            failed += 1
            logger.warning("Bad request for user %s: %s", user_id, e)
        except Exception as e:
            failed += 1
            logger.error("Unexpected error for user %s: %s", user_id, e)

        # جلوگیری از flood — هر ۳۰ پیام یه استراحت کوتاه
        if (sent + failed) % 30 == 0:
            await asyncio.sleep(1)
        else:
            await asyncio.sleep(0.05)

    await save_broadcast(admin_id, text, sent, failed)
    logger.info("Broadcast done. Sent: %d, Failed: %d", sent, failed)
    return sent, failed
