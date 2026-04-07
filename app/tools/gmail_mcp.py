import anthropic
import logging
import os
from ..db.database import get_streak, get_weekly_stats

logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


async def send_weekly_digest(user_id: str, email: str):
    """
    Sends a personalized weekly sadhana digest via Gmail MCP.
    Triggered every Sunday by Cloud Scheduler.
    """
    streak_row = await get_streak(user_id)
    stats = await get_weekly_stats(user_id)

    current_streak = streak_row["current_streak"] if streak_row else 0
    longest_streak = streak_row["longest_streak"] if streak_row else 0
    sessions = stats["sessions_completed"] if stats else 0
    avg_duration = stats["avg_duration"] if stats else 0
    total_mins = stats["total_mins"] if stats else 0

    prompt = f"""You are a warm yoga master writing a weekly sadhana digest email.

Student stats this week:
- Sessions completed: {sessions}/7
- Current streak: {current_streak} days
- Longest streak ever: {longest_streak} days
- Average session duration: {avg_duration} minutes
- Total practice time: {total_mins} minutes

Write a short (150-200 word), encouraging, personal weekly digest email.
Tone: like a yoga teacher who knows this student well — warm, specific, non-judgmental.
Include: what went well, one gentle observation, one intention for next week.

Then send it to {email} with subject:
"Your sadhana this week — {current_streak} day streak {chr(10145) if current_streak >= 7 else ''}"

Send the email now using your email tool."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
        mcp_servers=[{
            "type": "url",
            "url": "https://gmail.mcp.claude.com/mcp",
            "name": "gmail"
        }]
    )

    logger.info(f"Weekly digest sent to {email} for user {user_id}")
    return response