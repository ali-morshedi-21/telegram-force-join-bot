from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def join_keyboard(not_joined: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for ch in not_joined:
        url = ch.get("invite_link") or f"https://t.me/{ch['username'].lstrip('@')}"
        buttons.append([InlineKeyboardButton(text=f"📢 {ch['title']}", url=url)])
    buttons.append(
        [InlineKeyboardButton(text="✅ عضو شدم، بررسی کن", callback_data="check_join")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def response_keyboard(buttons_config: list[list[dict]] | None) -> InlineKeyboardMarkup | None:
    if not buttons_config:
        return None
    rows = []
    for row in buttons_config:
        rows.append([
            InlineKeyboardButton(text=btn["label"], callback_data=f"kw:{btn['keyword']}")
            for btn in row
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 آمار", callback_data="adm:stats"),
            InlineKeyboardButton(text="📢 پیام همگانی", callback_data="adm:broadcast"),
        ],
        [
            InlineKeyboardButton(text="🚫 لیست بن‌شده‌ها", callback_data="adm:banlist"),
        ],
    ])


def broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ ارسال کن", callback_data="adm:send_bc"),
            InlineKeyboardButton(text="❌ لغو", callback_data="adm:cancel_bc"),
        ]
    ])
