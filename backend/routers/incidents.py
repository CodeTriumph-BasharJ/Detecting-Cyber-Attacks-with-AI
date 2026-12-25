"""
Incidents router — GET /api/incidents · GET /api/incidents/{id}/trace
Serves incidents produced by the AI team's last successful query.
"""

from fastapi import APIRouter, HTTPException

from models import Incident, IncidentDetail
from teams.ai_team import get_incident_detail, list_incidents

router = APIRouter(tags=["AI Team"])


@router.get("/incidents", response_model=list[Incident])
def get_incidents():
    try:
        return list_incidents()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Incidents fetch error: {e}")


@router.get("/incidents/{incident_id}/trace", response_model=IncidentDetail)
def get_incident_trace(incident_id: str):
    try:
        return get_incident_detail(incident_id)
    except KeyError:
        raise HTTPException(
            status_code=404, detail=f"Incident not found: {incident_id}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Incident detail error: {e}")
