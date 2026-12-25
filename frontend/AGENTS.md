# ACIRO Frontend — Agent Guide

Context for AI agents and developers working in this directory.

## What this is

**ACIRO** (AI-powered security analyst assistant) is a React SPA for security teams to detect incidents, review AI reasoning traces, and manage system configuration.

The frontend connects to the FastAPI backend at `http://localhost:8000/api`. **Config, chaos, and query endpoints are live.** Dedicated incident/log REST routes are not on the server yet — query results use a session-scoped store. See [Integration status](#integration-status).

## Commands

Run all commands from `frontend/`:

| Command | Purpose |
|---------|---------|
| `pnpm i` | Install dependencies |
| `pnpm dev` | Start Vite dev server (http://localhost:5173) |
| `pnpm build` | Production build to `dist/` |
| `pnpm preview` | Serve the production build locally |
| `pnpm test:run` | Run the test suite once in CI/non-interactive mode |

**Requirements:** Node.js 18+ and pnpm 11+. Build scripts for `esbuild` and `@tailwindcss/oxide` are allowlisted in `pnpm-workspace.yaml` (required by pnpm 11).

**Environment:** Optional `frontend/.env.local`:

```env
VITE_API_URL=http://localhost:8000/api
```

Default is `http://localhost:8000/api` via `src/app/config/constants.ts` if unset.

**Full stack setup:** See the repo root [README.md](../README.md). Backend must run separately in another terminal.

## Tech stack

- **React 18** + **TypeScript** + **Vite 6**
- **React Router 7** for routing
- **Tailwind CSS v4** via `@tailwindcss/vite`
- **shadcn/ui** components (Radix UI primitives) in `src/app/components/ui/`
- **Lucide React** icons
- **Sonner** toasts

## Directory layout

```
frontend/
├── src/
│   ├── main.tsx                 # Entry point
│   ├── app/
│   │   ├── App.tsx              # Routes + auth guards
│   │   ├── components/
│   │   │   ├── layout/          # AppLayout, ThemeToggle, ProtectedLayout
│   │   │   ├── QueryAnswerPanel.tsx  # LLM answer display (Threat Map)
│   │   │   ├── ui/              # shadcn/ui primitives
│   │   │   └── figma/           # Figma export helpers
│   │   ├── config/
│   │   │   └── constants.ts     # Strings, ARIA labels, API_CONFIG
│   │   ├── pages/
│   │   │   ├── Login.tsx
│   │   │   ├── ThreatMap.tsx
│   │   │   ├── ReasoningDashboard.tsx
│   │   │   └── AdminPanel.tsx
│   │   ├── services/
│   │   │   ├── api.ts           # Single data layer — all fetch() calls here
│   │   │   ├── queryAdapter.ts  # POST /api/query response → Incident / UI types
│   │   │   └── incidentStore.ts # sessionStorage for query-derived incidents
│   │   └── types/
│   │       └── api.ts           # TypeScript API contract
│   └── styles/
├── vite.config.ts
├── tsconfig.json
├── pnpm-workspace.yaml
└── package.json
```

## Routes and auth

| Path | Page | Access |
|------|------|--------|
| `/login` | Login | Public |
| `/` | Threat Map | Authenticated users |
| `/reasoning/:id` | Reasoning Dashboard | Authenticated users |
| `/admin` | Admin Panel | Admin role only |

Auth is **client-side only** (no backend login). User JSON is stored under `localStorage` key `aciro_user`.

**Demo credentials:**
- Admin: `admin` / `admin123`
- Regular: `user` / `user123`

Route guards live in `App.tsx`: `ProtectedRoute` and `AdminRoute`.

## Architecture conventions

### Data layer

- **`src/app/services/api.ts`** — single integration point. Each exported function maps to one backend endpoint. Uses shared `fetchJson()` and `ApiError` for HTTP errors and FastAPI `detail` messages.
- **`src/app/services/queryAdapter.ts`** — maps `BackendQueryResponse` to `QueryResult` (incidents + display shapes). **Does not invent** severity, confidence, recommended actions, bias checks, or playbook body text.
- **`src/app/services/incidentStore.ts`** — persists query results in `sessionStorage` so Reasoning Dashboard works after navigation.
- **`src/app/types/api.ts`** — TypeScript contract. Keep aligned with backend response shapes.
- **`src/app/config/constants.ts`** — user-facing strings (`STRINGS`, `ARIA_LABELS`), `API_CONFIG.BASE_URL`.

**Rules:**
1. Pages call `api.ts` only — never `fetch` directly in components.
2. Add new endpoints in `api.ts` before wiring pages.
3. Put UI copy in `constants.ts`, not inline in JSX.
4. **Do not infer** model confidence, severity, recommended actions, or bias verification in the adapter — only display data from the API or parsed LLM text.

### UI layer

- Path alias `@/` resolves to `src/`.
- Monochrome tactical theme in `styles/theme.css` (`cyber-chamfer` utilities).
- Dark mode via `ThemeToggle` (preference key `aciro-theme`).

## Integration status

| Endpoint | Frontend function | Status |
|----------|-------------------|--------|
| `GET /api/config` | `getSystemConfig()` | **Live** |
| `PUT /api/config` | `updateSystemConfig()` | **Live** |
| `POST /api/chaos/generate` | `generateChaosLogs()` | **Live** — Admin Panel result card |
| `POST /api/query` | `submitQuery()` | **Live** — Threat Map search bar (Enter); 180s timeout |
| `GET /api/incidents` | `getIncidents()` | Store first; API fallback; `[]` on 404 |
| `GET /api/incidents/:id/trace` | `getIncidentDetail()` | Store first; API fallback |
| `GET /api/logs` | `getLogCorpus()` | Calls API; returns `[]` on 404 |
| `POST /api/logs/upload` | `uploadLogFile()` | Calls API; backend not implemented |

**Query flow:** Threat Map search → `submitQuery()` → `queryAdapter.adaptQueryResponse()` → `incidentStore` → incident cards + `QueryAnswerPanel`. Reasoning Dashboard reads from store by `incident_id`.

## Backend API contract

Base URL: `/api` (prefixed by `VITE_API_URL`).

### Live types

- **SystemConfig** — `model_version`, `playbook_version`, `bias_proxies`, `log_retention_days`, `auto_block_threshold`
- **ChaosGenerateResponse** — `{ success: boolean }`
- **BackendQueryResponse** — `{ answer, brute_force, data_exfiltration }` (attack fields are JSON strings)
- **QueryResult** — adapted `{ answer, mitigations, incidents, incidentDetails }`
- **BiasProxyConfig** — `field_name`, `is_blocked`, `description`

### Query-derived UI types (from adapter, not backend `Incident` model)

- **Incident** — `incident_id`, `timestamp`, `attack_type`, `iocs`, `affected_assets`, `summary` (from detector JSON). Optional `severity`, `recommended_action`, `confidence_score`, `status` only when a future backend provides them.
- **IncidentDetail** — extends Incident with `reasoning_trace`, `playbook_citations` (page refs from LLM answer only), `raw_logs`
- **LogCorpusEntry** — `id`, `timestamp`, `log_type`, `source`, `content`, `processed` (backend route not implemented)

Full types: `src/app/types/api.ts`.

## Pages (feature summary)

### Threat Map (`/`)
Search bar submits natural-language queries to `POST /api/query` on **Enter**. Shows **Analysis Response** panel (parsed LLM mitigations) and incident cards from detector JSON. Stats: total, brute force, data exfiltration counts. Text filter applies to loaded incidents after query.

### Reasoning Dashboard (`/reasoning/:id`)
Tabs: Reasoning Trace, Playbook Page References, IoCs, Raw Logs. Loads `getIncidentDetail(id)` from session store (or API when implemented). No Bias Check tab — bias verification is not returned by the query API.

### Admin Panel (`/admin`)
- **Log Corpus** — upload (no backend), chaos generate (live), download local list
- **Bias Controls** — live via config API
- **System Config** — retention, auto-block threshold (live)

Chaos runs show a **Last Chaos Engine Run** panel with JSON response and copy button.

## Accessibility (WCAG 2.1 AA)

- Target contrast 4.5:1+; ratios documented in `WCAG_CONTRAST` and inline comments.
- Skip-to-content link, ARIA landmarks, keyboard navigation, focus rings.
- Use `ARIA_LABELS` and patterns from existing pages.

## Cross-team integration

| Team | Integration point |
|------|-------------------|
| Backend | `GET/PUT /config`, `POST /chaos/generate`, `POST /query` consumed; need persistent `GET /incidents`, logs, upload |
| AI/ML | `POST /api/query` returns `{ answer, brute_force, data_exfiltration }`; frontend adapter maps to UI |
| Chaos | `SUPABASE_DB_URL` required for chaos button and detector reads during query |

See also [backend/AGENTS.md](../backend/AGENTS.md).

## Known limitations

- Client-side demo auth only
- Incidents are **session-scoped** (cleared when browser tab closes) until `GET /api/incidents` exists
- Log upload fails until backend implements `POST /logs/upload`
- Query does not send Admin `bias_proxies` or uploaded log files (router fields commented out)
- No WebSocket / real-time updates
- `ProtectedLayout.tsx` is unused (Next.js leftover)

## Coding guidelines for agents

1. **Minimal diffs** — match existing patterns.
2. **Types first** — extend `types/api.ts` before `api.ts` or pages.
3. **Constants for copy** — `STRINGS` / `ARIA_LABELS`.
4. **Keep pages decoupled** — pages → `api.ts` only.
5. **Preserve WCAG** — ARIA, focus, contrast.
6. **Do not remove** Vite plugins (React + Tailwind required).
7. **pnpm 11** — add install-script deps to `allowBuilds` in `pnpm-workspace.yaml`.

## Figma export notes

Asset imports use `figma:asset/<filename>` (Vite resolver → `src/assets/`).
