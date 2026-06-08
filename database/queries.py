from datetime import datetime
from database.db import get_db


# ─── Users ────────────────────────────────────────────────────────────────────

async def upsert_user(user_id: int, username: str | None, first_name: str | None) -> None:
    db = await get_db()
    await db.execute("""
        INSERT INTO users (user_id, username, first_name)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username   = excluded.username,
            first_name = excluded.first_name,
            last_seen  = datetime('now')
    """, (user_id, username, first_name))
    await db.commit()


async def is_banned(user_id: int) -> bool:
    db = await get_db()
    async with db.execute(
        "SELECT is_banned FROM users WHERE user_id = ?", (user_id,)
    ) as cur:
        row = await cur.fetchone()
        return bool(row and row["is_banned"])


async def ban_user(user_id: int) -> None:
    db = await get_db()
    await db.execute(
        "UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,)
    )
    await db.commit()


async def unban_user(user_id: int) -> None:
    db = await get_db()
    await db.execute(
        "UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,)
    )
    await db.commit()


async def get_all_user_ids() -> list[int]:
    db = await get_db()
    async with db.execute(
        "SELECT user_id FROM users WHERE is_banned = 0"
    ) as cur:
        rows = await cur.fetchall()
        return [row["user_id"] for row in rows]


async def get_banned_users() -> list[dict]:
    db = await get_db()
    async with db.execute(
        "SELECT user_id, username, first_name FROM users WHERE is_banned = 1"
    ) as cur:
        rows = await cur.fetchall()
        return [dict(row) for row in rows]


# ─── Stats ────────────────────────────────────────────────────────────────────

async def get_stats() -> dict:
    db = await get_db()

    async with db.execute("SELECT COUNT(*) as c FROM users WHERE is_banned = 0") as cur:
        total = (await cur.fetchone())["c"]

    async with db.execute("""
        SELECT COUNT(*) as c FROM users
        WHERE is_banned = 0
          AND last_seen >= datetime('now', '-1 day')
    """) as cur:
        active_today = (await cur.fetchone())["c"]

    async with db.execute("""
        SELECT COUNT(*) as c FROM users
        WHERE is_banned = 0
          AND joined_at >= datetime('now', '-7 days')
    """) as cur:
        new_this_week = (await cur.fetchone())["c"]

    async with db.execute("""
        SELECT keyword, COUNT(*) as cnt
        FROM downloads
        GROUP BY keyword
        ORDER BY cnt DESC
        LIMIT 3
    """) as cur:
        top_files = [dict(row) for row in await cur.fetchall()]

    async with db.execute("SELECT COUNT(*) as c FROM users WHERE is_banned = 1") as cur:
        banned_count = (await cur.fetchone())["c"]

    return {
        "total_users": total,
        "active_today": active_today,
        "new_this_week": new_this_week,
        "top_files": top_files,
        "banned_count": banned_count,
    }


# ─── Downloads ────────────────────────────────────────────────────────────────

async def log_download(user_id: int, keyword: str) -> None:
    db = await get_db()
    await db.execute(
        "INSERT INTO downloads (user_id, keyword) VALUES (?, ?)",
        (user_id, keyword)
    )
    await db.commit()


# ─── Broadcasts ───────────────────────────────────────────────────────────────

async def save_broadcast(admin_id: int, text: str, sent: int, failed: int) -> None:
    db = await get_db()
    await db.execute(
        "INSERT INTO broadcasts (admin_id, text, sent_count, fail_count) VALUES (?, ?, ?, ?)",
        (admin_id, text, sent, failed)
    )
    await db.commit()
