"""
Config router — GET /api/config · PUT /api/config
Delegates to the backend team's implementation.
"""

from fastapi import APIRouter, HTTPException
from models import SystemConfig
from teams.backend_team import fetch_config, save_config

router = APIRouter(tags=["Backend Team"])


@router.get("/config", response_model=SystemConfig)
def get_config():
    try:
        return fetch_config()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Config fetch error: {e}")


@router.put("/config", response_model=SystemConfig)
def update_config(updates: dict):
    try:
        return save_config(updates)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Config update error: {e}")
