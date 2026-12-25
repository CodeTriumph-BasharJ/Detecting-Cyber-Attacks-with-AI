# Backend Tests

## Test Overview

| File | What it tests | Speed | External deps |
|---|---|---|---|
| `test_health.py` | App metadata + health endpoint | Fast | None |
| `test_chaos.py` | Chaos router error handling | Fast | None (mocked) |
| `test_rag_retreival.py` | RAG retrieval from vector store | Medium | Vector store |
| `test_llm.py` | Full LLM pipeline end-to-end | Slow (~3 min) | Groq API + Supabase |

## Prerequisites

All tests:
- Python 3.12 (3.9 won't work due to AI package requirements)
- Fast backend tests only: `pip install -r backend/requirements.txt`
- RAG/LLM tests: `pip install -r requirements.txt`

`test_rag_retreival.py`:
- Vector store built at `cp2/llm_engine/llama_model/`

`test_llm.py`:
- `.env` at `cp2/.env` with `GROQ_API_KEY` and `SUPABASE_DB_URL` set
- Vector store built at `cp2/llm_engine/llama_model/`

## Running

From `cp2/backend/`:

```bash
# Fast unit tests — no external deps
py -m pytest tests/test_health.py tests/test_chaos.py -v

# RAG retrieval — needs vector store
py -m pytest tests/test_rag_retreival.py -v

# Full LLM pipeline — hits live Groq + Supabase (~3 min)
py -m pytest tests/test_llm.py -v

# Everything
py -m pytest tests/ -v
```

## Test Descriptions

### test_health.py
Two unit tests against the FastAPI app — no network calls.
- `test_backend_app_metadata` — checks `app.title == "ACIRO API"` and `app.version == "1.0.0"`
- `test_health_check_contract` — calls `health_check()` directly and validates the response shape

### test_chaos.py
Four tests against the chaos router with a mocked `generate_log`. No Supabase or external calls needed.
- `test_chaos_generate_success` — happy path returns `{"success": True}`
- `test_chaos_generate_supabase_failure_raises_500` — `RuntimeError` from `generate_log` surfaces as HTTP 500
- `test_chaos_generate_500_detail_contains_error` — the 500 detail includes the underlying error message
- `test_chaos_generate_missing_script_raises_500` — `FileNotFoundError` also surfaces as HTTP 500

### test_rag_retreival.py
Three parametrized tests hitting the `/debug/rag/retrieval` endpoint via a minimal test app. Validates that the vector store returns the correct chunks for known playbook queries (Pages 3, 9, and 27–28).

### test_llm.py
Five tests exercising the full LLM pipeline (`Query_LLM`) against live Groq + Supabase.
- `test_metadata` — validates the Supabase `Dummy_Data` table has the expected columns and all-String dtypes
- `test_embedded_playbook_brute_force_attack` — asks for a brute-force mitigation with a step/page reference, checks the answer contains one
- `test_embedded_playbook_data_exfiltration_attack` — same for data-exfiltration
- `test_brute_force_embedding` — checks the brute-force attack log embedding surfaces user IDs matching `u\d+_\w+`
- `test_data_exfiltration_embedding` — same for data-exfiltration

## GitLab CI

The actual job in `cp2/.gitlab-ci.yml` is `backend:unit`:

```yaml
backend:unit:
  stage: unit_test
  image: python:3.12-slim
  extends: .python-cache
  before_script:
    - python -m pip install --upgrade pip
    - python -m pip install -r backend/requirements.txt pytest
  script:
    - python -m pytest backend/tests --ignore=backend/tests/test_rag_retreival.py --ignore=backend/tests/test_llm.py -vv
```

This runs the fast backend tests only. `rag-retrieval-tests:unit` and `llm:unit` are manual jobs because they need the vector store, LLM dependencies, and/or live `GROQ_API_KEY` and `SUPABASE_DB_URL` values.
