import logging
from ..db.database import get_recent_practices

logger = logging.getLogger(__name__)


async def run_body_agent(user_id: str) -> dict:
    """
    Reads the last 7 days of physical practice data.
    Reports on types practiced, average duration, and consistency.
    """
    try:
        records = await get_recent_practices(user_id, days=7)

        if not records:
            return {
                "sessions_last_7_days": 0,
                "avg_duration_mins": 0,
                "practice_types": [],
                "last_practice_type": None,
                "energy_trend": "unknown",
                "recommendation": "gentle_start"
            }

        sessions = len(records)
        avg_duration = sum(r["duration_mins"] or 0 for r in records) / sessions
        types = list({r["type"] for r in records if r["type"]})
        last_type = records[0]["type"] if records else None

        energies = [r["energy_before"] for r in records if r["energy_before"]]
        if len(energies) >= 2:
            trend = "improving" if energies[0] > energies[-1] else (
                "declining" if energies[0] < energies[-1] else "stable"
            )
        else:
            trend = "insufficient_data"

        recommendation = "continue"
        if sessions < 3:
            recommendation = "rebuild_consistency"
        elif avg_duration < 20:
            recommendation = "extend_duration"
        elif "pranayama" not in types:
            recommendation = "add_pranayama"

        return {
            "sessions_last_7_days": sessions,
            "avg_duration_mins": round(avg_duration),
            "practice_types": types,
            "last_practice_type": last_type,
            "energy_trend": trend,
            "recommendation": recommendation
        }

    except Exception as e:
        logger.error(f"Body agent error for {user_id}: {e}")
        return {"error": str(e), "recommendation": "gentle_start"}