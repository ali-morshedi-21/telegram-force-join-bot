from database import get_stats


async def format_stats() -> str:
    s = await get_stats()

    top_files_text = ""
    for i, item in enumerate(s["top_files"], 1):
        top_files_text += f"  {i}. {item['keyword']} ({item['cnt']} بار)\n"

    if not top_files_text:
        top_files_text = "  هنوز دانلودی ثبت نشده\n"

    return (
        "📊 آمار ربات\n"
        "━━━━━━━━━━━━━━━━\n"
        f"👥 کل کاربران فعال:   {s['total_users']}\n"
        f"🟢 فعال امروز:        {s['active_today']}\n"
        f"🆕 عضو این هفته:      {s['new_this_week']}\n"
        f"🚫 بن شده:            {s['banned_count']}\n"
        "━━━━━━━━━━━━━━━━\n"
        "📥 پرطرفدارترین فایل‌ها:\n"
        f"{top_files_text}"
    )
