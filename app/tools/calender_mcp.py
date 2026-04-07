import anthropic
import logging
import os
from datetime import date, timedelta

logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


async def schedule_practice(prescription: dict, user_id: str):
    """
    Uses Google Calendar MCP to auto-schedule tomorrow's sadhana
    based on the Guru's prescription.
    """
    tomorrow = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    practice_list = ", ".join(prescription.get("practice_sequence", []))
    duration = prescription.get("duration_mins", 30)
    mode = prescription.get("mode", "practice").title()

    prompt = f"""Schedule a calendar event for a yoga practice session.

Details:
- Date: {tomorrow}
- Time: 6:30 AM
- Duration: {duration} minutes
- Title: "Sadhana — {mode} day"
- Description: {practice_list}
- Add a reminder 10 minutes before.

Create this event in the primary calendar."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
        mcp_servers=[{
            "type": "url",
            "url": "https://gcal.mcp.claude.com/mcp",
            "name": "google-calendar"
        }]
    )

    logger.info(f"Calendar event scheduled for {user_id} on {tomorrow}")
    return response