# KhedutMitra AI — Final Project Documentation

**Event:** LJ Innovation Village 2027  
**Team:** TEAM S2H — Prajapati Shubham, Bambharoliya Sarthak, Solanki Hiren  
**Institute:** A.D. Patel Institute of Technology (Information Technology)  
**Tagline:** *Smarter Farming. Better Decisions. Higher Profits.*  
**Region of Focus:** Gujarat, India (Initial focus: Rajkot & Saurashtra)  
**Document Type:** Engineering Student Innovation Competition Report  
**Status:** Verified Working Prototype (December 2026)  

> [!IMPORTANT]
> **Factual Integrity Notice:** Every metric, test count, library version, API reference, and dataset description in this document is verified directly against the repository source files, automated test suites, and saved evaluation artifacts. No live market prices, farmer survey outcomes, or unmeasured profit/yield gains are fabricated.

---

## 1. Project Abstract

**KhedutMitra AI** is a multilingual (`Gujarati`, `Hindi`, `English`), software-only agricultural decision-support platform designed for farmers in Gujarat, beginning with **Rajkot and the Saurashtra region**. It consolidates seven critical, season-long farming workflows—crop selection, mandi price intelligence, crop disease screening, farm economics accounting, net-after-transport market comparison, weather-based risk alerts, and verified resource/scheme discovery—into a single mobile-first web application with zero hardware or IoT sensor dependencies. Built on a modular monolithic stack (**React 18 + TypeScript + Vite + Tailwind CSS**, **FastAPI + SQLAlchemy 2.0 + Alembic**, **PostgreSQL/Supabase/SQLite**), the platform pairs real machine learning artifacts (**XGBoost** crop recommendation, chronological multi-model price forecasting, and **ONNX MobileNetV2** leaf screening) with transparent data-provenance badges (`LIVE_API`, `CACHED_LIVE`, `VERIFIED_STATIC`, `DEMO_SNAPSHOT`, `MODEL_ESTIMATE`, `USER_INPUT`), deterministic accounting formulas, and strict safety abstention when models lack Gujarat crop coverage or live API keys.

---

## 2. Problem Statement

Small and medium farmers in Rajkot and the Saurashtra region make high-stakes financial decisions across the entire crop cycle—**what to sow**, **how much to invest**, **how to respond to crop disease**, **when to sell**, and **which APMC mandi yields the highest net return**—while facing fragmented information, language barriers (English-heavy portals), unfamiliar measurement units (hectares instead of Saurashtra bigha, ₹/quintal instead of ₹/20 kg *man*), unverified chemical advice, and opaque transport/market-fee deductions. Existing digital tools either address only one narrow problem, tie recommendations to input sales, or present unverified black-box outputs without explaining uncertainty or data freshness.

---

## 3. Existing Problem Analysis

| Farming Decision Stage | Real-World Bottleneck | Gap in Typical Existing Tools |
| :--- | :--- | :--- |
| **Crop Planning** | Choosing water-heavy crops in semi-arid talukas leads to stress or wasted capital. | Public datasets (e.g., generic Kaggle `Crop_recommendation.csv`) omit core Saurashtra crops (`groundnut`, `cumin`, `castor`, `wheat`, `bajra`) and ignore soil type, season, water tier, and budget. |
| **Input & Expense Tracking** | Expenses for seed, fertilizer, labor, machinery, and pesticide are rarely totaled until harvest. | Most advisory apps omit break-even selling price and separate actual ledger records from future estimates poorly. |
| **Crop Disease Identification** | Delayed or incorrect identification leads to preventable losses or unnecessary chemical spraying. | Standard PlantVillage classifiers cover limited Gujarat crops yet still output forced high-confidence guesses on unsupported leaves or cluttered field photos. |
| **Market Timing & Selling** | Farmers compare headline APMC rates without subtracting round-trip transport, market fees, and handling. | Mandi portals rarely offer unified `₹/quintal` ↔ `₹/20 kg` conversion, MSP overlays, uncertainty-banded forecasts, or net-revenue ranking on a map. |
| **Weather, Schemes & Trust** | Alerts, KVK contacts, and government schemes live on separate government portals. | Low trust arises when apps hide stale/simulated data behind "AI" labels or prescribe unsafe chemical dosages. |

---

## 4. Proposed Solution

KhedutMitra AI delivers **seven integrated software modules** plus a grounded multilingual assistant and transparency center, accessible from any standard smartphone or desktop browser:

1. **Smart Crop Planner (`/crop-planner`):** Hybrid Gujarat agronomic constraint filter + trained `XGBoost` suitability ranker (`v2-xgboost`) returning top-3 crop recommendations, water tiers, sowing windows, and explanations.
2. **Market Price Intelligence (`/market-prices`):** Historical APMC price charts across 11 Saurashtra mandis, MSP overlays (`₹6,783/qtl` groundnut, `₹7,121/qtl` cotton, `₹2,425/qtl` wheat, `₹2,625/qtl` bajra, `₹2,300/qtl` paddy, `₹2,225/qtl` maize), `₹/quintal` ↔ `₹/20 kg` support, and `7d`/`14d`/`30d` walk-forward price forecasts with `p10–p90` empirical residual bands.
3. **AI Crop Health Assistant (`/crop-health`):** Secure leaf image upload (MIME/size validated, EXIF stripped), CPU `ONNX Runtime` MobileNetV2 inference (`38` PlantVillage classes), `0.55` confidence gating, **honest `unsupported_crop` abstention** for uncovered Gujarat crops, verified prevention/organic guidance, and **KVK Targhadia (Rajkot — `0281-2970091`)** escalation.
4. **Farm Economics Manager (`/economics`):** Itemized expense ledger (`seed`, `fertilizer`, `pesticide`, `labor`, `machinery_rent`, etc.), deterministic total cost, cost per acre/ha, revenue, net profit/loss, break-even price, ROI, profit margin, and multi-crop scenario comparison.
5. **Smart Selling Assistant (`/smart-selling`):** Interactive Leaflet/OpenStreetMap mandi finder and editable transport cost calculator (`pickup_mini` ₹18/km, `tractor_trolley` ₹28/km, `tempo_lcv` ₹35/km, `truck_hcv` ₹55/km) ranking nearby yards by **Net Revenue = Gross Revenue − Transport − Market Fee − Handling**.
6. **Weather & Risk Alert System (`/risk-alerts`):** Live 7-day **Open-Meteo** district weather forecasts (IST `UTC+5:30` aligned, 6-hour DB cache), crop-aware risk advisories, and personal farming reminders.
7. **Farmer Resource & Scheme Directory (`/resources`, `/schemes`):** Searchable directory of KVK centers, soil testing labs, storage/buyers, and verified central/Gujarat schemes (**PM-KISAN**, **PMFBY**, **iKhedut**, **KCC**, **Soil Health Card**) with official links and verification dates.
8. **Supporting Platform Modules:** Grounded multilingual **AI Farmer Assistant (`/assistant`)** with optional `GEMINI_API_KEY` and rule-based fallback, **User Profile & Settings (`/profile`)** with Gujarati/Hindi/English switching and `Saurashtra bigha` units, and **Data & Model Transparency (`/transparency`)**.

---

## 5. Unique Selling Proposition (USP)

- **Full-Cycle Financial Continuity:** Connects one saved farmer plot across soil suitability → scenario economics → logged expenses → break-even price → **net-after-transport mandi ranking** (no siloed disconnected tools).
- **Radical Data Honesty by Design:** Every API envelope carries an explicit `meta.data_source` badge (`LIVE_API`, `CACHED_LIVE`, `VERIFIED_STATIC`, `DEMO_SNAPSHOT`, `MODEL_ESTIMATE`, `USER_INPUT`) rendered visibly in the UI.
- **Safety-First AI Abstention:** Refuses to guess on unsupported Gujarat crops (7 of 8 core crops not in PlantVillage), refuses to invent pesticide dosages, and displays `p10–p90` uncertainty intervals instead of single "guaranteed" prices.
- **Localized for Saurashtra, Hardware-Free:** Natural **Gujarati (`ગુજરાતી`), Hindi (`हिन्दी`), and English** parity (**151/151/151** verified keys), **Saurashtra bigha** and **₹/20 kg *man*** awareness, zero IoT hardware cost.

---

## 6. System Architecture

KhedutMitra AI adopts a **Modular Monolith** architecture—chosen deliberately for a 2–3 member student team to keep deployment simple, maintainable, and cost-effective while preserving clean boundaries for future extraction (e.g., GPU-backed disease inference).

### 6.1 Architecture Diagram

```mermaid
flowchart TB
    subgraph Users["Farmers & Judges (Mobile / Desktop Browsers)"]
        B["Web Client — Gujarati / Hindi / English"]
    end

    subgraph FE["Frontend SPA (React 18 + Vite 6 + Tailwind)"]
        CTX["AppContext (Auth, Lang, Units, Active Farm)"]
        PAGES["15 Routes: Dashboard, 7 Core Modules, Assistant, Transparency"]
        VIZ["Recharts + Leaflet / OpenStreetMap"]
        API["Typed API Client (src/lib/api.ts)"]
    end

    subgraph BE["Backend Modular Monolith (FastAPI — backend/app/)"]
        MW["CORS, Security Headers, Latency Log, JWT Auth"]
        RT["REST Routes (/api/v1/*) + Pydantic v2"]
        SVC["Domain Services (economics_calc, risk_engine, assistant)"]
        INT["Integrations (Open-Meteo, data.gov.in Agmarknet)"]
        ADAPT["ML Adapters (crop_adapter, forecast_adapter, disease_adapter)"]
        ORM["SQLAlchemy 2.0 ORM + Alembic Migrations"]
    end

    subgraph ML["Offline ML Pipeline (ml/ & ml_models/)"]
        TR["Training & Validation Scripts"]
        ART["Frozen Artifacts (.joblib / .onnx + metadata.json)"]
        RPT["Evaluation Reports & 10 PNG Charts"]
    end

    subgraph DATA["Persistence & Storage"]
        DB["PostgreSQL / Supabase (prod) or SQLite (local)"]
        FS["Sanitized Uploads (EXIF-stripped JPEG)"]
    end

    subgraph EXT["External Services"]
        OM["Open-Meteo API (Live, Free)"]
        AG["data.gov.in Agmarknet (Optional Key)"]
        OSM["OpenStreetMap Tile Server"]
        GEM["Gemini API (Optional Assistant LLM)"]
    end

    B --> CTX --> PAGES --> VIZ --> API
    API -->|"HTTPS JSON / Multipart"| MW --> RT
    RT --> SVC
    RT --> INT
    RT --> ADAPT
    RT --> ORM --> DB
    RT --> FS
    INT --> OM
    INT --> AG
    SVC -.-> GEM
    VIZ --> OSM
    TR --> ART
    TR --> RPT
    ART -.->|"Loaded at startup"| ADAPT
```

### 6.2 End-to-End Farmer Workflow Flowchart

```mermaid
flowchart TD
    S(["Start: Farmer Opens KhedutMitra AI"]) --> L["Select Language (GU / HI / EN) & Area Unit (Bigha / Acre / Ha)"]
    L --> A["Register / Login & Save Farm Profile (Rajkot, Soil, Water, Land)"]
    A --> CP["Smart Crop Planner: Hard Filters + XGBoost Top-3"]
    CP --> EC["Compare Crop Scenarios & Estimated Break-Even"]
    EC --> MP["Check Historical APMC Prices vs MSP & p10-p90 Forecast"]
    MP --> CH{"Leaf Spot / Crop Stress?"}
    CH -- Yes --> UP["Upload Photo -> EXIF Strip & Quality Check"]
    UP --> GATE{"Crop in PlantVillage (Maize)?"}
    GATE -- Yes --> ONNX["ONNX MobileNetV2 Screening (threshold 0.55)"]
    GATE -- No --> ABS["Honest unsupported_crop Abstention + Symptom Guide"]
    ONNX --> KVK["Safety Guidance + KVK Targhadia Referral"]
    ABS --> KVK
    CH -- No --> EXP["Record Actual Season Expenses & Track Profit/Loss"]
    KVK --> EXP
    EXP --> WR["Review LIVE_API Weather, Risk Alerts & Reminders"]
    WR --> SS["Smart Selling: Map APMC Yards & Subtract Transport/Fees"]
    SS --> E(["Decision: Informed Sowing, Management & Net-Highest Mandi Sale"])
```

---

## 7. Technology Stack

| Layer | Technologies & Minimum/Verified Versions | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React `^18.3.1`, TypeScript `^5.7.2`, Vite `^6.0.7` (resolved `6.4`), Tailwind CSS `^3.4.17`, React Router `^6.28.0`, Lucide Icons `^0.468.0` | Responsive mobile-first SPA across 15 routes |
| **Visualization & Maps** | Recharts `^2.15.0`, Leaflet `^1.9.4`, React-Leaflet `^4.2.1`, OpenStreetMap tiles | Price/forecast charts, economics charts, interactive mandi maps |
| **Backend API** | Python `3.13.5`, FastAPI `>=0.115.0`, Uvicorn `>=0.32.0`, Pydantic `>=2.9.0`, HTTPX `>=0.27.2`, PyJWT `>=2.9.0`, Pillow `>=11.0.0` | Async REST API, Swagger docs (`/docs`), auth, image sanitization |
| **Database & Migrations** | SQLAlchemy `>=2.0.35`, Alembic `>=1.14.0`, Psycopg `>=3.2.0`, PostgreSQL / Supabase (prod), SQLite (local dev) | Portable relational schema with 13 core + supporting tables |
| **Data Science & ML** | Pandas `>=2.2.3`, NumPy `>=2.1.0`, Scikit-learn `>=1.5.2`, XGBoost `>=2.1.2`, Joblib `>=1.4.2`, ONNX Runtime `>=1.20.0` | Offline training/evaluation + low-latency CPU inference |
| **Testing** | Pytest `>=8.3.0`, Vitest `^5.1.2` | Backend API/unit/E2E/security tests + frontend i18n unit tests |
| **Deployment Config** | Vercel (`frontend/vercel.json`), Render (`render.yaml`, `backend/Procfile`), Docker Compose (`docker-compose.yml`), Supabase PostgreSQL | Free/low-cost cloud hosting configs ready |

---

## 8. Machine Learning Methodology

Detailed model cards and 10 generated diagnostic/exhibition visualizations are documented in [ML_EVALUATION_REPORT.md](ML_EVALUATION_REPORT.md).

### 8.1 Smart Crop Recommender (`v2-xgboost`)
- **Features (13):** 4 categorical (`district_slug`, `soil_type`, `water_availability`, `farming_season`), 9 numeric (`soil_ph`, `nitrogen`, `phosphorus`, `potassium`, `rainfall_mm`, `temperature_c`, `humidity_pct`, `land_area_ha`, `budget_per_ha_inr`).
- **Leakage-Free Pipeline:** 80/20 stratified split (`3,520` train / `880` untouched holdout) **before** imputation/scaling (`SimpleImputer` + `OneHotEncoder` / `StandardScaler` inside `ColumnTransformer`); 5-fold `StratifiedKFold` CV strictly on train split.
- **Verified Holdout Comparison:**

| Algorithm | CV Acc | CV Macro-F1 | Holdout Acc | Macro Prec | Macro Recall | Holdout Macro-F1 | Top-3 Hit Rate |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `decision_tree` *(baseline)* | 0.6301 | 0.5921 | 0.6386 | 0.5681 | 0.6217 | 0.5863 | 0.8239 |
| `random_forest` | 0.7278 | 0.6284 | 0.7080 | 0.7047 | 0.6105 | 0.6380 | **0.9795** |
| **`xgboost` *(selected)*** | **0.7472** | **0.6620** | **0.7489** | **0.7275** | **0.6642** | **0.6868** | 0.9773 |

### 8.2 Market Price Forecaster (`v2-chronological-multi-model`)
- **Target & Features:** Predicts future relative return $y_t^{(h)} = \frac{\text{price}_{t+h}}{\text{price}_t} - 1$ for $h \in \{7, 14, 30\}$ days using 15 strictly lagged/rolling/cyclical features (`lag_1..30`, `roll_mean_7..30`, `roll_std_14`, `pct_chg_7`, `month_sin/cos`, `arrivals_lag_1`, `arrivals_mean_7`, `rel_to_30d`).
- **Validation:** Chronological 80/20 time-ordered holdout (zero future leakage) with empirical residual `p10–p90` intervals. Trained on `DEMO_SNAPSHOT` (~400 days) because `DATA_GOV_IN_API_KEY` is not configured.
- **Verified Holdout Comparison vs Baselines:**

| Horizon | Cutoff Date | Test Rows | Naive MAE | Winner Model | Winner MAE | Winner RMSE | Winner MAPE | Directional Acc |
| :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| **7d** | `2026-10-05` | `4,148` | ₹147.64 | `linear_regression` | **₹147.20** | ₹290.44 | 1.57% | 0.5188 |
| **14d** | `2026-09-28` | `4,080` | ₹204.28 | `xgboost` | **₹194.91** | ₹392.59 | 2.10% | 0.5806 |
| **30d** | `2026-09-14` | `3,808` | ₹277.05 | `xgboost` | **₹244.55** | ₹458.37 | 2.74% | 0.6289 |

*(SARIMA/Prophet are intentionally deferred until `>= 2` full annual cycles of live Agmarknet observations exist.)*

### 8.3 AI Crop Disease Classifier (`v1-mobilenetv2-plantvillage-onnx`)
- **Model:** Pretrained `MobileNetV2` ONNX checkpoint (`9.23 MB`, `onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX`, exported from `linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`). Input: `[1, 3, 224, 224]` NCHW `float32`, `38` PlantVillage classes, confidence gate `0.55`.
- **Gujarat Coverage:** Supports **`maize`** among the 8 core Gujarat crops; **`groundnut`, `cotton`, `wheat`, `cumin`, `castor`, `bajra`, and `paddy`** are **explicitly unsupported** and safely routed to `unsupported_crop` + verified symptom guide + KVK referral.
- **Accuracy Statement:** **No local Gujarat field-photo accuracy is claimed**, because controlled PlantVillage lab photos do not generalize automatically to sunlit, cluttered Saurashtra fields.

---

## 9. Dataset Documentation

| Dataset / Source | Role | Provenance & Size | Key Limitations |
| :--- | :--- | :--- | :--- |
| `datasets/processed/gujarat_crop_suitability_v2.csv` | Crop Recommender training & evaluation | SHA-256 prefix `6f9367e68176a80c`; **4,400 rows × 14 cols**, 0 duplicates; synthetic rule-anchored on published ICAR/JAU bands | Synthetic benchmark, not empirical farm yield surveys; class imbalance (`paddy: 60` vs `castor: 1,237`); lacks EC/micronutrients |
| Generic Kaggle `Crop_recommendation.csv` | Audited & **rejected** | Public 2,200-row dataset | Omits `groundnut`, `cumin`, `castor`, `wheat`, `bajra` and farm economics/water features |
| `DEMO_SNAPSHOT` mandi series | Price Forecaster dev/demo | ~400-day seasonal seed across 11 Saurashtra APMCs | Not live market prices; smoother than real policy/weather-shocked APMC series |
| **data.gov.in / Agmarknet** | Live mandi adapter (implemented, key optional) | Resource `9ef84268-d588-465a-a308-a864a43d0070` | Requires free API key; rate limits, holiday gaps, alias inconsistencies |
| **Open-Meteo API** | Live district weather | `api.open-meteo.com` (free, no key) | Cached 6h in DB; forecast resolution vs hyper-local microclimates |
| **PlantVillage (38 classes)** | Pretrained upstream disease model | Controlled lab images (14 species) | Omits 7 of 8 core Gujarat crops; lab-to-field domain shift |
| **Curated Reference Seed (`backend/app/db/seed_data.py`)** | Districts, crops, MSP, mandis, schemes, KVK | `VERIFIED_STATIC` (last verified `2026-12-01` for schemes) | Static snapshots require periodic re-verification against official portals |

---

## 10. Implementation Details

- **Database Schema (Alembic migration `0a1b8dc9312e_initial_schema.py`):** Portable SQLAlchemy 2.0 schema containing all requested core tables (`users`, `farmer_profiles`, `farm_plots`, `crops`, `crop_recommendations`, `market_prices`, `price_predictions`, `crop_disease_records`, `farm_expenses`, `farm_revenues`, `weather_alerts`, `farmer_resources`, `government_schemes`) plus supporting relational tables (`districts`, `crop_profiles`, `mandis`, `storage_facilities`, `buyers`, `diseases`, `farm_plans`, `weather_observations`, `reminders`, `ingestion_runs`).
- **Authentication & Security Hardening:**
  - PBKDF2-HMAC password hashing + PyJWT bearer auth (`401` on missing/tampered/expired tokens).
  - Strict owner-scoping (cross-user IDOR returns `404`).
  - Image upload pipeline blocks empty, `>5 MB`, spoofed HTML/scripts, `<32px`, and path-traversal filenames, and **strips all EXIF metadata** before disk storage.
  - HTTP security headers middleware (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`).
  - Production startup guard (`APP_ENV=production` rejects default weak `SECRET_KEY`); automatic `postgres://` → `postgresql+psycopg://` URL normalization.
  - Health-check probes: `/api/v1/health`, `/api/v1/health/live`, `/api/v1/health/ready`.
- **Localization & UX:** Centralized `en`/`gu`/`hi` translation dictionary verified to **151/151/151** key parity (`vitest`), accessible mobile-first Tailwind layout, skip-to-content link, `tabular-nums`, inline brand SVGs (`KhedutMark`, `FarmHeroArt`), skeleton `LoadingState`, and `ErrorState`.
- **Deterministic Economics (`economics_calc.py`):** Calculates `Total Cost`, `Revenue = (Yield/ha × Area ha) × Price`, `Net Profit`, `Cost/ha & Cost/acre`, `Break-even price`, `Profit Margin (%)`, and `ROI (%)` with zero-division safety.
- **Timezone Fix:** Weather freshness and 7-day forecast alignment explicitly compute `today` in **IST (`UTC+5:30`)** to prevent UTC/local rollover gaps.

---

## 11. Innovation and Novelty

1. **Honesty-First Agritech UX:** Unlike typical hackathon demos that disguise synthetic data as "live AI," KhedutMitra AI enforces machine-readable provenance badges at the API contract level (`envelope()` in `provenance.py`).
2. **Closed-Set Safety Abstention in Crop Health:** Actively detects when a farmer's selected crop is outside PlantVillage's taxonomy (`7/8` core Gujarat crops) and pivots gracefully to verified guidance and KVK escalation rather than generating plausible-sounding misinformation.
3. **Hyper-Local Saurashtra Economics & Units:** Combines `Saurashtra bigha`, `₹/20 kg man`, 11 named regional APMCs (Rajkot, Gondal, Jasdan, Dhoraji, Jetpur, Morbi, Jamnagar, Junagadh, Amreli, Bhavnagar, Surendranagar), and editable local vehicle presets (`pickup_mini`, `tractor_trolley`, `tempo_lcv`, `truck_hcv`).
4. **Zero-Hardware Adoption:** Requires no soil sensors, drones, or specialized hardware—running completely on existing Android/desktop browsers with CPU-only ONNX inference.

---

## 12. Social and Economic Impact

> **Evidence Policy:** No field income-gain or yield-increase percentage is claimed prior to completing real multi-season farmer trials.

**Verified Capabilities Enabling Positive Impact (Qualitative, Ready to Measure):**
- **Reduced Decision Fragmentation:** Unifies 7 previously scattered tools in natural **Gujarati, Hindi, and English** for farmers across Saurashtra.
- **Financial Literacy & Cost Visibility:** Real-time break-even calculation and expense categorization help farmers see exactly what selling price covers logged input costs before entering negotiations.
- **Transport-Adjusted Price Discovery:** Net-after-transport mandi ranking guards against taking a higher headline rate that actually loses money after haulage and market fees.
- **Chemical Safety & Expert Connection:** Explicit non-diagnostic disclaimers, PPE warnings, zero invented dosages, and direct KVK Targhadia escalation promote safer, sustainable practices.

**Planned Impact Measurement Framework** (documented in [FIELD_VALIDATION_KIT.md](FIELD_VALIDATION_KIT.md)):
- 15-question structured field survey for 30–50 Rajkot/Gondal farmers (crop selection, inputs, expenses, mandi prices, transport, weather/risk, smartphone usage).
- Blank CSV collection template at `datasets/raw/farmer_survey_template.csv` (zero fabricated responses).
- Tracked KPIs post-pilot: advisory comprehension rate in Gujarati, expense-logging completion rate, net-return delta of selected vs default mandi, and self-reported trust score.

---

## 13. Target Users

1. **Primary Users:** Small and medium farmers across **Rajkot and Saurashtra, Gujarat** (cultivating groundnut, cotton, wheat, cumin, castor, bajra, paddy, or maize) with basic smartphone access.
2. **Secondary Users:** Farmer Producer Organizations (**FPOs**), cooperative societies, and agri-youth helping elders compare plans and transport costs.
3. **Institutional Stakeholders:** **KVK** extension workers, agricultural university researchers (e.g., **JAU**), and state agri-extension programs seeking anonymized regional risk visibility.

---

## 14. Business Sustainability Model

To avoid burdening smallholder farmers, **core advisory, weather, expense tracking, MSP lookup, and scheme discovery stay free**. Post-validation sustainability options:

1. **B2B FPO / Cooperative SaaS:** Low-cost annual subscription for multi-farmer dashboards, aggregated input budgeting, and pooled transport planning across FPO member plots.
2. **Institutional & CSR Analytics Partnerships:** Privacy-preserving regional dashboards (crop-intent trends, pest/disease alert heatmaps, scheme awareness gaps) for agri-universities, NGOs, or state programs.
3. **Neutral Service Listings:** Optional verified listing fees for equipment rentals, cold-storage yards, and local transport providers—**strictly separating paid listings from unbiased crop/disease recommendations**.

---

## 15. Limitations and Future Scope

### Current Disclosed Limitations
- **Synthetic Crop Benchmark:** `v2-xgboost` is trained on ICAR/JAU-anchored synthetic data; `paddy` has only 12 holdout rows (`F1 = 0.444`).
- **Demo Mandi History:** `DATA_GOV_IN_API_KEY` is not yet set, so price forecasts run on `DEMO_SNAPSHOT`.
- **Disease Taxonomy Gap:** Only `maize` among 8 core Gujarat crops is supported by PlantVillage ONNX; no local field-photo benchmark exists yet.
- **Security & Performance Backlog:** Add `slowapi` rate limiting on auth/upload/assistant endpoints, review `npm audit` (2 transitive findings noted), add `React.lazy()` route code-splitting (`~272 kB` gzipped main bundle), and complete live Chrome DevTools visual QA (`1440×900`, `768×1024`, `390×844`).

### Future Scope (6–12 Months)
1. **Field Validation & Usability Polish:** Execute the 15-question Rajkot/Gondal survey and refine UX based on top-5 farmer-reported pain points.
2. **Real Regional Data Integration:** Activate live `DATA_GOV_IN_API_KEY`, integrate **Soil Health Card** (EC, OC, micronutrients) and **DES / ICRISAT** historical district yields.
3. **Upgraded ML Models:** Benchmark **SARIMA / Prophet / quantile regression** once `>= 2` full annual cycles of live Agmarknet data accumulate; collaborate with **KVK Targhadia / JAU** to fine-tune an **INT8 MobileNetV3 / EfficientNet-Lite** model on real field photos of groundnut, cotton, cumin, wheat, castor, bajra, and paddy with temperature-scaling calibration.
4. **Low-Bandwidth & Voice Access:** Gujarati voice-to-text queries, PWA offline caching, and WhatsApp alert integration.

---

## 16. Testing Results

Verified in [TESTING_REPORT.md](TESTING_REPORT.md) and post-fix re-runs:

| Suite | Result | Verified Scope |
| :--- | :---: | :--- |
| **Backend (`pytest -v`)** | **15 / 15 passed** | Auth/JWT tamper block (`401`), cross-user IDOR (`404`), SQLi safety, upload security + **EXIF strip**, crop recommender, price forecast, live Open-Meteo (IST `UTC+5:30` fix re-verified `1 passed in 12.44s`), deterministic `economics_calc`, complete E2E farmer workflow |
| **Frontend Unit (`vitest run`)** | **5 / 5 passed** | `en`/`gu`/`hi` translation parity (**151/151/151** keys, 0 missing, 0 empty) |
| **Static Route / Link Audit** | **15 routes, 0 broken** | Cross-check of all navigation links against `App.tsx` |
| **Production Build (`npm.cmd run build`)** | **0 errors** | `2,070` TypeScript/Vite modules compiled (`dist/assets/index-*.js` ~`272.51 kB` gzip) |
| **Production Security Guard & Health** | **PASS** | `APP_ENV=production` rejects default weak `SECRET_KEY`; `/health/live` & `/health/ready` return `200 OK` |
| **Automated Browser Visual QA** | **Pending / Blocked** | Chrome `DevToolsActivePort` unavailable in automation environment — explicitly **not** marked passed |

---

## 17. Conclusion

KhedutMitra AI demonstrates that an engineering student team can build a **production-styled, secure, multilingual, software-only agritech platform** tailored specifically to Rajkot and Saurashtra—without inflating claims, hiding demo data, or inventing unsafe AI recommendations. With 15 passing backend/security tests, 5 passing frontend parity tests, 3 real ML/inference pipelines, live weather integration, and a concrete field-validation kit, the prototype is ready for exhibition at **LJ Innovation Village 2027** and well-positioned for real-world pilot validation with Saurashtra farmers and KVK Targhadia.

---

## 18. Verified References

1. **Open-Meteo Weather API:** https://open-meteo.com/ *(live district forecast source)*
2. **Open Government Data (OGD) Platform India (`data.gov.in`):** https://data.gov.in/ *(Agmarknet daily commodity resource `9ef84268-d588-465a-a308-a864a43d0070`)*
3. **AGMARKNET — Directorate of Marketing & Inspection, Govt. of India:** https://agmarknet.gov.in/
4. **e-NAM — National Agriculture Market:** https://enam.gov.in/
5. **PM-KISAN:** https://pmkisan.gov.in/ · **PMFBY:** https://pmfby.gov.in/ · **iKhedut (Gujarat):** https://ikhedut.gujarat.gov.in/ · **Soil Health Card:** https://soilhealth.dac.gov.in/ · **KCC (myScheme):** https://www.myscheme.gov.in/schemes/kcc
6. **Pretrained Disease Model Checkpoint:** `onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX` (exported from `linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`, PlantVillage 38-class taxonomy)
7. **Core Open-Source Frameworks:** FastAPI, SQLAlchemy 2.0, Alembic, Scikit-learn, XGBoost, ONNX Runtime, React 18, Vite, Tailwind CSS, Recharts, Leaflet & OpenStreetMap
8. **Internal Companion Documents:** [ARCHITECTURE.md](ARCHITECTURE.md) · [API_DOCUMENTATION.md](API_DOCUMENTATION.md) · [ML_EVALUATION_REPORT.md](ML_EVALUATION_REPORT.md) · [TESTING_REPORT.md](TESTING_REPORT.md) · [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) · [FIELD_VALIDATION_KIT.md](FIELD_VALIDATION_KIT.md) · [DEMO_SCRIPT_LJ2027.md](DEMO_SCRIPT_LJ2027.md) · [data-sources.md](data-sources.md)

