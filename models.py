from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class CoachingMode(str, Enum):
    push = "push"
    rest = "rest"
    reflect = "reflect"
    celebrate = "celebrate"


class PracticeType(str, Enum):
    asana = "asana"
    pranayama = "pranayama"
    nidra = "nidra"
    meditation = "meditation"


class CheckinRequest(BaseModel):
    user_id: str = Field(..., description="Unique user identifier")
    mood: int = Field(..., ge=1, le=5, description="Mood score 1-5")
    energy: int = Field(..., ge=1, le=5, description="Energy score 1-5")
    journal: Optional[str] = Field(None, description="Optional journal/reflection entry")
    practice_type: PracticeType = Field(PracticeType.asana, description="Type of practice done today")
    duration_mins: Optional[int] = Field(30, description="Duration in minutes")

    model_config = {
        "json_schema_extra": {
            "example": {
                "user_id": "user_123",
                "mood": 3,
                "energy": 4,
                "journal": "Feeling some resistance in the hips today but mind is clear.",
                "practice_type": "asana",
                "duration_mins": 45
            }
        }
    }


class PrescriptionResponse(BaseModel):
    mode: CoachingMode
    practice_sequence: List[str]
    duration_mins: int
    wisdom: str
    reasoning: str
    pranayama: Optional[str] = None
    calendar_scheduled: bool = False

    model_config = {
        "json_schema_extra": {
            "example": {
                "mode": "push",
                "practice_sequence": ["Surya Namaskar x5", "Warrior II", "Tree pose", "Savasana"],
                "duration_mins": 45,
                "wisdom": "The pose begins when you want to leave it.",
                "reasoning": "Strong 7-day streak and high energy — time to deepen the practice.",
                "pranayama": "Kapalabhati 3 rounds",
                "calendar_scheduled": True
            }
        }
    }


class WeeklyDigestRequest(BaseModel):
    user_id: str
    email: str