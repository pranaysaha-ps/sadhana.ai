import anthropic
import asyncio
import json
import logging
import os
from .body_agent import run_body_agent
from .energy_agent import run_energy_agent
from .mind_agent import run_mind_agent
from ..tools.calendar_mcp import schedule_practice

logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

MILESTONE_DAYS = {7, 21, 54, 108, 365}


async def run_guru(user_id: str, checkin: dict) -> dict:
    """
    Primary orchestrator. Runs 3 sub-agents in parallel, then
    synthesizes their reports into a personalized sadhana prescription.
    """
    logger.info(f"Guru agent starting for user: {user_id}")

    body_report, energy_report, mind_report = await asyncio.gather(
        run_body_agent(user_id),
        run_energy_agent(user_id),
        run_mind_agent(user_id, checkin.get("journal", ""))
    )

    logger.info(f"Sub-agents complete. Synthesizing for {user_id}")

    is_milestone = energy_report.get("current_streak", 0) in MILESTONE_DAYS

    synthesis_prompt = f"""You are a wise, warm yoga master coaching a dedicated student.
Based on their state today, prescribe their exact sadhana (daily practice).

=== Student's check-in today ===
Mood: {checkin.get('mood', 3)}/5
Energy: {checkin.get('energy', 3)}/5
Journal: "{checkin.get('journal', 'No entry today.')}"

=== Body agent report ===
{json.dumps(body_report, indent=2)}

=== Energy agent report ===
{json.dumps(energy_report, indent=2)}

=== Mind agent report ===
{json.dumps(mind_report, indent=2)}

=== Milestone? ===
{"YES — this is a milestone day! " + str(energy_report.get('current_streak')) + " day streak!" if is_milestone else "No milestone today."}

=== Your task ===
Choose ONE coaching mode:
- "push"      → energy is high, streak is strong, add challenge
- "rest"      → energy low, missed days, prescribe nidra/gentle walk
- "reflect"   → mind needs attention, journal prompt, dharana practice
- "celebrate" → milestone streak hit, honour the journey

Respond ONLY with a valid JSON object — no preamble, no markdown, no explanation:
{{
  "mode": "push|rest|reflect|celebrate",
  "practice_sequence": ["step 1", "step 2", "step 3", "step 4"],
  "duration_mins": 30,
  "pranayama": "specific breathing practice or null",
  "wisdom": "one short teaching sentence from yoga philosophy",
  "reasoning": "1-2 sentences: why this prescription for this student today"
}}"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": synthesis_prompt}]
    )

    raw = response.content[0].text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    prescription = json.loads(raw)

    prescription["calendar_scheduled"] = False
    try:
        await schedule_practice(prescription, user_id)
        prescription["calendar_scheduled"] = True
    except Exception as e:
        logger.warning(f"Calendar scheduling failed (non-critical): {e}")

    logger.info(f"Guru complete. Mode: {prescription['mode']} for {user_id}")
    return prescription