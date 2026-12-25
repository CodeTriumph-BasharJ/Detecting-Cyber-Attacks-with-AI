"""
ACIRO FastAPI Server
====================
Entry point. Registers all routers and configures CORS for the frontend.

Run with:
    uvicorn main:app --reload --port 8000
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import ai, chaos, config, debug, logs, incidents

app = FastAPI(title="ACIRO API", version="1.0.0")

# ── CORS ──────────────────────────────────────────────────────────────────────
# Reads from CORS_ORIGINS env var (comma-separated) so Docker and local dev
# can both work without code changes. Defaults cover Vite dev + nginx Docker.
_cors_origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(ai.router,     prefix="/api")
app.include_router(chaos.router,  prefix="/api")
app.include_router(config.router, prefix="/api")
app.include_router(debug.router,  prefix="/debug", tags=["debug"])
app.include_router(incidents.router, prefix="/api")
app.include_router(logs.router, prefix="/api")


@app.get("/")
def health_check():
    return {"status": "ok", "message": "ACIRO API is running"}
