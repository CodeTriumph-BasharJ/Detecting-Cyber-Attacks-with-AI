# ACIRO Backend — Agent Guide

Context for AI agents and developers working in this directory.

## What this is

**ACIRO API** is a FastAPI server that exposes HTTP endpoints for the React frontend. It delegates business logic to team modules in `teams/` and pulls in monorepo packages (`db_sim/`, `llm_engine/`, `classification_tool/`) at runtime via `sys.path`.

The frontend (http://localhost:5173) calls this API. CORS allows `http://localhost:5173` only.

## Commands

Run from `backend/` with the **repo-root** venv activated. Install deps from repo root first — see [README.md](../README.md).

| Command | Purpose |
|---------|---------|
| `uvicorn main:app --reload --port 8000 --env-file .env` | Start dev server (recommended) |
| `uvicorn main:app --reload --port 8000` | Start without `.env` (set env vars in shell) |
| `pytest tests` | Run backend tests |

**API docs:** http://localhost:8000/docs  
**Health check:** http://localhost:8000 → `{"status":"ok","message":"ACIRO API is running"}`

### Python dependencies

From **repo root** (not only `backend/requirements.txt`):

```powershell
pip install -r backend/requirements.txt
pip install -r requirements.txt
pip install -r db_sim/requirements.txt
```

- `backend/requirements.txt` — FastAPI, uvicorn, pydantic, postgres drivers
- `requirements.txt` (root) — LLM engine (LlamaIndex, Groq, HuggingFace)
- `db_sim/requirements.txt` — chaos engine

## Environment variables

The app does **not** call `load_dotenv()`. Use `uvicorn --env-file .env` or export vars in the shell.

Create `backend/.env` (gitignored). Template:

```env
SUPABASE_DB_URL=<your-supabase-postgres-url>
SUPABASE_TABLE=Dummy_Data
SUPABASE_SCHEMA=public
GROQ_API_KEY=gsk_your_key_here
```

| Variable | Required for | Used by |
|----------|--------------|---------|
| `SUPABASE_DB_URL` | `POST /api/chaos/generate` | `db_sim/chaos_engine.py` (via subprocess) |
| `SUPABASE_TABLE` | Optional (default `Dummy_Data`) | chaos engine |
| `SUPABASE_SCHEMA` | Optional (default `public`) | chaos engine |
| `GROQ_API_KEY` | `POST /api/query` | `llm_engine/app/llm_runner.py` |

**Never commit real `.env` files or API keys.**

## Tech stack

- **FastAPI** 0.115 + **Uvicorn** 0.30
- **Pydantic** 2.8 models in `models.py`
- **pytest** for tests under `tests/`

## Directory layout

```
backend/
├── main.py              # App entry, CORS, router registration
├── models.py            # Shared Pydantic schemas (Incident, SystemConfig, …)
├── requirements.txt
├── integrationGuide.md  # Course integration doc (may drift from code)
├── AGENTS.md            # This file
├── routers/             # HTTP layer — thin wrappers, call teams/
│   ├── ai.py            # POST /api/query
│   ├── chaos.py         # POST /api/chaos/generate
│   └── config.py        # GET/PUT /api/config
├── teams/               # Team-owned implementation (edit these)
│   ├── ai_team.py       # AI team — run_ai_pipeline()
│   ├── chaos_team.py    # Chaos team — generate_log()
│   └── backend_team.py  # Backend team — fetch_config(), save_config()
└── tests/
    ├── test_health.py        # app metadata + health endpoint (no deps)
    ├── test_chaos.py         # chaos router, mocked (no deps)
    ├── test_rag_retreival.py # RAG vector store retrieval (needs vector store)
    └── test_llm.py           # full LLM pipeline (needs Groq + Supabase)
```

**Convention:** Each subteam implements functions in `teams/<team>_file.py`. Routers import and call them by fixed names — do not rename those functions.

## Endpoints (actual behavior)

| Method | Path | Router | Team module | Response today |
|--------|------|--------|-------------|----------------|
| `GET` | `/` | `main.py` | — | `{ status, message }` |
| `GET` | `/api/config` | `config.py` | `backend_team.fetch_config` | `SystemConfig` |
| `PUT` | `/api/config` | `config.py` | `backend_team.save_config` | `SystemConfig` |
| `POST` | `/api/chaos/generate` | `chaos.py` | `chaos_team.generate_log` | `{ success: true }` |
| `POST` | `/api/query` | `ai.py` | `ai_team.run_ai_pipeline` | `{ answer, brute_force, data_exfiltration }` |

### Not implemented (frontend expects these)

- `GET /api/incidents`
- `GET /api/incidents/{id}/trace`
- `GET /api/logs`
- `POST /api/logs/upload`

See [docs/frontend-integration-plan.md](../docs/frontend-integration-plan.md) for the full contract gap analysis.

## Team responsibilities

### Backend team → `teams/backend_team.py`

- `fetch_config() -> SystemConfig`
- `save_config(updates: dict) -> SystemConfig`
- Currently in-memory; replace with persistent storage as needed.

### Chaos team → `teams/chaos_team.py`

- `generate_log() -> bool`
- Runs `db_sim/chaos_engine.py --push-supabase --seed 67` via subprocess.
- Requires `SUPABASE_DB_URL` in the server environment.
- **Known issue:** error message on line 27 uses a plain string instead of an f-string (`{e.returncode}` prints literally).

### AI team → `teams/ai_team.py`

- `run_ai_pipeline(query: str) -> dict` (signature drift vs integration guide)
- Calls `llm_engine` + `classification_tool` detectors.
- Requires `GROQ_API_KEY` and reachable detector database.
- Router has `bias_proxies` and `log_file` **commented out** in `routers/ai.py`.

## Data models (`models.py`)

### `SystemConfig`

`model_version`, `playbook_version`, `bias_proxies`, `log_retention_days`, `auto_block_threshold`

### `BiasProxyConfig`

`field_name`, `is_blocked`, `description`

### `Incident` (backend `models.py` shape — not returned by query today)

`id`, `title`, `severity` (`HIGH`|`MEDIUM`|`LOW`), `status` (`OPEN`|`INVESTIGATING`|`RESOLVED`), `timestamp`, `source`, `description`

The query route returns `{ answer, brute_force, data_exfiltration }` instead. Frontend builds its own `Incident` UI types from the attack JSON strings via `queryAdapter.ts`.

## Monorepo dependencies

Team modules import from sibling packages at repo root:

| Package | Path | Used by |
|---------|------|---------|
| Chaos engine | `db_sim/chaos_engine.py` | `chaos_team.py` |
| LLM runner | `llm_engine/app/llm_runner.py` | `ai_team.py` |
| Detectors | `classification_tool/app/detectors/` | `ai_team.py` via LLM runner |

**Docker note:** `backend/Dockerfile` builds with context `./backend` only — it does not copy `db_sim/`, `llm_engine/`, or `classification_tool/`. Full AI/chaos in Docker needs a broader build context.

## Frontend integration (current)

| Frontend feature | Backend endpoint | Status |
|------------------|------------------|--------|
| Admin config panel | `GET/PUT /api/config` | Working |
| Run Chaos Engine button | `POST /api/chaos/generate` | Working if `SUPABASE_DB_URL` set |
| Threat Map query (search bar) | `POST /api/query` | Working if `GROQ_API_KEY` + `SUPABASE_DB_URL` set |
| Threat Map incident list | Session store from query adapter | No `GET /api/incidents` yet |
| Reasoning Dashboard | Session store from query adapter | No `GET /api/incidents/:id/trace` yet |
| Log corpus / upload | `GET/POST /api/logs*` | Missing |

**Query contract consumed by frontend:**

```json
{
  "answer": "<LLM mitigation text>",
  "brute_force": "<JSON string — attack corpus>",
  "data_exfiltration": "<JSON string — attack corpus>"
}
```

Frontend maps this in `frontend/src/app/services/queryAdapter.ts`. It does **not** expect backend `models.Incident` from the query route. Optional improvements for other teams: return structured incidents server-side, enable `bias_proxies` / `log_file` on the query router.

Frontend data layer: `frontend/src/app/services/api.ts`, `queryAdapter.ts`, `incidentStore.ts`

## Testing

```powershell
cd backend
pytest tests
```

| File | What it covers | External deps |
|------|---------------|---------------|
| `test_health.py` | App metadata + health endpoint | None |
| `test_chaos.py` | Chaos router error handling (mocked) | None |
| `test_rag_retreival.py` | RAG vector store retrieval | Vector store at `llm_engine/llama_model/` |
| `test_llm.py` | Full LLM pipeline (`Query_LLM`) | `GROQ_API_KEY` + `SUPABASE_DB_URL` |

See [TESTING.md](./TESTING.md) for per-file descriptions, selective run commands, and CI details.

Add new tests under `backend/tests/` for router or team behavior you own.

## Coding guidelines for agents

1. **Edit `teams/` only** unless you own router/HTTP contract changes (coordinate with frontend).
2. **Do not rename** `run_ai_pipeline`, `generate_log`, `fetch_config`, `save_config`.
3. **Match `models.py`** when returning structured data; update frontend types if the contract changes.
4. **Raise clear exceptions** — routers wrap them as HTTP 500 with `detail` (frontend displays `detail`).
5. **Add dependencies** to `backend/requirements.txt` or root `requirements.txt` as appropriate; document in PR.
6. **Subprocess env** — child processes inherit the uvicorn process env; set secrets before starting the server.
7. **Minimal diffs** in team files; avoid unrelated refactors.

## Further reading

| Doc | Contents |
|-----|----------|
| [integrationGuide.md](./integrationGuide.md) | Course wiki-style integration guide |
| [README.md](../README.md) | Full-stack local setup |
| [docs/frontend-integration-plan.md](../docs/frontend-integration-plan.md) | Frontend phases and contract mismatches |
| [db_sim/README.md](../db_sim/README.md) | Chaos engine and Supabase |
| [frontend/AGENTS.md](../frontend/AGENTS.md) | Frontend architecture |
