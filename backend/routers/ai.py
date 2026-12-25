"""
AI router — POST /api/query
Receives the query, bias proxies, and optional log file from the frontend,
delegates to the AI team's pipeline, and returns the attack/answer payload.
Incidents are also stored for GET /api/incidents and GET /api/incidents/{id}/trace.
"""

import json
from fastapi import APIRouter, Form, File, UploadFile, HTTPException
from typing import Annotated

from models import BiasProxyConfig
from teams.ai_team import run_ai_pipeline

router = APIRouter(tags=["AI Team"])


@router.post("/query")
async def query(
    query: Annotated[str, Form(...)],
    bias_proxies: Annotated[str, Form()] = "[]",  # JSON string from frontend
    log_file: Annotated[UploadFile | None, File()] = None,
):
    try:
        raw_proxies = json.loads(bias_proxies) if bias_proxies else []
        if not isinstance(raw_proxies, list):
            raise ValueError("bias_proxies must be a JSON array")
        parsed_proxies = [BiasProxyConfig(**p) for p in raw_proxies]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid bias_proxies: {e}")

    log_contents: bytes | None = None
    if log_file is not None:
        log_contents = await log_file.read()

    try:
        print(f"Running AI pipeline with query: {query}")
        print(f"Bias proxies received: {len(parsed_proxies)}")
        response = run_ai_pipeline(query, parsed_proxies, log_contents)
        print("AI pipeline completed; incident store refreshed.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI pipeline error: {e}")

    return response
