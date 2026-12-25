# Frontend ↔ Backend Integration Plan

Plan for connecting the ACIRO frontend to the current backend. Aligns with the system diagram in [architecture.md](./architecture.md).

**Last updated:** reflects Phase 3 query flow (Threat Map search → `POST /api/query`, adapter, session store) and removal of frontend-invented severity, confidence, bias, and playbook boilerplate.

---

## Progress at a glance

| Phase | Focus | Status |
|-------|--------|--------|
| **0** | Dev plumbing (`fetchJson`, env docs) | ✅ Mostly done |
| **1** | Config API (`GET/PUT /api/config`) | ✅ Done |
| **2** | Chaos generate (`POST /api/chaos/generate`) | ✅ Done |
| **3** | Query flow + incident adapter (Threat Map, Reasoning) | ✅ Done |
| **4** | Remove mocks | ✅ Done |
| **5** | Polish & error UX | ⚠️ Partial |

### Architecture diagram steps (frontend view)

| Diagram step | Description | Frontend status |
|--------------|-------------|-----------------|
| **1** | Generate via CE (Admin → backend → chaos → Supabase) | ✅ Wired |
| **1\*** | Upload log → Supabase | ❌ UI exists; no backend route |
| **1c** | Query from Threat Map → AI | ✅ Search bar → `POST /api/query` |
| **6** | Config + chaos responses to UI | ✅ Wired |
| **6** | Incidents / trace to Threat Map & Reasoning | ✅ Session store from query adapter |

See [architecture.md](./architecture.md) for full backend / AI / Supabase flows.

---

## Repository at a glance

| Area | Stack | Location |
|------|-------|----------|
| Frontend | React 18 + Vite 6 + TypeScript + Tailwind + shadcn | `frontend/` |
| Backend API | FastAPI on port **8000** | `backend/` |
| AI pipeline | Groq LLM + detectors | `llm_engine/`, `classification_tool/` |
| Chaos / logs | Synthetic log generator → Supabase | `db_sim/` |

**Run backend in one terminal, frontend in another** (see [README.md](../README.md)):

```text
Terminal 1:  uvicorn main:app --reload --port 8000 --env-file .env  → :8000
Terminal 2:  pnpm dev                                                → :5173
```

CORS allows `http://localhost:5173` in `backend/main.py`.

---

## What has been done (frontend team)

### Data layer

| File | Purpose |
|------|---------|
| `services/api.ts` | All HTTP calls; `submitQuery()` → `POST /api/query` (180s timeout) |
| `services/queryAdapter.ts` | Maps `{ answer, brute_force, data_exfiltration }` → incidents + UI detail |
| `services/incidentStore.ts` | `sessionStorage` cache for query results |
| `types/api.ts` | `BackendQueryResponse`, `QueryResult`, `MitigationItem`, etc. |

- ✅ Shared `fetchJson()` + `ApiError`
- ✅ Config + chaos endpoints live
- ✅ `submitQuery()` with `FormData` (`query` field)
- ✅ `getIncidents()` / `getIncidentDetail()` — **store first**, API fallback
- ✅ Adapter parses LLM answer + attack JSON; **does not invent** severity, confidence, recommended actions, or bias verification

### Removed / avoided

- ✅ `mockData.ts` deleted; no fake incident cards on load
- ✅ No frontend-invented `bias_check`, confidence scores, severity maps, or playbook citation body text
- ✅ Bias Check tab removed from Reasoning Dashboard (no API data for it)

### UI

- ✅ **Threat Map** — search bar submits query on Enter; **Analysis Response** panel; incident cards; attack-type stats
- ✅ **Reasoning Dashboard** — Reasoning Trace, Playbook Page References, IoCs, Raw Logs (from store)
- ✅ **Admin Panel** — config + chaos (unchanged)

### Documentation

- ✅ [frontend/AGENTS.md](../frontend/AGENTS.md), [backend/AGENTS.md](../backend/AGENTS.md), this file

---

## What the backend has today (5 routes)

| Endpoint | Backend status | Frontend status |
|----------|----------------|-----------------|
| `GET /` | ✅ Health check | Not called from UI |
| `GET /api/config` | ✅ In-memory `SystemConfig` | ✅ Live |
| `PUT /api/config` | ✅ Partial update | ✅ Live |
| `POST /api/chaos/generate` | ⚠️ `{ success: true }`; CE → Supabase | ✅ Live |
| `POST /api/query` | ✅ `{ answer, brute_force, data_exfiltration }` | ✅ Live |

### Not on server (frontend has stubs or store workaround)

- `GET /api/incidents` — frontend uses session store after query
- `GET /api/incidents/:id/trace` — frontend uses session store
- `GET /api/logs`
- `POST /api/logs/upload`

No backend auth — login stays client-side demo (`localStorage`).

---

## Query contract (implemented)

### Request

`POST /api/query` — `multipart/form-data`, field `query` (string).

### Response

```json
{
  "answer": "<LLM mitigation text>",
  "brute_force": "<JSON string of attack corpus>",
  "data_exfiltration": "<JSON string of attack corpus>"
}
```

### Frontend mapping (`queryAdapter.ts`)

| Source | Frontend field | Notes |
|--------|----------------|-------|
| Attack JSON `event_ids`, `ip_address`, etc. | `Incident` | Real detector data |
| Attack JSON | `summary` | Generated sentence from IOC values only |
| LLM `answer` | `QueryAnswerPanel`, `reasoning_trace` | Parsed numbered mitigations |
| `(Source N, page M)` in answer | `playbook_citations.section` | Page refs only — no fake playbook body |
| Attack JSON string | `raw_logs` | Pretty-printed JSON |

**Not mapped (intentionally):** severity, recommended_action, confidence_score, status, bias_check — unless a future backend provides them.

### Optional backend improvements (not required for current UI)

- Enable `bias_proxies` + `log_file` on query router (`routers/ai.py`)
- Return structured `Incident[]` from `run_ai_pipeline` instead of JSON strings
- `GET /api/incidents` for persistence across sessions

---

## Current frontend architecture

```mermaid
flowchart TB
  subgraph live [Live today]
    TM[ThreatMap]
    RD[ReasoningDashboard]
    AP[AdminPanel]
    API["api.ts"]
    ADAPTER["queryAdapter.ts"]
    STORE["incidentStore.ts"]
    BE["Backend :8000"]
    TM -->|Enter query| API
    API -->|POST /query| BE
    API --> ADAPTER --> STORE
    TM --> STORE
    RD --> STORE
    AP -->|config + chaos| API --> BE
  end
```

**Rule:** pages call `api.ts` only — see [frontend/AGENTS.md](../frontend/AGENTS.md).

---

## Phased execution plan

### Phase 0 — Dev setup & plumbing ✅ Mostly done

| Task | Status |
|------|--------|
| `fetchJson()` / `ApiError` in `api.ts` | ✅ |
| `API_CONFIG.BASE_URL` / `VITE_API_URL` | ✅ |
| Backend env documented in README | ✅ |
| Optional health check on app load | ❌ |
| `uvicorn --env-file .env` documented | ✅ |

---

### Phase 1 — Config API ✅ Done

| Task | Status |
|------|--------|
| `getSystemConfig()` → `GET /api/config` | ✅ |
| `updateSystemConfig()` → `PUT /api/config` | ✅ |
| Admin bias / retention / threshold | ✅ |

---

### Phase 2 — Chaos generate ✅ Done

| Task | Status |
|------|--------|
| `generateChaosLogs()` → `POST /api/chaos/generate` | ✅ |
| Chaos result panel (JSON, copy, errors) | ✅ |
| Log upload | ⚠️ Calls API; fails until backend exists |

**Requires:** `SUPABASE_DB_URL` on backend.

---

### Phase 3 — Query flow + incident adapter ✅ Done

| Task | Status |
|------|--------|
| `submitQuery()` → `POST /api/query` with `FormData` | ✅ |
| `BackendQueryResponse` type | ✅ |
| `queryAdapter.ts` — parse attack JSON + LLM answer | ✅ |
| `incidentStore.ts` — sessionStorage | ✅ |
| Threat Map search bar → query on Enter | ✅ |
| `QueryAnswerPanel` — mitigation display | ✅ |
| `getIncidents()` / `getIncidentDetail()` store-first | ✅ |
| Reasoning Dashboard from store | ✅ |
| No invented severity / confidence / bias / playbook body | ✅ |

**Requires:** `GROQ_API_KEY` + `SUPABASE_DB_URL` on backend for live queries.

**Blocked without backend changes (optional):**

- Sending `bias_proxies` from Admin config into query
- Attaching uploaded log file to query
- Persistent incident list without client store

---

### Phase 4 — Remove mocks ✅ Done

| Task | Status |
|------|--------|
| Delete `mockData.ts` | ✅ |
| Remove fake config / delays | ✅ |
| Keep demo login | ✅ |

---

### Phase 5 — Polish & error UX ⚠️ Partial

| Task | Status |
|------|--------|
| Chaos failure hints (`SUPABASE_DB_URL`) | ✅ |
| Toasts on config / query errors | ✅ |
| Query loading state on search bar | ✅ |
| Disable log upload with “not available” copy | ❌ |
| Show `QUERY_ERROR_HINT` on query failure | ❌ |
| Optional backend health indicator | ❌ |

---

## Manual test checklist

| Step | Action | Expected | Status |
|------|--------|----------|--------|
| 1 | Open `http://localhost:8000/docs` | Swagger loads | — |
| 2 | `GET /api/config` in Swagger | Config JSON | — |
| 3 | Admin → toggle bias / retention | Saves; refresh persists (until backend restart) | ✅ |
| 4 | Admin → Run Chaos Engine | `{ success: true }` or clear error (needs `SUPABASE_DB_URL`) | ✅ |
| 5 | Threat Map (no query yet) | Empty state | ✅ |
| 6 | Threat Map → Enter query | Analysis panel + incident cards | ✅ |
| 7 | Reasoning → Investigate | Detail tabs from adapter / store | ✅ |
| 8 | Login `admin` / `user` | localStorage auth works | ✅ |
| 9 | Refresh tab after query | Results persist (sessionStorage) | ✅ |

---

## Environment & dependencies

| Requirement | Used by |
|-------------|---------|
| Node 18+, pnpm 11+ | Frontend |
| Python 3.10+ (3.13 recommended) | Backend |
| `SUPABASE_DB_URL` | Chaos generate, detectors during query |
| `GROQ_API_KEY` | `POST /api/query` |
| `VITE_API_URL` | Frontend API base (optional) |

Backend: `backend/.env` + `uvicorn --env-file .env`. Do not put secrets in `frontend/.env.local`.

---

## Scope: frontend vs other teams

### Frontend can do next (no backend edits)

- Disable upload button with messaging
- Optional health check badge
- Show richer query error hints in UI

### Needs backend / AI / other teams

| Item | Team | Blocks |
|------|------|--------|
| `GET /api/incidents`, trace, logs, upload | Backend | Persistence without session store |
| Enable `bias_proxies` + `log_file` on query router | Backend + AI | Admin bias affecting analysis |
| Return `Incident[]` from `run_ai_pipeline` | AI | Cleaner contract; optional |
| Server-provided severity / confidence / bias | AI + Backend | Those fields in UI without inference |

---

## Suggested PR / work breakdown

| PR / milestone | Contents | Status |
|----------------|----------|--------|
| **Connect backend (Phases 0–2, 4)** | `fetchJson`, config, chaos, mock removal | ✅ Merged / prior branch |
| **Phase 3 — Query & incidents** | `queryAdapter`, store, Threat Map query, Reasoning | ✅ Current work |
| **Phase 5 polish** | Upload disable, health check, error UX | ❌ Optional |
| **Backend endpoints** | incidents, logs, upload | Other team |

---

## Bottom line

**Done (frontend):** Config, chaos, and query wired; Threat Map search drives AI analysis; adapter + session store power Reasoning Dashboard; mocks and misleading invented fields removed.

**Next (optional):** Phase 5 polish; persistent incidents when backend adds REST routes; bias/log file on query when router enables them.

**Still on other teams:** Log upload, dedicated incident/log REST routes, optional structured AI output and bias fields from the server.
