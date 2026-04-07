import asyncpg
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_pool: Optional[asyncpg.Pool] = None


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("DATABASE_URL environment variable not set")
        _pool = await asyncpg.create_pool(
            database_url,
            min_size=2,
            max_size=10,
            command_timeout=30,
            statement_cache_size=0
        )
        logger.info("AlloyDB connection pool created")
    return _pool


async def log_practice(user_id: str, data: dict):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO practices
              (user_id, date, type, duration_mins, energy_before, completed)
            VALUES ($1, CURRENT_DATE, $2, $3, $4, TRUE)
            ON CONFLICT (user_id, date) DO UPDATE SET
              duration_mins = EXCLUDED.duration_mins,
              energy_before = EXCLUDED.energy_before,
              completed = TRUE
        """,
            user_id,
            data.get("practice_type", "asana"),
            data.get("duration_mins", 30),
            data.get("energy", 3)
        )
        logger.info(f"Practice logged for {user_id}")


async def update_streak(user_id: str):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO streaks
              (user_id, current_streak, longest_streak, last_practice_date, total_sessions)
            VALUES ($1, 1, 1, CURRENT_DATE, 1)
            ON CONFLICT (user_id) DO UPDATE SET
              current_streak = CASE
                WHEN streaks.last_practice_date = CURRENT_DATE - INTERVAL '1 day'
                  THEN streaks.current_streak + 1
                WHEN streaks.last_practice_date = CURRENT_DATE
                  THEN streaks.current_streak
                ELSE 1
              END,
              longest_streak = GREATEST(
                streaks.longest_streak,
                CASE
                  WHEN streaks.last_practice_date = CURRENT_DATE - INTERVAL '1 day'
                    THEN streaks.current_streak + 1
                  ELSE 1
                END
              ),
              last_practice_date = CURRENT_DATE,
              total_sessions = streaks.total_sessions + 1
        """, user_id)
        logger.info(f"Streak updated for {user_id}")


async def get_streak(user_id: str):
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            "SELECT * FROM streaks WHERE user_id = $1", user_id
        )


async def get_recent_practices(user_id: str, days: int = 7):
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch("""
            SELECT date, type, duration_mins, energy_before, energy_after, completed
            FROM practices
            WHERE user_id = $1
            ORDER BY date DESC
            LIMIT $2
        """, user_id, days)


async def get_history(user_id: str, days: int = 30):
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch("""
            SELECT
                p.date, p.type, p.duration_mins,
                p.energy_before, p.completed,
                j.mood_score, j.mood_tag, j.content as journal
            FROM practices p
            LEFT JOIN journal_entries j
                ON p.user_id = j.user_id AND p.date = j.date
            WHERE p.user_id = $1
              AND p.date >= CURRENT_DATE - INTERVAL '1 day' * $2
            ORDER BY p.date DESC
        """, user_id, days)


async def get_recent_journals(user_id: str, limit: int = 5):
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch("""
            SELECT date, content, mood_score, mood_tag
            FROM journal_entries
            WHERE user_id = $1
            ORDER BY date DESC
            LIMIT $2
        """, user_id, limit)


async def save_journal_entry(user_id: str, content: str, mood_score: int, mood_tag: str):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO journal_entries (user_id, date, content, mood_score, mood_tag)
            VALUES ($1, CURRENT_DATE, $2, $3, $4)
            ON CONFLICT (user_id, date) DO UPDATE SET
              content = EXCLUDED.content,
              mood_score = EXCLUDED.mood_score,
              mood_tag = EXCLUDED.mood_tag
        """, user_id, content, mood_score, mood_tag)


async def get_weekly_stats(user_id: str):
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow("""
            SELECT
                COUNT(*) FILTER (WHERE completed) as sessions_completed,
                COUNT(*) as sessions_planned,
                ROUND(AVG(duration_mins)) as avg_duration,
                ROUND(AVG(energy_before), 1) as avg_energy,
                SUM(duration_mins) as total_mins
            FROM practices
            WHERE user_id = $1
              AND date >= CURRENT_DATE - INTERVAL '7 days'
        """, user_id)