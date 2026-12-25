# ACIRO Frontend — Next Steps & Completion Checklist

**Audience:** Frontend team  
**Last updated:** July 7, 2026  
**Related docs:** [frontend/AGENTS.md](./AGENTS.md), [docs/frontend-integration-plan.md](../docs/frontend-integration-plan.md), [backend/AGENTS.md](../backend/AGENTS.md)

---

## Executive summary

The frontend has completed **Phases 0–4** of backend integration (config, chaos, query flow, mock removal). The core data layer (`api.ts`, `queryAdapter.ts`, `incidentStore.ts`) and main pages (Threat Map, Reasoning Dashboard, Admin Panel) are wired.

**What remains:**
1. **Finish Phase 3** — implement the missing `QueryAnswerPanel` component
2. **Complete Phase 5** — polish error UX and disable unavailable features
3. **Add tests** — especially for `queryAdapter.ts`
4. **Coordinate with backend/AI** — persistent incidents, log corpus, richer query payload

---

## Current integration status

| Feature | Status | Notes |
|---------|--------|-------|
| `GET/PUT /api/config` | ✅ Live | Admin Panel |
| `POST /api/chaos/generate` | ✅ Live | Requires `SUPABASE_DB_URL` on backend |
| `POST /api/query` | ✅ Live | Threat Map search (Enter); 180s timeout |
| Query adapter + session store | ✅ Done | `queryAdapter.ts`, `incidentStore.ts` |
| Reasoning Dashboard | ✅ Done | Reads from session store by `incident_id` |
| `QueryAnswerPanel` | ❌ **Missing** | Imported in Threat Map but file does not exist |
| `GET /api/incidents` | ⚠️ Workaround | Session store only; API fallback returns `[]` on 404 |
| `GET /api/incidents/:id/trace` | ⚠️ Workaround | Session store only |
| `GET /api/logs` | ⚠️ Stub | Returns `[]` on 404 |
| `POST /api/logs/upload` | ❌ Fails | UI exists; backend not implemented |
| Query sends `bias_proxies` / `log_file` | ❌ Not wired | Backend router fields commented out |
| Vitest test suite | ❌ Missing | Scripts exist in `package.json`; no tests/config |
| Demo auth | ✅ By design | Client-side `localStorage` only |

---

## Priority 1 — Complete Phase 3 (blocking)

### Implement `QueryAnswerPanel.tsx`

**Location:** `src/app/components/QueryAnswerPanel.tsx`  
**Consumed by:** `src/app/pages/ThreatMap.tsx` (after successful query)

**Props (suggested):**
```ts
interface QueryAnswerPanelProps {
  query: string;
  result: QueryResult;
}
```

**Requirements:**
- Display the submitted query text
- Show `result.answer` (cleaned LLM text from adapter)
- Render `result.mitigations` as numbered items (title, body, page refs)
- Use strings from `src/app/config/constants.ts`:
  - `QUERY_ANSWER_TITLE`
  - `QUERY_ANSWER_EMPTY`
  - `BTN_VIEW_FULL_ANSWER` / `BTN_HIDE_ANSWER` (expand/collapse for long answers)
- Follow existing WCAG patterns (ARIA labels, focus rings, `cyber-chamfer` styling)
- **Do not invent** severity, confidence, or recommended actions — only display parsed API/LLM data

**Acceptance criteria:**
- [ ] `pnpm build` succeeds without missing-import errors
- [ ] After a successful Threat Map query, Analysis Response panel appears above stats
- [ ] Empty answer shows `QUERY_ANSWER_EMPTY`
- [ ] Mitigations with `(Source N, page M)` show page refs

---

## Priority 2 — Phase 5 polish (frontend-only)

These require **no backend changes**.

| Task | File(s) | Details |
|------|---------|---------|
| Disable log upload with messaging | `AdminPanel.tsx`, `constants.ts` | Upload fails today; disable button or show "Coming soon" instead of a failing action |
| Show query error hints | `ThreatMap.tsx` | Surface `QUERY_ERROR_HINT` when query fails (e.g. missing `GROQ_API_KEY` / `SUPABASE_DB_URL`) |
| Optional health indicator | `AppLayout.tsx` or `api.ts` | Ping `GET /` on load; show backend online/offline badge |
| Remove dead code | `ProtectedLayout.tsx` | Unused Next.js leftover (optional cleanup) |

**Acceptance criteria:**
- [ ] Log upload does not silently fail — user sees clear "not available" state
- [ ] Query timeout / network errors show actionable hint text
- [ ] (Optional) Health badge reflects backend reachability

---

## Priority 3 — Tests

Vitest is in `package.json` (`pnpm test:run`) but there are no test files yet.

**Recommended first tests:** `src/app/services/queryAdapter.ts`

| Test case | Input | Expected |
|-----------|-------|----------|
| `parseAttackJson` | Valid JSON array string | Parsed incidents |
| `parseAttackJson` | Empty / invalid JSON | `[]` (no throw) |
| `parseMitigations` | Numbered `**Title**:` markdown | `MitigationItem[]` with page refs |
| `adaptQueryResponse` | Full `BackendQueryResponse` | `QueryResult` with incidents + details |
| `cleanAnswerText` | Text with `End of Query Answer` | Stripped footer |

**Acceptance criteria:**
- [ ] `vitest.config.ts` (or inline Vite config) exists
- [ ] `pnpm test:run` passes in CI/non-interactive mode

---

## Priority 4 — When backend ships new endpoints

Frontend stubs already exist in `api.ts`. When backend implements these, verify types and UX — minimal wiring expected.

### `GET /api/incidents` + `GET /api/incidents/:id/trace`

**Current behavior:** `getIncidents()` / `getIncidentDetail()` check `incidentStore` first, then call API.

**Frontend tasks:**
- [ ] Confirm response shapes match `types/api.ts` (`Incident`, `IncidentDetail`)
- [ ] Decide whether to keep `sessionStorage` as cache or rely on API only
- [ ] Update empty states on Threat Map when no query has been run but incidents exist server-side
- [ ] Update `AGENTS.md` integration table

### `GET /api/logs` + `POST /api/logs/upload`

**Current behavior:** Admin Panel calls both; upload fails; corpus list is empty.

**Frontend tasks:**
- [ ] Re-enable upload button when backend is live
- [ ] Refresh log list after successful upload
- [ ] Handle `entries_added` in success toast (already partially wired)

---

## Priority 5 — When backend enables richer query (coordination)

Backend `routers/ai.py` has `bias_proxies` and `log_file` **commented out**. When enabled:

### Extend `submitQuery()` in `api.ts`

**Current request:** `FormData` with `query` only.

**Target request:**
```
multipart/form-data:
  - query         (string)
  - bias_proxies  (JSON string from SystemConfig)
  - log_file      (File, optional)
```

**Frontend tasks:**
- [ ] Extend `QueryRequest` type in `types/api.ts`
- [ ] Append `bias_proxies` from `getSystemConfig()` to `FormData`
- [ ] Append optional `log_file` to `FormData`
- [ ] **Cross-page state:** Admin Panel `selectedFile` is local state today — Threat Map cannot access it. Options:
  - Store uploaded file reference in `sessionStorage` / shared React context
  - Or pass "use corpus from Supabase" flag only (if backend reads DB directly)

**Blocked until:** Backend uncomments and tests `bias_proxies` + `log_file` in `POST /api/query`.

---

## Priority 6 — When AI/backend provides richer response fields

The adapter **intentionally does not invent** these fields. Types and some UI strings already exist for future use.

| Field | Type location | UI work when available |
|-------|---------------|------------------------|
| `severity` | `Incident` in `types/api.ts` | Severity badges on Threat Map cards |
| `recommended_action` | `Incident` | Action chip on cards |
| `confidence_score` | `Incident` | Confidence display (constants exist) |
| Bias verification | Not in API yet | Restore Bias Check tab (`TAB_BIAS` in constants) |

**Frontend tasks:**
- [ ] Map new fields in `queryAdapter.ts` only if backend sends them
- [ ] Add UI components — do not infer values client-side
- [ ] Update Reasoning Dashboard tabs if bias data is returned

---

## Architecture rules (do not break)

1. **Pages call `api.ts` only** — no direct `fetch` in components
2. **Types first** — extend `types/api.ts` before `api.ts` or pages
3. **Copy in `constants.ts`** — not inline in JSX
4. **Adapter only maps real data** — no invented severity, confidence, bias, or playbook body text
5. **Minimal diffs** — match existing patterns and styling

---

## Query flow reference

```
Threat Map (Enter)
  → submitQuery()           [api.ts]
  → POST /api/query         [backend]
  → adaptQueryResponse()    [queryAdapter.ts]
  → setQueryResult()        [incidentStore.ts]
  → QueryAnswerPanel + incident cards
  → /reasoning/:id          [getIncidentDetail from store]
```

**Backend response shape:**
```json
{
  "answer": "<LLM mitigation text>",
  "brute_force": "<JSON string — attack array>",
  "data_exfiltration": "<JSON string — attack array>"
}
```

Attack JSON entries look like:
```json
{
  "attack_type": "BRUTE_FORCE",
  "iocs": {
    "event_ids": { "ATK-001": "2024-..." },
    "user_id": "...",
    "session_id": "...",
    "ip_address": "...",
    "failed_attempt_count": 10
  }
}
```

---

## Manual test checklist

| # | Action | Expected |
|---|--------|----------|
| 1 | `pnpm dev` + backend on `:8000` | App loads |
| 2 | Admin → Run Chaos Engine | Success toast or clear Supabase error |
| 3 | Threat Map → Enter query | Analysis panel + incident cards |
| 4 | Click Investigate | Reasoning Dashboard tabs populate |
| 5 | Refresh tab | Query results persist (`sessionStorage`) |
| 6 | New browser tab | No query results (session-scoped) |
| 7 | `pnpm build` | Production build succeeds |
| 8 | `pnpm test:run` | Tests pass (once added) |

---

## Suggested work breakdown (PRs)

| PR | Scope | Owner | Depends on |
|----|-------|-------|------------|
| **PR 1** | `QueryAnswerPanel.tsx` | Frontend | — |
| **PR 2** | Phase 5 polish (upload disable, error hints) | Frontend | — |
| **PR 3** | `queryAdapter` unit tests | Frontend | — |
| **PR 4** | Wire incidents/logs REST when backend ships | Frontend + Backend | Backend routes |
| **PR 5** | Query `bias_proxies` + `log_file` + cross-page file state | Frontend + Backend + AI | Router enabled |
| **PR 6** | Severity/confidence/bias UI | Frontend + AI | API fields |

---

## Environment dependencies

| Variable | Where | Needed for |
|----------|-------|------------|
| `VITE_API_URL` | `frontend/.env.local` (optional) | API base URL (default `http://localhost:8000/api`) |
| `GROQ_API_KEY` | `backend/.env` | Query / LLM |
| `SUPABASE_DB_URL` | `backend/.env` | Chaos generate + detectors during query |

Frontend does **not** need backend secrets in `.env.local`.

---

## Questions for other teams

| Question | Team | Blocks |
|----------|------|--------|
| When will `GET /api/incidents` and trace routes ship? | Backend | Persistence across sessions |
| When will `GET/POST /api/logs*` ship? | Backend | Log corpus + upload |
| When will `bias_proxies` + `log_file` be enabled on query? | Backend + AI | Admin bias affecting analysis |
| Will query return structured `Incident[]` instead of JSON strings? | AI | Optional adapter simplification |
| Will severity / confidence / bias be server-provided? | AI + Backend | Richer incident cards |

---

## Bottom line

**Complete now (frontend-only):**
1. `QueryAnswerPanel.tsx`
2. Phase 5 polish
3. Tests for `queryAdapter.ts`

**Prepare for / coordinate:**
- Persistent incidents and log corpus when backend routes land
- Richer query request (`bias_proxies`, `log_file`) when router is enabled
- Richer incident fields when AI/backend provides them

**Out of scope for this sprint:**
- Real authentication
- WebSockets / real-time updates
- Client-side inference of security metadata
