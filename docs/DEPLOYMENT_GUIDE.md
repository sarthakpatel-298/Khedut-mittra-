# KhedutMitra AI — Deployment Guide (Vercel + Render + Supabase)

This guide deploys **KhedutMitra AI** using free-tier cloud infrastructure suitable for **LJ Innovation Village 2027** demonstration.

---

## 1. Current Free-Tier Hosting Limitations (Verify Before Launch)

| Platform | Plan | Key Limits | Important Gotcha for Demo Day |
| :--- | :--- | :--- | :--- |
| **Vercel** | Hobby ($0) | 100 GB bandwidth/mo, non-commercial personal use only, 4h CPU/mo | SPA rewrites required (`frontend/vercel.json` is already configured) |
| **Render** | Free ($0) | 750 free instance hours/mo, 5 GB bandwidth/mo | **Web services sleep after 15 min idle** — first request takes **30–60s cold start**. Note: Render's Free *Postgres* expires after 30 days, so use **Supabase** instead. |
| **Supabase** | Free ($0) | 500 MB Postgres DB, 5 GB egress/mo, 50K MAUs, 2 active projects, **no automated backups** | **Pauses after 7 days of low/no traffic** — manually unpause in Supabase dashboard before judging day! |

> **Demo-Day Tip:** 10 minutes before presenting to judges, hit `https://<your-render-url>/api/v1/health/ready` once so Render wakes up and confirms Supabase is active! Optionally configure a free uptime monitor (e.g., UptimeRobot) to ping `/api/v1/health/live` every 10 minutes during the competition week.

---

## 2. Step A — Prepare GitHub Repository

Verify secrets & temporary artifacts are excluded (`.gitignore` already ignores `.env`, `*.db`, `backend/storage/`, `node_modules/`, `.venv/`, `dist/`):

```powershell
cd c:\khedutmittraAI
git status
# Make sure NO .env files or khedutmitra.db appear!
git init
git add .
git commit -m "Prepare KhedutMitra AI for LJ Innovation Village 2027 deployment"
# Create an empty GitHub repo, then:
git remote add origin https://github.com/<your-username>/khedutmitra-ai.git
git branch -M main
git push -u origin main
```

> **Note on ML Artifacts:** Ensure `ml/artifacts/` (`model.joblib` & the 9.23 MB `model.onnx`) **are** committed to Git (they are small enough for standard Git — well under GitHub's 100 MB limit) so Render can load all 3 models immediately on boot.

---

## 3. Step B — Database Setup on Supabase (PostgreSQL)

1. Go to [supabase.com](https://supabase.com/) → **New Project**.
2. Choose a strong database password and region closest to Gujarat (e.g., **Mumbai — `ap-south-1`**).
3. Under **Connect → Connection String → URI** (Session Pooler recommended for IPv4 compatibility on Render), copy the URI.
4. Note: KhedutMitra's `config.py` automatically converts `postgres://` or `postgresql://` into `postgresql+psycopg://` — no manual scheme editing required.
5. **Security Checklist:**
   - Do not expose the database password in client code or Git.
   - Change or disable the sample demo account (`demo@khedutmitra.in`) before opening public farmer signups.
   - Export periodic SQL backups manually (`pg_dump`), since Supabase Free includes no automated backups.

---

## 4. Step C — Backend Deployment on Render (FastAPI)

Option 1 (Recommended — Blueprint):
1. Open [render.com](https://render.com/) → **New → Blueprint** → connect your GitHub repo.
2. Render automatically reads [`render.yaml`](../render.yaml):
   - Root directory: `backend`
   - Build: `pip install --upgrade pip && pip install -r requirements.txt`
   - Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/api/v1/health/live`
   - Auto-generates strong `SECRET_KEY`
3. Fill in environment variables in Render Dashboard:
   - `DATABASE_URL` → your Supabase PostgreSQL URI
   - `CORS_ORIGINS` → `https://<your-vercel-app>.vercel.app` (exact origin, no wildcard `*`!)
   - `DATA_GOV_IN_API_KEY` → *(optional)* free Agmarknet key from `data.gov.in`
   - `GEMINI_API_KEY` → *(optional)* free-tier Gemini key for AI Assistant phrasing
4. Deploy and verify `https://<your-render-url>/api/v1/health` returns `"status": "ok"`, `"database_ok": true`, and `"database_dialect": "postgresql"`.

> **Important Note on `ML_ARTIFACTS_DIR`:** With `rootDir: backend`, `../ml/artifacts` points to the repo's `ml/artifacts/` folder. Confirm Render includes the parent directory (or switch to a Docker service built from the repo root if Render restricts access outside `rootDir`).

---

## 5. Step D — Frontend Deployment on Vercel (React + Vite)

1. Open [vercel.com](https://vercel.com/) → **Add New Project** → import your GitHub repo.
2. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://<your-render-url>/api/v1` (no trailing slash!)
4. Deploy! [`frontend/vercel.json`](../frontend/vercel.json) handles SPA route refreshes and adds security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
5. Copy the resulting Vercel URL and add it to Render's `CORS_ORIGINS`, then trigger a quick redeploy on Render.

---

## 6. Local Development Commands

```powershell
# Backend (Terminal 1)
cd c:\khedutmittraAI\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Frontend (Terminal 2)
cd c:\khedutmittraAI\frontend
npm.cmd run dev

# Automated Tests
cd c:\khedutmittraAI\backend; .\.venv\Scripts\python.exe -m pytest -v
cd c:\khedutmittraAI\frontend; npm.cmd test
```

