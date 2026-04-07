import anthropic
import json
import logging
import os
from ..db.database import get_recent_journals, save_journal_entry

logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


async def run_mind_agent(user_id: str, journal_entry: str) -> dict:
    """
    Reads journal entries and detects mood patterns.
    Uses Claude to classify emotional state and resistance signals.
    """
    try:
        past_journals = await get_recent_journals(user_id, limit=5)
        past_summary = "\n".join([
            f"- {j['date']}: [{j['mood_tag']}] {(j['content'] or '')[:80]}"
            for j in past_journals
        ]) or "No past entries."

        if not journal_entry or journal_entry.strip() == "":
            return {
                "mood_tag": "neutral",
                "mood_score": 3,
                "resistance_detected": False,
                "pattern": "no_journal_entry",
                "coaching_signal": "gentle_inquiry"
            }

        prompt = f"""You are reading a yoga student's journal entry to understand their mental state.

Today's entry: "{journal_entry}"

Recent entries (last 5 days):
{past_summary}

Respond ONLY with a JSON object — no markdown:
{{
  "mood_tag": "resistant|open|tired|energised|neutral",
  "mood_score": 1-5,
  "resistance_detected": true|false,
  "pattern": "one_word_pattern_description",
  "key_insight": "one sentence about what this student needs mentally today",
  "coaching_signal": "reflect|push|rest|continue"
}}"""

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}]
        )

        raw = response.content[0].text.strip().replace("```json", "").replace("```", "")
        analysis = json.loads(raw)

        await save_journal_entry(
            user_id,
            journal_entry,
            analysis.get("mood_score", 3),
            analysis.get("mood_tag", "neutral")
        )

        return analysis

    except Exception as e:
        logger.error(f"Mind agent error for {user_id}: {e}")
        return {
            "mood_tag": "neutral",
            "mood_score": 3,
            "resistance_detected": False,
            "pattern": "error",
            "coaching_signal": "continue",
            "error": str(e)
        }