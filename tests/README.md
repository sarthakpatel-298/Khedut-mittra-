# Tests (`tests/`)

Cross-cutting test plan and organization for the 2–3 member team:

- `backend/tests/test_api.py` — Active FastAPI integration tests (run via `pytest` from `backend/`).
- `tests/api/` — Contract & regression test checklists across `/api/v1/*`.
- `tests/ml/` — Model artifact sanity, schema drift, and abstention checks.
- `tests/e2e/` — Manual & Playwright user-journey scripts (multilingual `gu`/`hi`/`en`, mobile viewport, offline API fallback).

Run the active backend suite:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

