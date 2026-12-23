# KhedutMitra AI — Live Demonstration Script & Judge Q&A Guide

**Event:** LJ Innovation Village 2027  
**Project:** KhedutMitra AI (*"Smarter Farming. Better Decisions. Higher Profits."*)  
**Format:** 5-Minute Live Walkthrough + 2-Minute Backup Demo + Judge Q&A  
**Target Region:** Rajkot & Saurashtra, Gujarat  

> [!IMPORTANT]
> **Integrity Rules During the Live Pitch**
> 1. **Never present simulated/demo data as live data.** Explicitly point to the UI provenance badges as you click: `LIVE_API` (Open-Meteo weather), `VERIFIED_STATIC` (ICAR/JAU guides, MSP, schemes, KVK), `DEMO_SNAPSHOT` (seeded mandi history/prices without a live `DATA_GOV_IN_API_KEY`), `MODEL_ESTIMATE` (ML outputs + uncertainty bands), and `USER_INPUT` (farmer-entered plots & expenses).
> 2. **Never fabricate impact numbers.** Do **not** say *"our app increases farmer income by 25%"* or *"saves ₹15,000 per season"* until measured with real Saurashtra farmers. State only verified capabilities and explain how real impact will be measured using [FIELD_VALIDATION_KIT.md](FIELD_VALIDATION_KIT.md).
> 3. **Never guarantee yields, market prices, or certain disease diagnoses.**

---

## Pre-Demo Setup Checklist (5 Minutes Before Judging)

- [ ] Backend running on `http://127.0.0.1:8000` (verify `/api/v1/health/ready` returns `200 OK`).
- [ ] Frontend running on `http://127.0.0.1:5173` (or deployed Vercel URL).
- [ ] Pre-stage **two sample images** on your desktop:
  1. A **Maize leaf photo** (supported by the live 38-class PlantVillage ONNX model).
  2. A **Groundnut leaf photo** (to intentionally demonstrate honest `unsupported_crop` abstention + KVK referral).
- [ ] Keep **two browser tabs** ready (Tab 1: Fresh `/` landing page for live registration; Tab 2: Pre-logged into the seeded demo farmer profile with ₹53,000 logged expenses in case time runs tight).
- [ ] Pre-open backup chart PNGs from `ml/reports/exhibition/` in case Wi-Fi drops during pitching.
- [ ] Test language toggle (`ગુજરાતી` / `हिन्दी` / `English`) once to verify Gujarati font rendering on the projector.

---

## 1. Sample Farmer Scenario

| Field | Value (Matches Seeded Database Record) |
| :--- | :--- |
| **Farmer Name** | Rameshbhai Patel *(fictional demonstration persona)* |
| **Location** | Village **Veraval (Shapar)**, Gondal taluka, **Rajkot** district, Saurashtra |
| **Experience & Language** | 14 years farming · Prefers **Gujarati (`ગુજરાતી`)** and **Saurashtra Bigha** |
| **Farm Plot** | *Gondal Road Farm* — **2.428 ha** (~15 Saurashtra bigha / 6 acres) |
| **Soil & Irrigation** | Medium black soil · Borewell irrigation (medium water availability) |
| **Active Season Plan** | **Kharif Groundnut** on **1.619 ha** (~10 bigha / 4 acres) |
| **Sample Logged Expenses** | Seed (`₹14,500`) + Fertilizer (`₹9,200`) + Pesticide (`₹4,800`) + Labor (`₹16,000`) + Machinery Rent (`₹8,500`) = **`₹53,000` (`USER_INPUT / DEMO`)** |
| **Reference Crop Target** | Expected yield `20.0 qtl/ha` (`32.38 qtl` total) × sample price `₹6,400/qtl` = **`₹2,07,232`** est. gross revenue *(note: net profit estimate excludes any unlogged irrigation, harvest transport, or land-lease costs)* |
| **Key Decision Question** | *Which crop fits my Rajkot soil & water best, what are my costs/risks, and which APMC mandi gives the highest net return after transport?* |

---

## 2. Full 5-Minute Live Demonstration Script

> **Pacing:** ~5:00 total (300 seconds). Click steadily while narrating—never silently read tables aloud.

### `[0:00 – 0:25]` Opening Hook (25 sec)
- **Screen:** Landing Page (`/`) — briefly toggle language switcher (`EN` → `ગુજરાતી` → `EN`).
- **Say:**  
  *"Judges, meet Rameshbhai — a farmer from Gondal taluka, Rajkot. Every season, he makes five high-stakes decisions: what to sow, how much to spend, how to handle a leaf spot, when to sell, and which mandi actually pays more after tractor transport. Existing apps give fragmented guesses. **KhedutMitra AI** brings all of these decisions into one multilingual, software-only platform — in Gujarati, Hindi, and English — with strict data honesty about what is live, what is estimated, and what is demo data."*

### `[0:25 – 0:55]` Step 1: Register & Enter Farm Information (30 sec)
- **Screen:** `/register` → `/profile` (create a quick account OR show pre-registered *Rameshbhai Patel* profile if presenter wants to avoid typing live).
- **Action:** Show district (**Rajkot**), village (**Veraval (Shapar)**), preferred area unit (**Saurashtra Bigha**), farm size (**15 bigha / 2.428 ha**), soil (**Medium Black**), and water (**Borewell — Medium**).
- **Say:**  
  *"First, Rameshbhai registers and enters his actual plot profile once — Rajkot district, medium black soil, borewell water, and 15 Saurashtra bigha. Because units matter locally, he sees bigha instead of forcing hectares. Every module downstream shares this exact saved farm profile."*
- **Real-World Value:** Eliminates repetitive data entry and anchors recommendations to local units, soil, and water constraints rather than generic country-wide averages.

### `[0:55 – 1:30]` Step 2: Smart Crop Recommendations (35 sec)
- **Screen:** `/crop-planner`
- **Action:** Select **Kharif**, medium black soil, medium water, land area, and budget → click Recommend. Point to the top 3 cards, suitability scores, and **`MODEL_ESTIMATE`** badge.
- **Say:**  
  *"Next, Smart Crop Planner combines hard Gujarat agronomic filters — season, water, and budget — with our trained `XGBoost` model (`v2-xgboost`). Notice we show **top-3 options** with suitability explanations, water tiers, and sowing windows. Honestly, this v2 model is trained on a 4,400-row ICAR/JAU-anchored benchmark — not empirical farm surveys — because generic Kaggle datasets miss Gujarat staples like groundnut, cumin, castor, wheat, and bajra. On our untouched holdout split, `XGBoost` reaches **74.89% top-1** and **97.73% top-3 hit rate**."*
- **Real-World Value:** Prevents costly crop-water mismatches (e.g., advising low-water options instead of water-heavy paddy in dry Saurashtra talukas) while keeping the farmer in control of the final choice.

### `[1:30 – 2:00]` Step 3: Compare Possible Crop Profitability (30 sec)
- **Screen:** `/economics` (Scenario Comparison section)
- **Action:** Show side-by-side 1-hectare estimates comparing crops (e.g., Cumin, Castor, Cotton, Groundnut, Wheat, Pearl Millet) using cost, revenue, and break-even price.
- **Say:**  
  *"Suitability alone doesn't pay bills. In Farm Economics, Rameshbhai compares crop scenarios side-by-side — estimated cultivation cost, expected revenue, break-even price per quintal, and profit margin — computed by deterministic, unit-tested accounting formulas. Every figure clearly carries a **`MODEL_ESTIMATE`** label so farmers treat it as a planning range, never a guaranteed income."*
- **Real-World Value:** Helps farmers compare risk-reward before buying seed — for instance, high-value cumin with weather sensitivity versus lower-cost, drought-tolerant castor or bajra.

### `[2:00 – 2:30]` Step 4: Historical Mandi Prices (30 sec)
- **Screen:** `/market-prices`
- **Action:** Select **Groundnut** at **Rajkot APMC**. Hover over the Recharts line and point out the **MSP reference line (`₹6,783/qtl`, 2024–25)** and the **`DEMO_SNAPSHOT`** badge.
- **Say:**  
  *"Before planning his sale, Rameshbhai checks historical mandi trends alongside the official **MSP reference line** (`₹6,783/qtl` for groundnut). Notice this amber badge: **`DEMO_SNAPSHOT`**. Our backend already has a `data.gov.in` Agmarknet adapter, and because no live API key is configured in this demo environment, we refuse to pretend this seeded 400-day series is live today."*
- **Real-World Value:** Teaches farmers to compare mandi offers against MSP and seasonal patterns instead of accepting the first local buyer quote.

### `[2:30 – 2:55]` Step 5: Clearly Labelled Price Forecast (25 sec)
- **Screen:** `/market-prices` (Forecast panel: `7d`, `14d`, `30d`)
- **Action:** Toggle horizon to **14 days** and **30 days**; highlight the shaded **`p10–p90` uncertainty band** and `MODEL_ESTIMATE` + `DEMO_SNAPSHOT` badge.
- **Say:**  
  *"Here is our walk-forward price forecast (`v2-chronological-multi-model`) with an explicit **`p10–p90` uncertainty band** — never a single fake guaranteed price. Trained chronologically with zero future leakage on `DEMO_SNAPSHOT`, our models beat the naive baseline across all three horizons (`7d` Linear Regression, `14d` & `30d` XGBoost). It helps frame a sell-now versus wait decision transparently."*
- **Real-World Value:** Shifts selling decisions from panic selling at harvest glut to risk-aware comparison of expected price bands versus storage risk.

### `[2:55 – 3:35]` Step 6: AI Crop Health Check — Honest Safety First (40 sec)
- **Screen:** `/crop-health`
- **Action:** Upload the **Maize leaf photo** (real ONNX inference) → highlight confidence score, `POSSIBLE match` wording, and safety panel. *(Bonus 5-second beat: select **Groundnut** and upload the groundnut photo to show **`unsupported_crop`** abstention + verified Tikka guide + **KVK Targhadia `0281-2970091`** referral!)*
- **Say:**  
  *"Now suppose Rameshbhai sees leaf spots. Our FastAPI backend strips EXIF data, validates file size and type, and runs a real `MobileNetV2` ONNX model (`9.23 MB`, 38 PlantVillage classes). On **maize**, it returns a real prediction gated by a `0.55` confidence threshold. **Crucially**, standard PlantVillage does **not** include groundnut, cotton, wheat, cumin, castor, bajra, or paddy. Rather than hallucinating a dangerous guess, selecting **groundnut** triggers honest abstention (`unsupported_crop`) with verified symptom guidance and **KVK Targhadia's** contact. We never invent pesticide dosages."*
- **Real-World Value:** Protects farmers from misdiagnosis and unnecessary or unsafe chemical spraying while giving instant preventive guidance and direct expert escalation.

### `[3:35 – 4:00]` Step 7: Record Farming Expenses (25 sec)
- **Screen:** `/economics` (Expense Ledger)
- **Action:** Show the seeded **`₹53,000`** Kharif Groundnut expenses (`Labor ₹16,000`, `Seed ₹14,500`, `Fertilizer ₹9,200`, `Machinery ₹8,500`, `Pesticide ₹4,800`), then add one quick entry (e.g., `Irrigation ₹1,500`) and watch total cost & break-even update live.
- **Say:**  
  *"Most farmers only discover whether they earned or lost money after harvest. Here Rameshbhai logs a real ₹1,500 irrigation expense and immediately sees total cost, cost per acre, and break-even selling price update in real time — clearly separating actual logged expenses from future estimates."*
- **Real-World Value:** Builds season-long financial visibility so farmers know the minimum mandi price needed just to break even.

### `[4:00 – 4:30]` Step 8: Compare Selling Markets & Transport Cost (30 sec)
- **Screen:** `/smart-selling`
- **Action:** Show nearby Saurashtra mandis (**Rajkot, Gondal, Jasdan, Dhoraji, Jetpur**) on the Leaflet/OpenStreetMap map. Select **Tractor Trolley** (`₹28/km` editable preset) or **Mini Pickup** (`₹18/km` editable preset) and enter produce quantity (`32 qtl`).
- **Say:**  
  *"A higher mandi rate per quintal doesn't always mean higher take-home cash. Smart Selling calculates **Net Revenue = Gross Revenue − Transport − Market Fee − Handling**, plotting nearby APMC yards on OpenStreetMap. Farmers can edit the vehicle rate (`₹18/km` pickup, `₹28/km` tractor trolley) to match their actual local hire cost."*
- **Real-World Value:** Exposes hidden transport and market-fee erosion before a farmer commits to hauling produce to a distant yard.

### `[4:30 – 5:00]` Step 9: Live Weather, Risk Alerts & Closing (30 sec)
- **Screen:** `/risk-alerts` (briefly flash `/assistant` or `/schemes` if 5 sec remain)
- **Action:** Point to the **`LIVE_API` (Open-Meteo)** badge, Rajkot 7-day forecast, crop-specific risk alert, and pending Tikka scouting reminder.
- **Say:**  
  *"Finally, Weather & Risk Alerts pulls **real `LIVE_API` Open-Meteo data** for Rajkot with 6-hour caching and converts forecasts into plain-language reminders — like scouting groundnut leaves during humid spells. And it connects directly to verified schemes like **PMFBY**, **PM-KISAN**, and **Soil Health Card**.*  
  *To sum up: KhedutMitra AI is a working, multilingual, honest agritech platform built for Gujarat — ready for field testing with Rajkot farmers and KVK Targhadia. Thank you — we welcome your questions!"*

---

## 3. Two-Minute Backup Demonstration (Buzzer / Low-Time / Network Fallback)

> **When to use:** Time reduced to 2 minutes, slow hall Wi-Fi, or judge says *"just show me the core."*  
> Use **Tab 2** (already logged in as *Rameshbhai Patel*). If offline, switch to the pre-saved PNG charts in `ml/reports/exhibition/`.

| Time | Screen | Exact Action | Key Message (20–25 sec each) |
| :---: | :--- | :--- | :--- |
| **`0:00 – 0:20`** | `/dashboard` | Show **Gujarati toggle** + Rajkot profile + `LIVE_API` weather card. | *"One multilingual platform for Rajkot farmers — connecting soil, prices, expenses, leaf health, selling, and live weather with explicit data-honesty badges."* |
| **`0:20 – 0:50`** | `/crop-planner` | Run Kharif / medium black soil / medium water. | *"Hard Gujarat filters + `XGBoost` (`v2-xgboost`): 74.89% top-1, 97.73% top-3 on our ICAR/JAU-anchored benchmark — transparently documented."* |
| **`0:50 – 1:15`** | `/market-prices` | Show Rajkot Groundnut trend + MSP + `14d` forecast band. | *"Historical prices vs MSP plus `p10–p90` forecast bands — clearly badged `DEMO_SNAPSHOT` until live Agmarknet API key is added."* |
| **`1:15 – 1:40`** | `/smart-selling` | Compare Rajkot vs Gondal with `Tractor Trolley` (`₹28/km`). | *"Ranks mandis by real take-home net return after transport & fees, not misleading headline rates."* |
| **`1:40 – 2:00`** | `/crop-health` | Mention ONNX maize model + show `groundnut` abstention + KVK referral. | *"Real ONNX screening on maize; honest refusal on unsupported crops to prevent harmful misdiagnosis or fake dosages. Ready for real farmer validation."* |

---

## 4. Expected Judge Questions & Evidence-Backed Answers

### A. Technical Questions

#### Q1: *"Are you using real ML models or just hardcoded if-else statements?"*
**Answer:**  
"Both — deliberately, as a **hybrid system**.
- **Smart Crop Recommender (`v2-xgboost`)** is a real scikit-learn `Pipeline` + `XGBoost` classifier compared against `Decision Tree` and `Random Forest` using 5-fold `StratifiedKFold` CV and an untouched 80/20 stratified holdout (`880` rows): `XGBoost` achieved **`0.7489` accuracy**, **`0.6868` macro-F1**, and **`0.9773` top-3 hit rate** (vs `Decision Tree` `0.6386` / `0.5863`). It is paired with hard Gujarat agronomic constraints so an ML edge case never suggests paddy for dryland Rajkot.
- **Market Price Forecaster (`v2-chronological-multi-model`)** trains `Linear Regression`, `Random Forest`, and `XGBoost` on 15 strictly lagged/rolling/seasonal features predicting future relative return (`price(t+h)/price(t) - 1`) with chronological 80/20 validation — beating the naive baseline on all three horizons (`7d` `₹147.20` vs `₹147.64`, `14d` `₹194.91` vs `₹204.28`, `30d` `₹244.55` vs `₹277.05` MAE).
- **Crop Disease Classifier (`v1-mobilenetv2-plantvillage-onnx`)** runs a real **`9.23 MB` MobileNetV2 ONNX** model on CPU (`[1, 3, 224, 224]`) with `0.55` confidence gating."

#### Q2: *"Your crop recommender is trained on synthetic data — doesn't that make 74.89% meaningless?"*
**Answer:**  
"It means 74.89% proves **pipeline correctness and generalization inside the ICAR/JAU-anchored agronomic benchmark**, **not** guaranteed real-world yield accuracy — and we state that explicitly in our [ML Evaluation Report](ML_EVALUATION_REPORT.md). We audited the popular Kaggle `Crop_recommendation.csv` first and rejected it because it completely omits groundnut, cumin, castor, wheat, and bajra. To move to real-world validation, the exact next step is retraining on district-level DES/ICRISAT yield histories, anonymized Soil Health Card records, and opt-in farmer outcomes."

#### Q3: *"Why didn't your disease model classify groundnut or cotton leaves?"*
**Answer:**  
"Honesty and farmer safety. The standard public 38-class **PlantVillage** taxonomy covers **maize** among Gujarat's 8 core crops, and **omits** groundnut, cotton, wheat, cumin, castor, bajra, and paddy. A closed-set softmax model would happily misclassify a groundnut leaf as tomato or apple blight with high confidence! Instead, our adapter checks crop coverage first, safely returns `unsupported_crop`, displays verified symptom guides, and directs the farmer to **KVK Targhadia (`0281-2970091`)**. Building a field-annotated Gujarat leaf dataset with KVK/JAU is our top ML roadmap item."

#### Q4: *"Why didn't you use SARIMA, Prophet, or an LLM for price forecasting?"*
**Answer:**  
"Two reasons: first, ~400 days (~1.1 annual cycles) is statistically insufficient for stable annual seasonality in SARIMA/Prophet (which require `>= 2` full cycles). Second, LLMs should not fabricate numerical price predictions. Once `>= 2` years of live Agmarknet observations are ingested via our `data.gov.in` adapter, our evaluation pipeline is ready to benchmark SARIMA/Prophet and quantile regression alongside XGBoost."

#### Q5: *"How is the architecture structured, and how do you handle security & quality?"*
**Answer:**  
"It's a clean **modular monolith** — React 18 + Vite + Tailwind + Recharts + Leaflet on the frontend, FastAPI + SQLAlchemy 2.0 + Alembic on the backend (portable across PostgreSQL, Supabase, and SQLite), with ML isolated in `ml/` & `ml_models/`. Security and QA verified in [TESTING_REPORT.md](TESTING_REPORT.md):
- **Auth & isolation:** JWT + PBKDF2-HMAC hashing; cross-user IDOR tests confirm Farmer B gets `404` accessing Farmer A's plots/expenses/reminders.
- **Upload security:** Empty, `>5 MB`, spoofed script, `<32px`, and path-traversal filenames blocked; **EXIF metadata stripped** on saved images.
- **HTTP hardening & tests:** Security headers middleware (`nosniff`, `DENY`, `strict-origin-when-cross-origin`), `APP_ENV=production` weak-`SECRET_KEY` startup guard, **15/15 Pytest** tests passing, **5/5 Vitest** tests passing (151/151/151 `en`/`gu`/`hi` translation parity).
- **Known remaining gaps (disclosed openly):** We still need `slowapi` rate limiting on auth/upload endpoints, route-level `React.lazy()` code splitting (main JS chunk is ~272 kB gzipped), and live Chrome visual viewport verification once remote debugging is enabled."

#### Q6: *"What happens if live APIs or the internet go down?"*
**Answer:**  
"Open-Meteo weather is cached in the database for **6 hours** (`CACHED_LIVE` with `as_of` timestamp). If `DATA_GOV_IN_API_KEY` is missing or unreachable, the market module falls back explicitly to labeled `DEMO_SNAPSHOT` rather than crashing or faking live numbers. Disease inference runs **locally on CPU via ONNX** (no GPU API dependency), and the AI Farmer Assistant has a grounded rule-based fallback when no `GEMINI_API_KEY` is configured."

---

### B. Business, Adoption & Impact Questions

#### Q7: *"How much money or yield do farmers actually gain using KhedutMitra AI?"*
**Answer:**  
"**We do not claim a measured rupee or percentage gain yet**, because we have not completed a live multi-season field trial with farmers. Anyone quoting '30% higher profit' at a prototype stage would be guessing. What *is* verifiable today is the **decision workflow** — bringing 7 fragmented tools (crop suitability, break-even accounting, MSP/price trends, net-after-transport mandi ranking, disease screening, weather risks, and schemes) into one Gujarati-first interface. Our [FIELD_VALIDATION_KIT.md](FIELD_VALIDATION_KIT.md) defines a 15-question Rajkot farmer survey and metrics (time-to-decision, expense-tracking completion, mandi net-return delta, and advisory trust) to measure real impact honestly."

#### Q8: *"Will ordinary rural farmers in Saurashtra actually understand and trust this?"*
**Answer:**  
"Three design choices address usability and trust:
1. **Gujarati-first (`ગુજરાતી`) UI & local units** (`Saurashtra bigha` alongside acres/hectares).
2. **Low-clutter, large-touch mobile layout** with zero hardware/IoT purchase required — it runs in a standard smartphone browser.
3. **Radical transparency** — farmers lose trust quickly after one bad prediction, so we show confidence ranges (`p10–p90`), never prescribe risky chemical dosages, and explicitly defer uncertain diseases to local KVK experts."

#### Q9: *"How is KhedutMitra AI different from Kisan Suvidha, Plantix, or DeHaat?"*
**Answer:**  
"Existing platforms usually solve **one vertical** (e.g., Plantix focuses on photo diagnosis; commercial marketplaces tie advice to selling their own inputs). KhedutMitra AI is **vendor-neutral, software-only, and connects the full financial cycle** for Saurashtra — linking plot soil/water → crop profitability → season expense ledger → break-even price → **net-after-transport APMC mandi comparison**. It also explicitly refuses to bluff on unsupported Gujarat crops or demo data."

#### Q10: *"What is your sustainability / monetization model without exploiting small farmers?"*
**Answer:**  
"Core farmer features (multilingual planning, expense tracking, weather alerts, schemes, MSP lookup) should stay **free** for smallholder farmers. Realistic B2B/institutional sustainability paths to explore after field validation:
- **FPO / Cooperative SaaS subscriptions** (bulk multi-farmer dashboards, aggregated harvest planning & transport pooling for Farmer Producer Organizations).
- **Agri-university / state extension / CSR partnerships** (anonymized regional pest/risk analytics & scheme awareness campaigns).
- **Optional non-biased marketplace listings** (verified equipment rentals, cold-storage booking fees, and logistics aggregation — keeping agronomic advice strictly independent)."

#### Q11: *"What is your 6–12 month roadmap after LJ Innovation Village 2027?"*
**Answer:**  
1. **Months 1–2:** Run the 15-question Rajkot/Gondal farmer validation kit (30–50 farmers), fix usability friction, add rate limiting & Playwright visual QA, configure live `DATA_GOV_IN_API_KEY`.
2. **Months 3–5:** Collaborate with **KVK Targhadia / JAU** to collect real field-annotated photos for groundnut, cotton, and cumin; integrate Soil Health Card inputs & DES/ICRISAT historical yields.
3. **Months 6–12:** Retrain crop & price models on multi-year live data (benchmarking SARIMA/Prophet + fine-tuned INT8 edge disease models), add WhatsApp/voice-note accessibility in Gujarati, and pilot with 1–2 Saurashtra FPOs.

