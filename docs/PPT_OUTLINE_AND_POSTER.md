# KhedutMitra AI — PPT Outline, One-Page Poster & Pitch

**Event:** LJ Innovation Village 2027  
**Tagline:** *Smarter Farming. Better Decisions. Higher Profits.*  
**Brand Palette:** Forest Green (`#1B5E20`), Leaf Green (`#43A047`), Warm Earth (`#8D6E63`), Ochre Accent (`#C97A2B`), Clean White (`#FFFFFF`)

---

## Part A — Short Project Pitches

### 30-Second Elevator Pitch
> "Farmers in Rajkot and Saurashtra make five make-or-break decisions every season—what to sow, how much to spend, how to treat a crop disease, when to sell, and which mandi actually pays most after transport—yet existing apps are fragmented, English-heavy, and hide fake or stale data behind 'AI' labels. **KhedutMitra AI** brings all seven core workflows into one free, software-only web app in **Gujarati, Hindi, and English**—using real ML models, live weather, break-even accounting, and radical data honesty that never fakes live prices or unsafe pesticide doses."

### 60-Second Jury Pitch
> "Meet Rameshbhai, a farmer in Gondal taluka, Rajkot. He manages 15 Saurashtra bigha of medium black soil with borewell irrigation. Before buying seed, he wants to compare suitable crops against his budget—not generic national averages. Mid-season, he needs to log every rupee spent and check leaf spots safely without guessing chemical dosages. At harvest, he needs to know whether Gondal APMC or Rajkot APMC leaves more cash in his pocket *after* tractor transport and market fees.  
> **KhedutMitra AI** solves that entire cycle in one multilingual, zero-hardware platform built with React, FastAPI, PostgreSQL/Supabase, XGBoost, and CPU-friendly ONNX vision. Every screen explicitly badges whether data is `LIVE_API`, `VERIFIED_STATIC`, `DEMO_SNAPSHOT`, `MODEL_ESTIMATE`, or `USER_INPUT`. We don't claim unmeasured profit percentages—we built an auditable, tested prototype (15/15 Pytest, 5/5 Vitest) ready for real field validation with Rajkot farmers and KVK Targhadia."

---

## Part B — Professional 14-Slide PPT Outline

| Slide # | Title | Key On-Slide Content (Keep ≤ 35 words/slide) | Recommended Visual / Chart |
| :---: | :--- | :--- | :--- |
| **1** | **Title Slide** | **KhedutMitra AI** — *Smarter Farming. Better Decisions. Higher Profits.* · LJ Innovation Village 2027 · **TEAM S2H** — Prajapati Shubham, Bambharoliya Sarthak, Solanki Hiren · A.D. Patel Institute of Technology, Information Technology | Inline `KhedutMark` SVG + clean green/earth cover |
| **2** | **The Problem (Rajkot & Saurashtra)** | Fragmented tools across 5 critical season decisions · English-heavy portals · Unfamiliar units (`ha` vs `bigha`, `₹/qtl` vs `₹/20 kg`) · Unsafe disease guesses & hidden transport costs | Simple 5-icon farmer decision loop graphic |
| **3** | **Why Existing Apps Fall Short** | Generic datasets miss Gujarat crops (`groundnut`, `cumin`, `castor`, `wheat`, `bajra`) · Single-feature apps · Input-sales bias · Hidden stale/demo data | 3-row comparison matrix (Single-feature vs Input-tied vs KhedutMitra) |
| **4** | **Our Solution — 7 Core Modules** | Crop Planner · Market Intelligence · AI Crop Health · Farm Economics · Smart Selling · Weather/Risk Alerts · Schemes & Resources + Gujarati/Hindi/English | Screenshot collage / mobile + desktop mockup |
| **5** | **USP: Honesty, Localization & Safety** | One continuous farm profile · Explicit provenance badges (`LIVE_API`, `DEMO_SNAPSHOT`, `MODEL_ESTIMATE`, `VERIFIED_STATIC`) · Safety-first abstention · Zero IoT hardware cost | Badge strip graphic + Gujarati UI screenshot |
| **6** | **System Architecture (Modular Monolith)** | React 18/Vite/Tailwind → FastAPI/SQLAlchemy/Alembic → PostgreSQL/Supabase + Offline ML + Open-Meteo / Agmarknet / OSM | Mermaid diagram from [FINAL_PROJECT_DOCUMENTATION.md](FINAL_PROJECT_DOCUMENTATION.md#61-architecture-diagram) |
| **7** | **End-to-End Farmer Journey** | Register (`Rajkot`, `15 bigha`) → Crop Plan → Scenario Profit → Prices & `p10–p90` → Leaf Check → Expenses → Live Weather → Net Mandi Sale | Mermaid flowchart + *Rameshbhai Patel* persona card |
| **8** | **ML 1: Smart Crop Recommender (`v2-xgboost`)** | 4,400-row ICAR/JAU-anchored benchmark (audit rejected Kaggle) · 13 features · Holdout: **`74.89%` acc**, **`68.68%` macro-F1**, **`97.73%` top-3** · Paired with hard Gujarat filters | [02_model_comparison.png](../ml/reports/crop_recommendation/02_model_comparison.png) + [01_eda_class_and_missing.png](../ml/reports/crop_recommendation/01_eda_class_and_missing.png) |
| **9** | **ML 2: Market Price Intelligence (`v2-chronological`)** | Relative-return target (`7d`/`14d`/`30d`) · Chronological 80/20 split · Beats naive baseline on all 3 horizons · `p10–p90` bands · Badged **`DEMO_SNAPSHOT`** (no live key yet) | [01_market_price_historical_trends.png](../ml/reports/exhibition/01_market_price_historical_trends.png) + [02_groundnut_backtest_overlay.png](../ml/reports/market_forecasting/02_groundnut_backtest_overlay.png) |
| **10** | **ML 3: AI Crop Health — Honest Safety** | Real `MobileNetV2` ONNX (`9.23 MB`, 38 PlantVillage classes, `0.55` gate) · Supports **`maize`**; routes 7 uncovered Gujarat crops to **`unsupported_crop`** + **KVK Targhadia (`0281-2970091`)** · *No local field accuracy claimed* | Split screenshot: Maize ONNX result vs Groundnut abstention |
| **11** | **Farm Economics & Smart Selling** | Deterministic ledger (`₹53,000` demo season) · Break-even price & ROI · OpenStreetMap mandi comparison subtracting transport (`₹18/km` pickup, `₹28/km` tractor) & fees | [02_farming_expense_breakdown.png](../ml/reports/exhibition/02_farming_expense_breakdown.png) + [03_crop_profit_comparison.png](../ml/reports/exhibition/03_crop_profit_comparison.png) |
| **12** | **Testing, Security & Quality Audit** | **15/15 Pytest** (JWT, IDOR, SQLi, EXIF strip, IST weather fix) · **5/5 Vitest** (`151/151/151` i18n keys) · **0 broken routes** · Open gaps transparently listed | Compact green/amber QA scorecard table |
| **13** | **Sustainability, Target Users & Validation** | Free core for smallholders · B2B FPO SaaS + Institutional analytics + Neutral service listings · Zero fabricated ₹ claims — 15-question Rajkot survey kit ready | 3-pillar sustainability graphic + validation kit link |
| **14** | **Limitations, Roadmap & Thank You** | Next: live `DATA_GOV_IN_API_KEY`, DES/ICRISAT + Soil Health Card data, KVK/JAU field leaf photos, Gujarati voice, FPO pilot · Live Demo & Q&A | Clean timeline (`M1–2` → `M3–5` → `M6–12`) + [khedutmitra_qr.png](assets/khedutmitra_qr.png) (`https://github.com/sarthakpatel-298/Khedut-mittra-`) |

---

## Part C — One-Page Project Poster Blueprint (A1 / A0 Print Layout)

> Copy each block directly into a **3-column A1 portrait** (or **landscape**) canvas in Canva / Figma / PowerPoint.

### Header Banner (Full Width — `#1B5E20` Forest Green Background, White Text)
- **Logo + Title:** **KHEDUTMITRA AI** — *Smarter Farming. Better Decisions. Higher Profits.*
- **Subtitle:** Multilingual (`ગુજરાતી` · `हिन्दी` · `English`), Software-Only Agritech Decision Support for **Rajkot & Saurashtra, Gujarat**
- **Tagline Strip:** `LJ Innovation Village 2027  |  TEAM S2H  |  A.D. Patel Institute of Technology (Information Technology)  |  Prajapati Shubham · Bambharoliya Sarthak · Solanki Hiren`

### Column 1 — *Why & What*
- **The Problem:** Saurashtra farmers face fragmented advice across crop planning, expenses, leaf diseases, mandi timing, transport costs, weather, and schemes—often in English-only apps that hide simulated data.
- **Our Solution (7 Integrated Modules):**
  1. Smart Crop Planner (`XGBoost` + Gujarat rules)
  2. Market Price Intelligence (MSP + `p10–p90` bands)
  3. AI Crop Health Assistant (`ONNX` + safe abstention)
  4. Farm Economics Manager (break-even & ROI)
  5. Smart Selling Assistant (Leaflet map + net return)
  6. Weather & Risk Alerts (`LIVE_API` Open-Meteo)
  7. Verified Schemes & KVK Directory
- **Key Innovation — Data Honesty Badges:** `LIVE_API` · `CACHED_LIVE` · `VERIFIED_STATIC` · `DEMO_SNAPSHOT` · `MODEL_ESTIMATE` · `USER_INPUT`

### Column 2 — *How It Works*
- **Compact Architecture Strip:**  
  `React 18 + Vite + Tailwind + Recharts + Leaflet`  
  → `FastAPI + SQLAlchemy 2.0 + Alembic (JWT, EXIF Strip, Security Headers)`  
  → `PostgreSQL / Supabase (prod) · SQLite (local)` + `XGBoost / ONNX CPU` + `Open-Meteo` / `data.gov.in`
- **Visual 1 (Top Center):** Place `ml/reports/crop_recommendation/02_model_comparison.png`  
  *Caption:* Holdout comparison (`XGBoost` `74.89%` acc / `97.73%` top-3; synthetic ICAR/JAU benchmark)
- **Visual 2 (Bottom Center):** Place `ml/reports/exhibition/03_crop_profit_comparison.png`  
  *Caption:* 1-ha estimated economics (`MODEL/DEMO ESTIMATE — Not Guaranteed`)

### Column 3 — *Evidence, Safety & Next Steps*
- **Verified Engineering Metrics:**
  - `15 / 15` Backend API, Unit, E2E & Security tests passed (`pytest`)
  - `5 / 5` Frontend i18n parity tests passed (`151/151/151` `en`/`gu`/`hi` keys)
  - `15` Routes, `0` broken links, `0` TypeScript/build errors
  - **Crop Forecaster (`DEMO_SNAPSHOT`, chrono 80/20):** Beats naive baseline on `7d`, `14d`, and `30d`
  - **Disease Model (`MobileNetV2 ONNX`, `9.23 MB`):** Covers `maize`; honestly abstains on 7 uncovered Gujarat crops + refers to **KVK Targhadia (`0281-2970091`)** (*no local field accuracy claimed*)
- **Honest Impact & Sustainability:** Free core for smallholders; B2B FPO SaaS & institutional analytics post-pilot. **No unmeasured ₹/yield gain claimed**—15-question Rajkot field survey kit prepared for real validation.
- **Footer Strip:** ![KhedutMitra AI GitHub QR Code](assets/khedutmitra_qr.png) · Repository: https://github.com/sarthakpatel-298/Khedut-mittra- · *"Zero Hardware. Zero Fabricated Live Data. Built for Gujarat Farmers."*

