# KhedutMitra AI — Complete Technical Architecture

> **Tagline:** *Smarter Farming. Better Decisions. Higher Profits.*  
> **Target Event:** LJ Innovation Village 2027  
> **Region:** Gujarat, India (initial focus: Rajkot & Saurashtra)  
> **Architectural Style:** **Modular Monolith** (deliberately avoiding microservices for a 2–3 member student team)

---

## Why a Modular Monolith?

For a **2–3 member student team** building 7 interconnected agricultural modules under competition timelines, microservices would introduce distributed-tracing overhead, multiple deployments, network serialization bugs, and higher hosting costs with zero user-facing benefit.

A **modular monolith** gives us:
- **Strict logical boundaries** (`api/` → `services/` → `db/`, plus isolated `integrations/` and `ml_adapters/`).
- **Single backend deployable** (one FastAPI process, one DB connection pool, one test runner).
- **Easy future extraction:** If the crop disease vision model ever needs GPU scaling, `backend/app/ml_adapters/disease_adapter.py` is already decoupled behind a clean interface and can swap to a remote inference endpoint without touching routes or frontend code.

### Suggested 2–3 Member Team Ownership

| Role | Primary Ownership | Key Folders |
| :--- | :--- | :--- |
| **Member 1 — Frontend & UX Lead** | React UI, Tailwind agritech design system, Recharts, Leaflet maps, Gujarati/Hindi/English i18n, mobile accessibility | `frontend/`, `tests/e2e/` |
| **Member 2 — Backend & Data Lead** | FastAPI routes, Pydantic schemas, SQLAlchemy models, auth/security, external APIs (Open-Meteo, Agmarknet), deployment | `backend/`, `datasets/`, `tests/api/` |
| **Member 3 — AI/ML & Agritech Lead** | Feature engineering, crop recommendation, price forecasting, disease vision evaluation, model cards, agronomic validation | `ml/`, `ml_models/`, `notebooks/`, `docs/model-cards/` |

*(In a 2-member team, Member 2 also owns `ml/` + `ml_models/` while Member 1 covers UI, localization, testing, and pitch readiness.)*

---

## System Architecture Diagram

```mermaid
flowchart TB
    subgraph Users["Farmers & Judges (Mobile / Desktop Browsers)"]
        B["Web Client — EN / ગુ / हि"]
    end

    subgraph FE["Frontend SPA (frontend/)"]
        SHELL["Layout, Router & BottomNav"]
        CTX["AppContext (Lang, Units, Auth, District)"]
        PAGES["7 Module Pages + Dashboard + Transparency"]
        VIZ["Recharts + Leaflet/OSM"]
        CLIENT["Typed API Client (src/lib/api.ts)"]
    end

    subgraph BE["Backend Modular Monolith (backend/app/)"]
        direction TB
        MW["CORS, Exception Handlers & Auth Bearer"]
        ROUTES["API Routes (api/v1/endpoints/*)"]
        SCHEMAS["Schemas & DTOs (schemas/* + Pydantic v2)"]
        SVC["Domain Services (services/risk_engine, units)"]
        UTILS["Utilities (utils/, core/provenance.py)"]
        SEC["Security (core/security.py — PBKDF2, JWT, EXIF Strip)"]
        INT["External API Clients (integrations/*)"]
        ADAPT["ML Inference Adapters (ml_adapters/*)"]
        ORM["SQLAlchemy 2.0 ORM (db/models.py, session.py)"]
    end

    subgraph ML["Offline ML Workspace (ml/ & ml_models/)"]
        TRAIN["Training & CV Scripts"]
        EVAL["Evaluation Reports (ml/reports/)"]
        ART["Frozen Artifacts (model.joblib / model.onnx + metadata.json)"]
    end

    subgraph DATA["Persistence Layer"]
        DB["PostgreSQL / Supabase (prod) or SQLite (local dev)"]
        FS["Local / Object Storage (storage/scans — EXIF-stripped)"]
    end

    subgraph EXT["External Services"]
        OM["Open-Meteo Weather API (free, no key)"]
        AG["data.gov.in / Agmarknet API (optional key)"]
        OSM["OpenStreetMap Tile Server"]
    end

    B --> SHELL
    SHELL --> CTX
    SHELL --> PAGES
    PAGES --> VIZ
    PAGES --> CLIENT
    CLIENT -->|"HTTPS JSON / Multipart"| MW
    MW --> ROUTES
    ROUTES --> SCHEMAS
    ROUTES --> SEC
    ROUTES --> SVC
    ROUTES --> UTILS
    ROUTES --> INT
    ROUTES --> ADAPT
    ROUTES --> ORM
    ORM --> DB
    SEC --> FS
    INT --> OM
    INT --> AG
    VIZ --> OSM
    TRAIN --> EVAL
    TRAIN --> ART
    ART -.->|"Loaded at startup"| ADAPT
```

---

## Module Communication Flow

Every request follows a strict **downward-only dependency rule**:

```mermaid
sequenceDiagram
    actor User as Farmer
    participant UI as React Page
    participant API as FastAPI Route
    participant SVC as Service / ML Adapter
    participant DB as SQLAlchemy / DB
    participant EXT as External API

    User->>UI: Submits form (district, crop, language)
    UI->>API: HTTP /api/v1/... with Bearer JWT & lang
    API->>API: Validate DTO (Pydantic v2) & Auth
    API->>SVC: Delegate domain logic / inference
    SVC->>DB: Read/Write relational state (owner-scoped)
    opt Stale cache (>6h weather) or manual Agmarknet sync
        SVC->>EXT: Bounded timeout HTTP fetch
        EXT-->>SVC: JSON payload (or fallback on failure)
        SVC->>DB: Upsert cache + log IngestionRun
    end
    SVC-->>API: Result + provenance tag
    API-->>UI: { data, meta: { data_source, as_of, model_version, lang } }
    UI-->>User: Localized UI + truthful provenance badge
```

### Inter-Module Communication Matrix

| Module | Communicates With | How |
| :--- | :--- | :--- |
| **Smart Crop Planner** (`crop_planner.py`) | `Crop`/`CropProfile`/`MandiPrice` tables, `crop_adapter`, `services/units` | Combines deterministic Gujarat agronomic constraints with XGBoost class probabilities and latest DB price bands; logs requests to `crop_recommendations`. |
| **Market Price Intelligence** (`market.py`) | `Mandi`/`MandiPrice` tables, `price_adapter`, `agmarknet_client`, `services/units` | Serves DB time-series converted to `quintal` or `20 kg man`, overlays CACP MSP, triggers optional live Agmarknet sync, and requests 7/14/30d forecasts from `price_adapter`. |
| **AI Crop Health Assistant** (`crop_health.py`) | `Disease`/`DiseaseScan` tables, `core/security`, `disease_adapter` | Validates & strips EXIF metadata from upload, saves UUID image, runs quality diagnostics + ONNX adapter (or honest `preview_mode`), returns verified `diseases` prevention guide. |
| **Farm Economics Manager** (`economics.py`) | `FarmPlan`/`ExpenseEntry`/`RevenueEntry`, `services/units` | Stateless comparator works without login; authenticated ledger enforces `owner_id == current_user.id` and computes break-even price/yield, ROI, and cost breakdown. |
| **Smart Selling Assistant** (`selling.py`) | `Mandi`/`MandiPrice`/`StorageFacility`/`Buyer`, `services/units` | Reads latest mandi modal prices, estimates Gujarat road distance (`Haversine × 1.28`), subtracts transport, APMC fee, commission, handling & storage to rank true net realization. |
| **Risk Alert System** (`risk.py`) | `District`/`WeatherObservation`/`Reminder`, `weather_client`, `services/risk_engine` | Checks 6h DB weather cache; fetches live **Open-Meteo** forecast if stale; runs deterministic risk thresholds (rain, heat, cold, humidity fungal risk, wind) and manages user reminders. |
| **Farmer Resource Directory** (`resources.py`) | `Resource`/`District` tables | Filters statewide schemes (`district_id IS NULL`) plus district-specific KVKs/labs/dealers/rentals with localized search and provenance tags. |

---

## 1. Frontend Architecture (`frontend/`)

- **Stack:** React 18 + TypeScript + Vite + Tailwind CSS + Recharts + React-Leaflet (OpenStreetMap) + Lucide icons.
- **Structure:**
  - `src/contexts/AppContext.tsx` — Centralized state for `lang` (`en`/`gu`/`hi`), `areaUnit` (`bigha_saurashtra`/`acre`/`hectare`), `priceUnit` (`man_20kg`/`quintal`), selected Saurashtra `district`, cached `districts`/`crops` metadata, and JWT auth user.
  - `src/lib/api.ts` — Single HTTP wrapper attaching `Authorization: Bearer <token>`, normalizing API errors into typed `ApiError`, and returning `{ data, meta }` envelopes.
  - `src/lib/i18n.ts` — Structured translation dictionary + INR (`₹`) and number formatters.
  - `src/components/` — Reusable shell (`Layout`, `AuthModal`, `PageHeader`, `DataProvenanceBadge`).
  - `src/pages/` — Feature pages for Dashboard, all 7 modules, and Data/Model Transparency.
- **UX Decisions:**
  - Mobile-first with bottom tab bar on phones (`< lg`) and persistent sidebar on desktop (`>= lg`).
  - High-contrast earthy green/white/amber palette, `16px` base font, `44px+` touch targets, minimal animations for budget Android devices.
  - One-tap price unit switch between **₹/20 kg (Man / મણ)** and **₹/Quintal** to match Saurashtra market habits.

---

## 2. Backend Architecture (`backend/`)

Organized inside `backend/app/` by responsibility:

| Folder | Role | Key Files |
| :--- | :--- | :--- |
| `api/` | Versioned FastAPI route handlers (`/api/v1/*`) — thin HTTP layer only | `router.py`, `endpoints/*.py` |
| `schemas/` | Shared Pydantic v2 DTOs & API envelope/error contracts | `common.py` |
| `services/` | Pure domain logic independent of HTTP | `units.py`, `risk_engine.py` |
| `db/` | SQLAlchemy 2.0 ORM models, engine/session factory, idempotent seeding | `models.py`, `session.py`, `seed_data.py` |
| `core/` | Configuration (`pydantic-settings`), logging, security, provenance helpers | `config.py`, `security.py`, `provenance.py`, `logging.py` |
| `integrations/` | External API clients with timeouts, retries & graceful fallback | `weather_client.py`, `agmarknet_client.py` |
| `ml_adapters/` | Lightweight inference bridges loading frozen artifacts | `crop_adapter.py`, `price_adapter.py`, `disease_adapter.py` |
| `utils/` | Cross-module helpers (date/season detection, safe string trimming, unit re-exports) | `__init__.py` |

**Key Decision:** Every route returns a uniform envelope:
```json
{
  "data": { ... },
  "meta": {
    "data_source": "LIVE_API | CACHED_LIVE | VERIFIED_STATIC | DEMO_SNAPSHOT | MODEL_ESTIMATE | USER_INPUT",
    "as_of": "2026-12-23T14:00:00+00:00",
    "is_simulated": false,
    "model_version": "v1-xgboost",
    "lang": "gu"
  }
}
```
This guarantees the frontend can always show honest provenance without hardcoding badges.

---

## 3. ML Model Architecture (`ml/` & `ml_models/`)

Heavy ML training is **strictly separated** from the frontend and from FastAPI runtime routing.

| Model | Workspace | Active Training & Artifact Path | Algorithm & Validation |
| :--- | :--- | :--- | :--- |
| **Smart Crop Recommender** | `ml_models/crop_recommendation/` | `ml/src/crop_recommender/train.py` → `ml/artifacts/crop_recommender/v1/` | Compares Logistic Regression, Random Forest & **XGBoost** via 5-fold Stratified CV; paired with deterministic Gujarat agronomic filters |
| **Market Price Forecaster** | `ml_models/market_forecasting/` | `ml/src/price_forecaster/train.py` → `ml/artifacts/price_forecaster/v1/` | Strict **chronological 80/20 time-ordered holdout** comparing Ridge & **XGBoost** against Naive & MA-7 baselines across `7d`/`14d`/`30d` horizons with `p10–p90` residual bands |
| **Crop Disease Detection** | `ml_models/crop_disease_detection/` | Adapter: `backend/app/ml_adapters/disease_adapter.py` (ONNX slot: `ml/artifacts/disease_classifier/v1/model.onnx`) | Real pixel quality diagnostics + EXIF strip; abstains honestly (`preview_mode` or `uncertain`) when weights are unloaded or confidence is below threshold |

### Artifact Contract
Each model folder contains:
- Serialized weights (`model.joblib` or `model.onnx`)
- `metadata.json` (`model_version`, `trained_at`, `dataset_name`, `feature_columns`, `metrics`, `limitations`)
- Published human-readable Model Card in `docs/model-cards/`

---

## 4. Database Architecture

- **ORM:** SQLAlchemy 2.0 declarative models (`backend/app/db/models.py`) — portable across **PostgreSQL / Supabase** (`DATABASE_URL=postgresql+psycopg://...`) and local **SQLite** (zero-setup development & pytest).
- **Canonical Units:** Land area always stored in **hectares** (`area_hectares`), commodity prices in **INR/quintal (100 kg)** — converted dynamically at presentation/API layer to Saurashtra Bigha, Acres, and `20 kg man`.
- **Key Entity Groups:**
  1. *Identity & Geography:* `users`, `districts`, `farms`
  2. *Agronomy & Planner:* `crops`, `crop_profiles`, `crop_recommendations`
  3. *Markets & Selling:* `mandis`, `mandi_prices` (indexed on `(crop_id, mandi_id, price_date)` with unique constraint), `price_forecasts`, `storage_facilities`, `buyers`
  4. *Crop Health:* `diseases`, `disease_scans`
  5. *Economics:* `farm_plans`, `expense_entries`, `revenue_entries`
  6. *Risk & Alerts:* `weather_observations` (unique per `(district_id, obs_date, is_forecast)`), `risk_alerts`, `reminders`
  7. *Directory & Ops:* `resources`, `ingestion_runs`

---

## 5. External API Architecture

| External Service | Auth | Pattern | Failure Behavior |
| :--- | :--- | :--- | :--- |
| **Open-Meteo** (`api.open-meteo.com`) | None (free non-commercial) | 6-hour DB cache per district; manual refresh flag | Serve stale `CACHED_LIVE` DB rows, or clearly badged seasonal `DEMO_SNAPSHOT`; log `IngestionRun` |
| **data.gov.in / Agmarknet** | `DATA_GOV_IN_API_KEY` | Explicit sync adapter normalizing commodity/APMC name variants | Skip cleanly when key unset; never invent live records; UI explicitly badges `DEMO_SNAPSHOT` |
| **OpenStreetMap + Leaflet** | None (tile attribution required) | Direct client tile fetch | Tabular mandi/resource ranking remains fully usable even if map tiles fail offline |
| **Distance Routing** | None | Built-in `Haversine × 1.28` Gujarat road estimate | Zero external outage risk; transparent note explaining approximate road distance |

**Golden Rule:** User page loads never block indefinitely on external APIs — all external fetches use bounded timeouts (`10–15s`) and cache into the database.

---

## 6. Authentication & Authorization

- **Mechanism:** Stateless **JWT Bearer tokens** (`HS256`, configurable expiry via `ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Password Storage:** `PBKDF2-HMAC-SHA256` with `200,000` iterations and unique 16-byte per-user random salt (Python stdlib `hashlib`, constant-time `hmac.compare_digest` check — zero vulnerable plaintext storage).
- **Access Tiers:**
  - *Public (Guest):* Dashboard, Crop Planner, Market Prices/Forecasts, Crop Health upload check, Scenario Comparator, Smart Selling ranking, Weather/Alerts, Resource Directory, Transparency page.
  - *Authenticated (`farmer`):* Saved farms, personal farm plans/expenses/revenues, crop health scan history, feedback submission, personal reminders, profile preferences.
- **Authorization Enforcement:** Every protected DB query filters explicitly by `owner_id == current_user.id` (prevents IDOR / horizontal privilege escalation). If migrated to Supabase Auth, PostgreSQL Row-Level Security (RLS) policies mirror this same `owner_id = auth.uid()` rule.

---

## 7. Multilingual Translation Architecture (`en` / `gu` / `hi`)

Two-layer localization ensures complete Gujarati, Hindi, and English support:

1. **UI Chrome (Frontend — `frontend/src/lib/i18n.ts`):**
   - Keys for navigation, forms, buttons, units, provenance badges, and agricultural terms (`મગફળી`, `કપાસ`, `જીરું`, `વીઘા`, `મણ`, `ખરીફ`, `રવિ`).
   - Web fonts: `Plus Jakarta Sans` + `Noto Sans Gujarati` + `Noto Sans Devanagari` loaded with `font-display: swap`.
2. **Domain Data (Backend / DB — `core/provenance.py`):**
   - Reference tables store `name_en`, `name_gu`, `name_hi` columns for fast SQL reads.
   - Multi-bullet advisories (symptoms, prevention, scheme eligibility, risk messages) store JSON maps `{ "en": ..., "gu": ..., "hi": ... }`.
   - `pick_i18n()` and `pick_json_i18n()` accept `?lang=en|hi|gu` and gracefully fall back to English if any translation field is missing.

---

## 8. Error Handling & Security

- **Global Error Contract:** FastAPI exception handlers catch `HTTPException`, `RequestValidationError` (`422`), and unexpected exceptions (`500`) — returning structured `{ error: { code, message, details?, request_id } }` without exposing stack traces or filesystem paths.
- **Input Validation:** Strict Pydantic v2 bounds on land area, budget, coordinates, enums, dates, and pagination.
- **Image Upload Hardening (`backend/app/core/security.py`):**
  1. Max size check (`5 MB`).
  2. Real image decode verification via Pillow (`JPEG`, `PNG`, `WEBP` magic/format check — blocks renamed scripts).
  3. Resolution floor/ceiling (`32px–4096px`).
  4. Orientation transpose + RGB re-encode **strips all EXIF/GPS metadata** to protect farmer privacy.
  5. Saved under random UUID filename (`storage/scans/<uuid>.jpg`) — never using user-supplied filenames.
- **SQL Injection & CORS:** SQLAlchemy parameterized ORM queries exclusively; explicit `CORS_ORIGINS` allowlist via `pydantic-settings`; secrets loaded strictly from `.env` (gitignored).
- **Production Hardening Checklist (before public launch):** Add `slowapi` rate limiting on auth/upload endpoints, rotate `SECRET_KEY` to 32+ random bytes, enable HTTPS/HSTS at reverse proxy, and configure automated PostgreSQL backups.

---

## 9. Deployment Architecture

```mermaid
flowchart LR
    DEV["Local Dev\nVite :5173 + Uvicorn :8000\nSQLite DB"]
    PROD_FE["Static Hosting\n(Vercel / Netlify / Cloudflare Pages)\nfrontend/dist"]
    PROD_BE["Container Hosting\n(Render / Railway / Fly.io)\nbackend/Dockerfile"]
    PROD_DB["Managed PostgreSQL\n(Supabase / Neon)\nDATABASE_URL"]
    STOR["Object Storage\n(Supabase Storage / S3)\nEXIF-stripped images"]

    DEV -.->|"docker-compose or CI"| PROD_FE
    DEV -.-> PROD_BE
    PROD_FE -->|"HTTPS /api/v1"| PROD_BE
    PROD_BE --> PROD_DB
    PROD_BE --> STOR
```

- **Local Development:** Zero-Docker friendly (`npm.cmd run dev` + `uvicorn app.main:app --reload` with automatic SQLite creation & seeding).
- **Containerized Local / Cloud:** `docker-compose.yml` + `backend/Dockerfile` run PostgreSQL 16 + FastAPI + Frontend together cleanly.
- **Low-Cost Competition Production Setup:**
  - Frontend: Vercel / Netlify (free tier, global CDN, auto-HTTPS).
  - Backend: Render / Railway (Docker container running FastAPI + Uvicorn + lightweight `joblib`/`onnxruntime` artifacts).
  - Database & Storage: Supabase PostgreSQL + Supabase Storage bucket.
  - Environment variables configured in host dashboard (`.env.example` documents every key).

---

## Repository Folder Structure

```text
khedutmittraAI/
├── frontend/                         # React + TypeScript + Vite + Tailwind CSS
│   └── src/
│       ├── components/               # Layout, AuthModal, PageHeader, DataProvenanceBadge
│       ├── contexts/                 # AppContext (lang, units, district, auth)
│       ├── lib/                      # api.ts, i18n.ts
│       ├── pages/                    # Dashboard + 7 modules + Transparency
│       └── types/                    # Shared TS interfaces
├── backend/                          # FastAPI modular monolith
│   ├── app/
│   │   ├── api/v1/endpoints/         # API routes (one module per domain)
│   │   ├── schemas/                  # Shared Pydantic DTOs
│   │   ├── services/                 # Domain business logic (units, risk_engine)
│   │   ├── db/                       # SQLAlchemy ORM models, session, seed_data
│   │   ├── core/                     # Config, security, logging, provenance
│   │   ├── integrations/             # Open-Meteo & Agmarknet clients
│   │   ├── ml_adapters/              # Frozen artifact inference bridges
│   │   ├── utils/                    # Reusable utility helpers
│   │   └── main.py                   # App factory & middleware
│   ├── tests/                        # Active pytest suite (test_api.py)
│   ├── Dockerfile
│   └── requirements.txt
├── ml_models/                        # Team ML module workspace & contracts
│   ├── crop_recommendation/
│   ├── market_forecasting/
│   ├── crop_disease_detection/
│   ├── model_training/
│   └── model_evaluation/
├── ml/                               # Active executable training code & exported artifacts
│   ├── src/                          # run_all.py, crop_recommender/, price_forecaster/
│   ├── artifacts/                    # model.joblib + metadata.json
│   └── reports/                      # Evaluation JSON reports
├── datasets/                         # Lifecycle-separated datasets (raw/processed/seeds)
├── notebooks/                        # EDA & experimentation notebooks
├── docs/                             # ARCHITECTURE.md & model-cards/
├── tests/                            # Cross-cutting test plans (api/, ml/, e2e/)
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Key Architectural Decisions (ADR Summary)

| ID | Decision | Rationale |
| :--- | :--- | :--- |
| **ADR-01** | **Modular Monolith over Microservices** | Fastest, safest, lowest-cost architecture for a 2–3 member student team while preserving clean module boundaries. |
| **ADR-02** | **Dual-Compatible SQLAlchemy Schema (PostgreSQL/Supabase + SQLite)** | Enables zero-friction local dev & CI testing without blocking production Supabase/Postgres deployment. |
| **ADR-03** | **Explicit Provenance Envelope (`meta.data_source`)** | Prevents accidental misrepresentation of demo or model-estimated numbers as live agricultural data. |
| **ADR-04** | **Isolated ML Artifacts + Honest Abstention** | Keeps heavy training deps out of the web server and ensures models never emit unverified or fabricated confidence scores. |
| **ADR-05** | **Canonical Metric Units in DB (`ha`, `qtl`) + Dynamic Regional Display** | Eliminates calculation errors while speaking Gujarat farmers' native units (`Saurashtra Bigha`, `₹/20 kg Man`). |
| **ADR-06** | **Stateless Public Calculators + Authenticated Ledgers** | Judges and farmers can immediately test Crop Planner, Market Prices, Economics Comparator & Smart Selling without mandatory signup. |
