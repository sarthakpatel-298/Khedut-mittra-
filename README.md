# KhedutMitra AI

> **Smarter Farming. Better Decisions. Higher Profits.**  
> **LJ Innovation Village 2027** — Multilingual (`ગુજરાતી` · `हिन्दी` · `English`), software-only farming decision-support platform designed for farmers across **Gujarat**, starting with **Rajkot & Saurashtra**.

![Status](https://img.shields.io/badge/Status-Verified_Prototype-1B5E20)
![Tests](https://img.shields.io/badge/Pytest-15%2F15_Passed-2E7D32)
![Frontend Tests](https://img.shields.io/badge/Vitest-5%2F5_Passed-2E7D32)
![Languages](https://img.shields.io/badge/Languages-GU%20%7C%20HI%20%7C%20EN-C97A2B)
![Hardware](https://img.shields.io/badge/IoT_Hardware-None_Required-8D6E63)

---

## Why KhedutMitra AI?

Farmers in Saurashtra make high-stakes decisions every season—**what to sow, how much to spend, how to handle leaf disease, when to sell, and which APMC mandi nets the most after transport**—using fragmented, English-heavy tools that often hide demo or stale data behind "AI" labels.

**KhedutMitra AI** unites the entire season workflow in one mobile-first, zero-hardware web application localized for **Rajkot & Saurashtra** (supporting **Saurashtra bigha** and **₹/20 kg *man*** alongside standard units).

---

## Core Modules (15 Routes)

| Module | Route | Key Capability |
| :--- | :--- | :--- |
| **Smart Crop Planner** | `/crop-planner` | Hard Gujarat agronomic filters + `XGBoost` (`v2-xgboost`) top-3 suitability ranker |
| **Market Price Intelligence** | `/market-prices` | 11 Saurashtra APMCs, MSP overlays, `₹/qtl` ↔ `₹/20 kg`, chronological `7d`/`14d`/`30d` forecasts (`p10–p90` bands) |
| **AI Crop Health Assistant** | `/crop-health` | EXIF-stripped photo upload + `MobileNetV2` ONNX (`38` PlantVillage classes) + honest `unsupported_crop` abstention & KVK referral |
| **Farm Economics Manager** | `/economics` | Expense ledger, break-even price, ROI, profit margin & multi-crop scenario comparison |
| **Smart Selling Assistant** | `/smart-selling` | Leaflet/OpenStreetMap mandi finder ranking yards by net revenue after transport, market fees & handling |
| **Weather & Risk Alerts** | `/risk-alerts` | Live **Open-Meteo** 7-day forecast (IST `UTC+5:30`, 6h cache), risk rules & reminders |
| **Resources & Govt. Schemes** | `/resources`, `/schemes` | Verified KVK, soil labs, storage, buyers, PM-KISAN, PMFBY, iKhedut, KCC & Soil Health Card |
| **AI Assistant & Transparency** | `/assistant`, `/transparency` | Grounded multilingual Q&A (rule-based fallback / optional `GEMINI_API_KEY`) + full data/model provenance |

---

## Data Honesty & Provenance Contract

Every API response carries an explicit `meta.data_source` badge displayed directly in the UI:

- `LIVE_API` — Live data fetched from **Open-Meteo** (or `data.gov.in` Agmarknet when key is configured)
- `CACHED_LIVE` — Previously fetched live data cached in DB with `as_of` timestamp
- `VERIFIED_STATIC` — Curated official references (KVK, MSP, schemes, agronomic guides)
- `DEMO_SNAPSHOT` — Clearly badged sample seasonal mandi data when `DATA_GOV_IN_API_KEY` is absent
- `MODEL_ESTIMATE` — ML predictions paired with `model_version`, uncertainty bands & holdout limits
- `USER_INPUT` — Farmer-entered plots, plans & expense records

---

## Verified ML & Testing Snapshot

| Component | Verified Status / Holdout Result | Important Caveat |
| :--- | :--- | :--- |
| **Crop Recommender (`v2-xgboost`)** | Holdout Acc **`0.7489`**, Macro-F1 **`0.6868`**, Top-3 **`0.9773`** (`880` untouched rows) | Trained on a 4,400-row ICAR/JAU-anchored **synthetic** benchmark (not farm surveys) |
| **Price Forecaster (`v2-chronological`)** | Beats naive baseline on `7d` (`₹147.20`), `14d` (`₹194.91`), `30d` (`₹244.55`) MAE | Trained on `DEMO_SNAPSHOT` (~400d) until `DATA_GOV_IN_API_KEY` is configured |
| **Crop Disease (`v1-mobilenetv2-onnx`)** | `9.23 MB` CPU ONNX model, `0.55` confidence gate | Only **`maize`** supported among 8 Gujarat core crops; **no local field accuracy claimed** |
| **Automated Tests & Build** | **`15/15` Pytest**, **`5/5` Vitest** (`151/151/151` `en`/`gu`/`hi` keys), **0 build errors** | Live Chrome visual QA pending (`DevToolsActivePort` unavailable); rate limiting planned |

Full technical details: [ML Evaluation Report](docs/ML_EVALUATION_REPORT.md) · [QA & Security Testing Report](docs/TESTING_REPORT.md)

---

## Repository Structure

```text
khedutmittraAI/
├── backend/       # FastAPI, SQLAlchemy 2.0, Alembic, security, ML adapters, tests
├── frontend/      # React 18, TypeScript, Vite 6, Tailwind, Recharts, Leaflet, Vitest
├── ml/            # Training pipelines, frozen artifacts (.joblib/.onnx), reports & charts
├── ml_models/     # Modular ML scripts & exhibition chart generator
├── datasets/      # Processed benchmarks & blank farmer survey CSV template
├── docs/          # Architecture, final competition report, PPT/poster, demo script, QA
├── docker-compose.yml
└── render.yaml
```

---

## Quick Start (Local Development)

### 1. Backend (Python 3.13 + FastAPI)
```powershell
py -3.13 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
# Train & export ML artifacts (Crop Recommender + Price Forecaster)
backend\.venv\Scripts\python.exe ml\src\run_all.py
# Start API (auto-creates/seeds SQLite schema on first run)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React 18 + Vite + Tailwind)
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

- Web App: `http://localhost:5173`
- API Swagger Docs: `http://localhost:8000/docs`
- Health Probes: `/api/v1/health/live` · `/api/v1/health/ready`

### 3. Run Automated Tests
```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -v
cd ..\frontend; npm.cmd test
npm.cmd run build
```

---

## Database Setup (SQLite / PostgreSQL / Supabase)

Uses **SQLAlchemy 2.0 + Alembic** (`0a1b8dc9312e_initial_schema.py`) across:
`users`, `farmer_profiles`, `farm_plots`, `crops`, `crop_recommendations`, `market_prices`, `price_predictions`, `crop_disease_records`, `farm_expenses`, `farm_revenues`, `weather_alerts`, `farmer_resources`, `government_schemes` (+ supporting tables).

- **Local SQLite (default):** Run `alembic upgrade head` inside `backend/`.
- **PostgreSQL / Supabase:** Copy `.env.example` → `backend/.env`, set `DATABASE_URL=postgresql+psycopg://...` and a strong 32+ byte `SECRET_KEY` (production mode rejects weak defaults), then run `alembic upgrade head`.

Optional API keys (`backend/.env`):
- `DATA_GOV_IN_API_KEY` — Enables live Agmarknet daily mandi ingestion.
- `GEMINI_API_KEY` — Enables LLM replies inside `/assistant` (falls back cleanly to grounded rules if unset).

---

## Complete Documentation Index

- **[Final Project Documentation (17 Sections + Diagrams)](docs/FINAL_PROJECT_DOCUMENTATION.md)**
- **[PPT Outline, One-Page Poster & Short Pitches](docs/PPT_OUTLINE_AND_POSTER.md)**
- **[5-Minute Live Demo Script & Judge Q&A](docs/DEMO_SCRIPT_LJ2027.md)**
- **[ML Evaluation Report (10 Charts)](docs/ML_EVALUATION_REPORT.md)**
- **[Technical Architecture](docs/ARCHITECTURE.md)**
- **[REST API Documentation](docs/API_DOCUMENTATION.md)**
- **[Deployment Guide (Vercel + Render + Supabase)](docs/DEPLOYMENT_GUIDE.md)**
- **[QA & Security Testing Report](docs/TESTING_REPORT.md)**
- **[Integration Test Report](docs/INTEGRATION_TEST_REPORT.md)**
- **[Data Sources Audit](docs/data-sources.md)**
- **[Field Validation Kit (Rajkot / Saurashtra)](docs/FIELD_VALIDATION_KIT.md)**
- Model Cards: `docs/model-cards/`

---

## Team & License

- **Event:** LJ Innovation Village 2027
- **Team:** **TEAM S2H** — Prajapati Shubham, Bambharoliya Sarthak, Solanki Hiren
- **Institute:** A.D. Patel Institute of Technology — Department of Information Technology
- **Repository:** https://github.com/sarthakpatel-298/Khedut-mittra-
- **License:** `[Choose License — e.g., MIT]`
