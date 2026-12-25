# ACIRO Server — Integration Guide
https://gitlab.csc.uvic.ca/courses/2026051/SENG499/cp2/-/wikis/Backend
## Running the Server

start virtual environment
```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Interactive API docs (test endpoints in the browser without the frontend):
```
http://localhost:8000/docs
```

---

## Project Structure

```
backend/
├── main.py              ← entry point, CORS config
├── models.py            ← shared data shapes all teams must match
├── requirements.txt
├── routers/             ← HTTP plumbing (do not edit)
│   ├── ai.py
│   ├── chaos.py
│   └── config.py
└── teams/               ← YOUR code goes here
    ├── ai_team.py
    ├── chaos_team.py
    └── backend_team.py
```

**Each team only edits their one file inside `teams/`.** The routers handle all HTTP handling — you never need to touch FastAPI directly.

---

## For Each Team

### AI Team → `teams/ai_team.py`

Implement the `run_ai_pipeline()` function. It receives the query, bias proxy list, and optional log bytes, and must return a list of `Incident` objects.

```python
def run_ai_pipeline(
    query: str,
    bias_proxies: list[BiasProxyConfig],
    log_contents: bytes | None,
) -> list[Incident]:
    # your implementation here
    return [Incident(id="inc-001", title="...", severity="HIGH", ...)]
```

`Incident` fields (all required):

| Field | Type | Values |
|---|---|---|
| `id` | str | unique, e.g. `"inc-001"` |
| `title` | str | short description |
| `severity` | str | `HIGH` / `MEDIUM` / `LOW` |
| `status` | str | `OPEN` / `INVESTIGATING` / `RESOLVED` |
| `timestamp` | str | ISO 8601, e.g. `"2024-04-01T14:32:00Z"` |
| `source` | str | origin system, e.g. `"firewall"` |
| `description` | str | full detail shown in incident view |

---

### Chaos Engine Team → `teams/chaos_team.py`

Implement the `generate_log()` function. Return the log as a string or bytes — the server handles sending it as a downloadable file.

```python
def generate_log() -> str | bytes:
    # your implementation here
    return "2024-04-01T14:32:00Z AUTH FAILURE user=admin src=192.168.1.100\n..."
```

---

### Backend Team → `teams/backend_team.py`

Implement `fetch_config()` and `save_config()`. The in-memory store at the top of the file can be replaced with real database calls.

```python
def fetch_config() -> SystemConfig:
    # return config from your database
    ...

def save_config(updates: dict) -> SystemConfig:
    # apply partial update, persist, and return the full updated config
    ...
```

`SystemConfig` fields:

| Field | Type | Notes |
|---|---|---|
| `model_version` | str | e.g. `"gpt-4-turbo-2024-04"` |
| `playbook_version` | str | e.g. `"v2.3.1"` |
| `bias_proxies` | list | see `BiasProxyConfig` below |
| `log_retention_days` | int | |
| `auto_block_threshold` | float | `0.0` – `1.0` |

`BiasProxyConfig` fields: `field_name` (str), `is_blocked` (bool), `description` (str).

---

## How the Frontend Interacts with This Server

The frontend (`apiService.ts`) calls this server for three things. Here is exactly what happens for each flow.

### Flow 1 — Generate a log from the chaos engine

The user clicks **"Generate Log"** in the UI.

```
Frontend                          Server
   |                                 |
   |-- POST /api/chaos/generate ---->|
   |                                 | calls generate_log() in chaos_team.py
   |<-- chaos_log.txt (file) --------|
   |                                 |
   | (stores File in component state)|
```

The returned file is held in the frontend's state, ready to be sent with the next query.

---

### Flow 2 — Submit a query with a log file

The user types a query and clicks **"Submit"**. The log file is either the chaos-generated one from Flow 1 or a file the user uploaded manually from their machine. Both cases are identical from the server's perspective.

```
Frontend                          Server
   |                                 |
   |-- POST /api/query ------------->|
   |   multipart/form-data:          |
   |   - query        (string)       |
   |   - bias_proxies (JSON string)  | parses bias_proxies
   |   - log_file     (File, opt.)   | reads log bytes
   |                                 | calls run_ai_pipeline() in ai_team.py
   |<-- Incident[] (JSON) -----------|
   |                                 |
   | (stores incidents in state,     |
   |  renders incident list)         |
```

The `bias_proxies` field is sent as a JSON string and parsed by the router automatically before being passed to `run_ai_pipeline()`.

---

### Flow 3 — Settings panel (system config)

The frontend loads the settings panel and can update it.

```
Frontend                          Server
   |                                 |
   |-- GET /api/config ------------->| calls fetch_config() in backend_team.py
   |<-- SystemConfig (JSON) ---------|
   |                                 |
   |-- PUT /api/config ------------->| calls save_config() in backend_team.py
   |   { partial SystemConfig }      |
   |<-- SystemConfig (JSON) ---------|
```

---

## All Endpoints at a Glance

| Method | Path | Owner | Description |
|---|---|---|---|
| `POST` | `/api/query` | AI Team | Submit query + log → returns `Incident[]` |
| `POST` | `/api/chaos/generate` | Chaos Engine | Generate synthetic log → returns file |
| `GET` | `/api/config` | Backend Team | Fetch system config |
| `PUT` | `/api/config` | Backend Team | Update system config (partial) |
| `GET` | `/` | — | Health check, returns `{"status": "ok"}` |

---

## Adding Dependencies

If your implementation needs extra packages, add them to `requirements.txt`:

```
# AI team example
openai==1.30.0

# Chaos team example
faker==24.0.0
```

Then re-run `pip install -r requirements.txt`.

---

## Testing Your Implementation

See [TESTING.md](TESTING.md) for the full test suite and how to run it.

The backend has four test files:

| File | Covers | Deps needed |
|---|---|---|
| `tests/test_health.py` | App startup + health endpoint | None |
| `tests/test_chaos.py` | Chaos router error handling (mocked) | None |
| `tests/test_rag_retreival.py` | RAG vector store retrieval | Vector store |
| `tests/test_llm.py` | Full AI pipeline against live services | Groq + Supabase |

Quick smoke test after editing your team file (from `cp2/backend/`):

```bash
py -m pytest tests/test_health.py tests/test_chaos.py -v
```

---

## Notes

- **Do not rename** the functions inside `teams/` — the routers call them by name.
- **Do not edit** anything inside `routers/` — that's the frontend team's responsibility.
- If your function raises an unhandled exception the server returns a `500` with the error message, so the frontend will surface it during testing.
- CORS is already configured for `http://localhost:3000`. If your frontend runs on a different port, update `allow_origins` in `main.py`.