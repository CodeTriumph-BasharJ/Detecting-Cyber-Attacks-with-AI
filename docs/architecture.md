# ACIRO System Architecture

High-level architecture for the SENG 499 CP2 ACIRO project. This document reflects the team’s final whiteboard diagram and maps each part to the repository.

---

## Overview

ACIRO is an AI-assisted security analyst dashboard. The system generates synthetic attack logs, stores them in **Supabase (Postgres)**, runs **detection + LLM analysis**, and presents results in a **React frontend**.

**Supabase is the central log store.** The backend orchestrates chaos generation, AI pipelines, and API responses. The frontend talks only to the backend API (except a planned direct log-upload path).

---

## Deployment topology

Two Docker containers (see `docker-compose.yml`):

```
┌─────────────────────────────────────────────────────────────────┐
│  Docker 1 — backend (aci-ro-backend)                          │
│  Port 8000                                                      │
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │     AI      │  │   backend   │  │   data generation (CE)  │ │
│  │ llm_engine  │◄►│  FastAPI    │◄►│   db_sim/chaos_engine   │ │
│  │ classific.  │  │  teams/     │  │                         │ │
│  └──────┬──────┘  └──────┬──────┘  └───────────┬─────────────┘ │
│         │                │                      │               │
└─────────┼────────────────┼──────────────────────┼───────────────┘
          │                │                      │
          │         ┌──────▼──────────────────────▼──────┐
          │         │         Supabase (Postgres)         │
          │         │         log table (e.g. Dummy_Data) │
          │         └─────────────────────────────────────┘
          │                ▲
┌─────────┼────────────────┼──────────────────────────────────────┐
│ Docker 2 — frontend (aciro-frontend)                            │
│ Port 5173 (host) → nginx 80                                     │
│                                                                 │
│  React SPA  ──HTTP──►  backend :8000/api                        │
└─────────────────────────────────────────────────────────────────┘
```

| Container | Image context | URL |
|-----------|---------------|-----|
| Backend | `./backend` | http://localhost:8000 |
| Frontend | `./frontend` | http://localhost:5173 |

**Local dev (recommended for full stack):** run backend and frontend in two terminals from the monorepo root so `db_sim/`, `llm_engine/`, and `classification_tool/` are on `PYTHONPATH`. The backend Docker image alone does not copy those packages today.

---

## Component map

| Diagram label | Repository path | Role |
|---------------|-----------------|------|
| Frontend | `frontend/` | React UI, calls REST API |
| Backend (all teams) | `backend/` | FastAPI, routers + `teams/` stubs |
| Data generation / CE | `db_sim/chaos_engine.py` | Synthetic logs + optional Supabase push |
| AI | `llm_engine/`, `classification_tool/` | Detectors pull logs; LLM produces mitigations |
| Supabase | External Postgres | Shared log corpus |

### Backend team modules (`backend/teams/`)

| File | Owner | Entry points |
|------|-------|--------------|
| `backend_team.py` | Backend | `fetch_config()`, `save_config()` |
| `chaos_team.py` | Chaos / data | `generate_log()` → subprocess CE |
| `ai_team.py` | AI | `run_ai_pipeline()` → LLM + detectors |

HTTP routing lives in `backend/routers/` (`ai.py`, `chaos.py`, `config.py`).

---

## Data flows (numbered steps)

These match the final whiteboard diagram.

### Step 1 — Generate via CE

```
Frontend  ──POST /api/chaos/generate──►  Backend  ──subprocess──►  chaos_engine.py
                                                              ──►  Supabase (step 3)
```

- **Frontend:** Admin Panel → “Run Chaos Engine” (`generateChaosLogs()`)
- **Backend:** `chaos_team.generate_log()` runs `db_sim/chaos_engine.py --push-supabase --seed 67`
- **Response today:** `{ "success": true }` (not a log file)
- **Requires:** `SUPABASE_DB_URL` on the backend process

**Status:** Wired (frontend PR).

---

### Step 1\* — Upload log

```
Frontend  ──upload──►  Supabase
         (and/or via backend — TBD)
```

- Diagram shows pushing an uploaded log into Supabase.
- **Frontend:** upload UI exists; `POST /api/logs/upload` not implemented.
- **Status:** Not implemented.

---

### Step 1c — Query (conditional on threat map)

```
Frontend (Threat Map)  ──POST /api/query──►  Backend  ──►  AI pipeline
```

- Analysis triggered when user runs a query from the threat-map context.
- **Backend:** `POST /api/query` accepts `query` (form); `bias_proxies` and `log_file` commented out in router.
- **Frontend:** `submitQuery()` not wired; no query UI on Threat Map yet.
- **Status:** Partial (backend only); Phase 3 on [frontend-integration-plan.md](./frontend-integration-plan.md).

---

### Step 2 — Backend ↔ data generation

Backend orchestrates CE (subprocess). Backend may pass **one log file at a time** into the AI path when log upload is enabled.

**Status:** CE orchestration works; log-file handoff not enabled in router.

---

### Step 3 — CE ↔ Supabase

Chaos engine pushes generated rows to Postgres (`SUPABASE_TABLE`, default `Dummy_Data`).

**Status:** Implemented when `SUPABASE_DB_URL` is set.

---

### Step 4 — AI pulls logs from Supabase

```
AI / detectors  ──SQL──►  Supabase
```

- `classification_tool` detector runners read attack corpora from Postgres.
- Used by `llm_engine` when building LLM context.

**Status:** Implemented (detectors use DB URL from env or hardcoded fallback in runners — prefer env).

---

### AI internal steps (diagram)

| Label | Meaning | Implementation |
|-------|---------|----------------|
| **bf** | Brute-force path | `brute_force_detector_runner` → `brute_force` in query response |
| **ex** | Exfiltration path | `data_exfiltration_detector_runner` → `data_exfiltration` in query response |
| Embed / bias / query | Bias-aware LLM query | `Query_LLM` in `llm_engine/app/llm_runner.py` |
| Mitigations | Playbook-style answers | `answer` field in query response |
| Incident | Structured incident to backend | Planned `Incident[]`; today returns JSON attack strings |

**Query response shape today:**

```json
{
  "answer": "<LLM mitigation text>",
  "brute_force": "<JSON string>",
  "data_exfiltration": "<JSON string>"
}
```

**Requires:** `GROQ_API_KEY` on backend.

---

### Step 6 — Backend → frontend

```
Backend  ──JSON──►  Frontend
```

| Endpoint | UI | Status |
|----------|-----|--------|
| `GET/PUT /api/config` | Admin settings, bias controls | Live |
| `POST /api/chaos/generate` | Admin chaos result panel | Live |
| `GET /api/incidents` | Threat Map | Not implemented |
| `GET /api/incidents/:id/trace` | Reasoning Dashboard | Not implemented |
| `GET /api/logs` | Admin log list | Not implemented |
| `POST /api/query` | Threat Map / analyze | Not wired in frontend |

---

## End-to-end happy path (target)

```mermaid
sequenceDiagram
  participant FE as Frontend
  participant BE as Backend
  participant CE as Chaos Engine
  participant DB as Supabase
  participant AI as AI Pipeline

  FE->>BE: POST /api/chaos/generate
  BE->>CE: subprocess chaos_engine.py
  CE->>DB: push logs

  FE->>BE: POST /api/query (query + bias + optional log)
  BE->>AI: run_ai_pipeline()
  AI->>DB: pull logs (detectors)
  AI-->>BE: mitigations + incidents
  BE-->>FE: incidents + trace data

  FE->>BE: GET /api/config
  BE-->>FE: SystemConfig
```

---

## API surface (backend)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Health check |
| `GET` | `/api/config` | System configuration |
| `PUT` | `/api/config` | Update configuration |
| `POST` | `/api/chaos/generate` | Run chaos engine |
| `POST` | `/api/query` | AI analysis |

**Planned (frontend contract, not on server yet):**

- `GET /api/incidents`
- `GET /api/incidents/{id}/trace`
- `GET /api/logs`
- `POST /api/logs/upload`

---

## Environment variables

Set on the **backend** process (`backend/.env` + `uvicorn --env-file .env`):

| Variable | Used by |
|----------|---------|
| `SUPABASE_DB_URL` | CE push, detectors |
| `SUPABASE_TABLE` | CE (optional) |
| `SUPABASE_SCHEMA` | CE (optional) |
| `GROQ_API_KEY` | LLM query |

Frontend only needs:

| Variable | Used by |
|----------|---------|
| `VITE_API_URL` | API base (default `http://localhost:8000/api`) |

Do not put secrets in `frontend/.env.local`.

---

## Frontend architecture

- **Data layer:** `frontend/src/app/services/api.ts` — all `fetch` calls, `fetchJson`, `ApiError`
- **Types:** `frontend/src/app/types/api.ts`
- **Pages:** Threat Map, Reasoning Dashboard, Admin Panel, Login (demo auth)

See [frontend/AGENTS.md](../frontend/AGENTS.md).

---

## Integration status summary

| Diagram step | Status |
|--------------|--------|
| 1 — Generate via CE | Done (FE + BE) |
| 1\* — Upload log | Not done |
| 1c — Query from threat map | Not done (FE); partial (BE) |
| 2 — Backend ↔ CE | Done |
| 3 — CE → Supabase | Done (with env) |
| 4 — AI ← Supabase | Done |
| AI → mitigations / incidents | Partial (wrong shape for FE) |
| 6 — Config/chaos to FE | Done |
| 6 — Incidents to FE | Not done |

Detailed frontend phases: [frontend-integration-plan.md](./frontend-integration-plan.md).

---

## Related docs

| Document | Contents |
|----------|----------|
| [README.md](../README.md) | Local setup, venv, two-terminal run |
| [frontend/AGENTS.md](../frontend/AGENTS.md) | Frontend agent guide |
| [backend/AGENTS.md](../backend/AGENTS.md) | Backend agent guide |
| [backend/integrationGuide.md](../backend/integrationGuide.md) | Course integration guide |
| [db_sim/README.md](../db_sim/README.md) | Chaos engine CLI and Supabase |
