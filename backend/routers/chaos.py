import random
from teams.ai_service import ai_service

from fastapi import APIRouter, HTTPException
from teams.chaos_team import generate_log
from pydantic import BaseModel, Field

class GenerateLogRequest(BaseModel):
    falsePositiveFlag: bool = False
    seed: int = Field(default_factory=lambda: random.randint(1, 999))

router = APIRouter(tags=["Chaos Engine Team"])

@router.post("/chaos/generate")
async def chaos_generate(request: GenerateLogRequest):
    try:
        result = generate_log(
            falsePositiveFlag=request.falsePositiveFlag,
            seed=request.seed,
        )
        ai_service.initialize()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chaos engine error: {e}")

    return result