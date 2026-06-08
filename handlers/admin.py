import asyncio
import logging
from functools import wraps
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from config import ADMIN_IDS
from database import ban_user, unban_user, get_banned_users
from services import send_broadcast, format_stats
from utils import admin_main_keyboard, broadcast_confirm_keyboard

logger = logging.getLogger(__name__)
admin_router = Router()

# state ساده برای broadcast
_pending_broadcast: dict[int, str] = {}


# ─── Decorator ───────────────────────────────────────────────────────────────

def admin_only(func):
    @wraps(func)
    async def wrapper(message: Message, *args, **kwargs):
        if message.from_user.id not in ADMIN_IDS:
            await message.answer("⛔ دسترسی ندارید.")
            return
        return await func(message, *args, **kwargs)
    return wrapper


# ─── /admin ──────────────────────────────────────────────────────────────────

@admin_router.message(Command("admin"))
@admin_only
async def cmd_admin(message: Message) -> None:
    await message.answer("🛠 پنل مدیریت:", reply_markup=admin_main_keyboard())


# ─── /stats ──────────────────────────────────────────────────────────────────

@admin_router.message(Command("stats"))
@admin_only
async def cmd_stats(message: Message) -> None:
    text = await format_stats()
    await message.answer(text)


@admin_router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔", show_alert=True)
        return
    await callback.answer()
    text = await format_stats()
    await callback.message.answer(text)


# ─── /broadcast ──────────────────────────────────────────────────────────────

@admin_router.message(Command("broadcast"))
@admin_only
async def cmd_broadcast(message: Message) -> None:
    _pending_broadcast[message.from_user.id] = "waiting"
    await message.answer("✍️ متن پیام همگانی رو بفرست:")


@admin_router.callback_query(F.data == "adm:broadcast")
async def cb_broadcast(callback: CallbackQuery) -> None:
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔", show_alert=True)
        return
    _pending_broadcast[callback.from_user.id] = "waiting"
    await callback.answer()
    await callback.message.answer("✍️ متن پیام همگانی رو بفرست:")


@admin_router.message(
    F.text,
    F.from_user.func(lambda u: u.id in ADMIN_IDS and _pending_broadcast.get(u.id) == "waiting")
)
async def receive_broadcast_text(message: Message) -> None:
    user_id = message.from_user.id
    _pending_broadcast[user_id] = message.text
    await message.answer(
        f"📢 پیش‌نمایش:\n\n{message.text}\n\nارسال بشه؟",
        reply_markup=broadcast_confirm_keyboard(),
    )


@admin_router.callback_query(F.data == "adm:send_bc")
async def cb_send_broadcast(callback: CallbackQuery, bot) -> None:
    user_id = callback.from_user.id
    if user_id not in ADMIN_IDS:
        await callback.answer("⛔", show_alert=True)
        return

    text = _pending_broadcast.pop(user_id, None)
    if not text or text == "waiting":
        await callback.answer("پیامی پیدا نشد!", show_alert=True)
        return

    await callback.answer()
    await callback.message.answer("⏳ در حال ارسال...")

    sent, failed = await send_broadcast(bot, user_id, text)
    await callback.message.answer(
        f"✅ ارسال تموم شد!\n\n"
        f"📤 موفق:   {sent}\n"
        f"❌ ناموفق: {failed}"
    )


@admin_router.callback_query(F.data == "adm:cancel_bc")
async def cb_cancel_broadcast(callback: CallbackQuery) -> None:
    _pending_broadcast.pop(callback.from_user.id, None)
    await callback.answer("لغو شد.")
    await callback.message.delete()


# ─── /ban ────────────────────────────────────────────────────────────────────

@admin_router.message(Command("ban"))
@admin_only
async def cmd_ban(message: Message) -> None:
    if message.reply_to_message and message.reply_to_message.from_user:
        target_id = message.reply_to_message.from_user.id
        await ban_user(target_id)
        await message.answer(f"🚫 کاربر {target_id} بن شد.")
    else:
        await message.answer("روی پیام کاربر reply کن و /ban بزن.")


# ─── /unban ──────────────────────────────────────────────────────────────────

@admin_router.message(Command("unban"))
@admin_only
async def cmd_unban(message: Message) -> None:
    args = message.text.split()
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("استفاده: /unban [آیدی عددی]")
        return
    target_id = int(args[1])
    await unban_user(target_id)
    await message.answer(f"✅ کاربر {target_id} آنبن شد.")


# ─── لیست بن‌شده‌ها ───────────────────────────────────────────────────────────

@admin_router.callback_query(F.data == "adm:banlist")
async def cb_banlist(callback: CallbackQuery) -> None:
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("⛔", show_alert=True)
        return
    await callback.answer()
    banned = await get_banned_users()
    if not banned:
        await callback.message.answer("✅ هیچ کاربر بن‌شده‌ای وجود نداره.")
        return
    lines = [f"🚫 لیست بن‌شده‌ها ({len(banned)} نفر):\n"]
    for u in banned:
        name = u.get("first_name") or "—"
        uname = f"@{u['username']}" if u.get("username") else "—"
        lines.append(f"• {u['user_id']} | {name} | {uname}")
    await callback.message.answer("\n".join(lines))
