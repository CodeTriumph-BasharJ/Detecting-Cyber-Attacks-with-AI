# SUB-TEAM TECHNICAL CONTACT


## 1. TECH STACK

### Languages
- Node.js
- Python

### Frameworks / Libraries
- 

### Tools / Platforms
- npm
- Figma

---

## 2. APIs & EXTERNAL SERVICES

List any APIs your team plans to use.

### API

**API Name:** RESTapi
**Purpose:** Backend
**Input:**  
**Output:**  

### API Endpoints Expected

| Endpoint | Method | Purpose | Request | Response |
|----------|--------|---------|---------|----------|
| `/api/incidents` | GET | List all incidents | - | `Incident[]` |
| `/api/incidents/:id/trace` | GET | Get incident details | - | `IncidentDetail` |
| `/api/query` | POST | Submit new query | `QueryRequest` | `QueryResponse` |
| `/api/config` | GET | Get system config | - | `SystemConfig` |
| `/api/config` | PUT | Update config | `Partial<SystemConfig>` | `SystemConfig` |
| `/api/logs` | GET | Get log entries | - | `LogCorpusEntry[]` |
| `/api/logs/upload` | POST | Upload log file | `FormData` | `{status, entries_added}` |

> Repeat this section as needed.

---

## 3. DATA OWNERSHIP

### What data does your team PRODUCE?

- **Format (JSON, CSV, etc.):** Json
- **Description:**  

export interface Incident {
  incident_id: string;
  timestamp: string;
  attack_type: AttackType;
  severity: SeverityLevel;
  iocs: IoC[];
  affected_assets: string[];
  summary: string;
  recommended_action: RecommendedAction;
  confidence_score: number;
  status: "NEW" | "INVESTIGATING" | "RESOLVED" | "FALSE_POSITIVE";
}

export interface IncidentDetail extends Incident {
  reasoning_trace: ReasoningStep[];
  playbook_citations: PlaybookCitation[];
  raw_logs: string[];
  bias_check: {
    demographic_fields_ignored: string[];
    decision_based_on: string[];
    bias_score: number;
  };
}

export interface QueryResponse {
  status: "success" | "error";
  incident?: Incident;
  message?: string;
}

export interface SystemConfig {
  model_version: string;
  playbook_version: string;
  bias_proxies: BiasProxyConfig[];
  log_retention_days: number;
  auto_block_threshold: number;
}

export interface LogCorpusEntry {
  id: string;
  timestamp: string;
  log_type: string;
  source: string;
  content: string;
  processed: boolean;
}


### What data does your team CONSUME?

- **Source team:**  
- **Expected format:**  
- **Description:**  

---

## 4. DATA EXCHANGE PLAN

### How will other teams access your data?

- 

### Details

- 

---

## 5. DEPENDENCIES

### Which teams do you depend on?

- 

### Which teams depend on you?

- 

---

## 6. RISKS & ASSUMPTIONS

### Risks

- 

### Assumptions

- 

---

## 7. ADDITIONAL NOTES

- Sprint 2 DevOps scope is CI, automated tests, and local container smoke
  testing. VM deployment is deferred until Sprint 3 readiness work.

---

## CI/CD Pipeline

GitLab uses the root `.gitlab-ci.yml` file. Pipelines run for merge requests
and for the default branch only.

### Stages

| Stage | Jobs | Purpose |
|---|---|---|
| `verify` | `python:syntax`, `backend:import-smoke`, `compose:config` | Catch syntax/import errors and invalid Compose config early. |
| `unit_test` | `backend:unit`, `chaos:test`, `classification:test` | Run stable unit tests and give teams a shared backend test location. |
| `build` | `frontend:build`, `backend:docker-build`, `frontend:docker-build` | Build the frontend assets and both Sprint 2 containers. |
| `integration_test` | `integration:jmeter` | Start backend/frontend with Compose and run JMeter against live services. |
| `security` | `security:secret-scan` | Block obvious committed secrets, including Groq-style `gsk_...` keys. |

### Sprint 2 Containers

Only two containers are in scope for Sprint 2:

| Service | Source | Runtime | Host Port |
|---|---|---|---|
| `backend` | `backend/` | FastAPI through `uvicorn main:app` | `8000` |
| `frontend` | `frontend/` | Vite build served by nginx | `5173` |

LLM/RAG/classifier/data work should integrate through backend code or future
backend dependencies for now. They are not separate Compose services in Sprint
2 unless the full team changes the container plan.

### Test Locations

| Test Type | Location | CI Job |
|---|---|---|
| Backend unit tests | `backend/tests/` | `backend:unit` |
| Chaos engine tests | `db_sim/test_*.py` | `chaos:test` |
| Classification tests | `classification_tool/tests/` | `classification:test` |
| JMeter integration smoke | `tests/Integration_tests.jmx` | `integration:jmeter` |

The JMeter file targets Compose service names (`backend` and `frontend`), not
external websites. Other teams should add backend-affecting unit tests under
`backend/tests/` or a clearly owned subfolder there.

Do not commit real `.env` files or API keys. If a key has ever appeared in Git
history or a shared branch, rotate it before using it again.

---

## Final Sprint Verification Commands

Run the four-detector release check from the repository root:

```bash
python -m classification_tool.app.verification.four_detector_release_check
```

This is the deterministic replacement for the one-click detector demo. It
exercises brute force, data exfiltration, lateral movement, and privilege
escalation with production thresholds, and covers:

- positive cases that must alert for all four detectors
- negative cases that must not alert for all four detectors
- the exact EVT-9901 to EVT-9904 trap through all four detectors with zero alerts
- evidence that protected bias fields are stripped before detector input

Run the release-critical CI-equivalent suites locally when dependencies are
available:

```bash
python -m compileall -q backend db_sim classification_tool llm_engine
python -m pytest backend/tests --ignore=backend/tests/test_rag_retreival.py --ignore=backend/tests/test_llm.py -vv
python -m pytest db_sim -vv
python -m pytest classification_tool/tests -vv
cd frontend && pnpm install --frozen-lockfile && pnpm test:run && pnpm build
```

For A/B deployed smoke evidence, capture the live environment output for:

- `POST /api/chaos/generate`
- `GET /api/logs` with visible fresh seed/count
- `POST /api/query`
- `GET /api/incidents`
- `GET /api/incidents/{incident_id}/trace`
- frontend Threat Map render showing the detected incidents

Label any check that needs `SUPABASE_DB_URL`, `GROQ_API_KEY`, or deployed
environment access as unavailable if those are not present. Do not claim
coverage, CI blocking, Swagger completeness, or deployed-path success without
captured evidence.
