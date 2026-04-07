from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .models import CheckinRequest, PrescriptionResponse, WeeklyDigestRequest
from .agents.guru import run_guru
from .db.database import get_pool, log_practice, update_streak, get_streak, get_history
from .tools.gmail_mcp import send_weekly_digest
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Sadhana AI starting up...")
    await get_pool()
    yield
    logger.info("Sadhana AI shutting down...")


app = FastAPI(
    title="Sadhana AI",
    description="Yoga Master Habit Tracker & Coach powered by multi-agent AI",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "Sadhana AI is alive. Begin your practice."}


@app.post("/checkin", response_model=PrescriptionResponse)
async def checkin(req: CheckinRequest, background_tasks: BackgroundTasks):
    """
    Primary check-in endpoint. Accepts mood, energy, journal entry.
    Returns a personalized sadhana prescription from the Guru agent.
    """
    try:
        logger.info(f"Check-in received for user: {req.user_id}")

        prescription = await run_guru(req.user_id, req.model_dump())

        background_tasks.add_task(log_practice, req.user_id, req.model_dump())
        background_tasks.add_task(update_streak, req.user_id)

        return prescription

    except Exception as e:
        logger.error(f"Check-in failed for {req.user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/streak/{user_id}")
async def streak(user_id: str):
    """Get current streak and practice stats for a user."""
    result = await get_streak(user_id)
    if not result:
        return {"user_id": user_id, "current_streak": 0, "total_sessions": 0}
    return dict(result)


@app.get("/history/{user_id}")
async def history(user_id: str, days: int = 30):
    """Get practice history for the last N days."""
    records = await get_history(user_id, days)
    return {"user_id": user_id, "days": days, "records": [dict(r) for r in records]}


@app.post("/weekly-digest")
async def weekly_digest(req: WeeklyDigestRequest):
    """
    Triggered by Cloud Scheduler every Sunday at 7am IST.
    Sends a personalized weekly summary via Gmail MCP.
    """
    try:
        result = await send_weekly_digest(req.user_id, req.email)
        return {"status": "sent", "user_id": req.user_id}
    except Exception as e:
        logger.error(f"Weekly digest failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {"status": "healthy"}