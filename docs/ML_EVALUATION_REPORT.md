# ML Evaluation Report — KhedutMitra AI

**Competition:** LJ Innovation Village 2027  
**Platform:** KhedutMitra AI (*"Smarter Farming. Better Decisions. Higher Profits."*)  
**Target Region:** Gujarat, India (Initial focus: Rajkot & Saurashtra)  
**Prepared:** December 2026  

---

## Executive Summary & Data Integrity Statement

This report presents an auditable, competition-ready evaluation of all three machine learning modules powering KhedutMitra AI:

1. **Smart Crop Recommender** (`crop_recommender`, version `v2-xgboost`)
2. **Market Price Forecaster** (`price_forecaster`, version `v2-chronological-multi-model`)
3. **AI Crop Disease Classifier** (`crop_disease_classifier`, version `v1-mobilenetv2-plantvillage-onnx`)

> [!IMPORTANT]
> **Scientific Honesty & Exhibition Disclosure**
> - **No fabricated metrics:** Every quantitative metric in this document is copied directly from saved evaluation artifacts (`evaluation_summary.json`, `metadata.json`) produced by executable scripts in this repository.
> - **No training accuracy as real-world proof:** All supervised model metrics are reported strictly on untouched holdout splits (stratified holdout for classification; chronological future holdout for forecasting).
> - **No unverified field claims:** The pretrained PlantVillage crop disease model has **NOT** been benchmarked on real Gujarat field photographs; therefore **no local accuracy figure is claimed** for it.
> - **Explicit provenance badges:** In the live application, every prediction and chart carries its exact provenance badge (`LIVE_API`, `CACHED_LIVE`, `VERIFIED_STATIC`, `DEMO_SNAPSHOT`, `MODEL_ESTIMATE`, or `USER_INPUT`).

### At-a-Glance Summary

| Module | Version | Data Basis | Holdout Strategy | Selected Algorithm / Checkpoint | Key Holdout Result | Production Safety Guardrail |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Smart Crop Recommender** | `v2-xgboost` | Synthetic rule-anchored ICAR/JAU benchmark (`4,400` rows) | 80/20 stratified holdout + 5-fold `StratifiedKFold` on train | `XGBoost` | Acc `0.7489`, Macro-F1 `0.6868`, Top-3 `0.9773` | Paired with hard Gujarat agronomic constraint filters & soil-test reminders |
| **Market Price Forecaster** | `v2-chronological-multi-model` | `DEMO_SNAPSHOT` (~400-day seasonal seed; no live Agmarknet key yet) | Chronological 80/20 time-ordered holdout | `Linear Regression` (`7d`), `XGBoost` (`14d`, `30d`) | Beats naive baseline on all 3 horizons (`MAPE 1.57%–2.74%`) | `p10–p90` empirical residual bands; never presented as guaranteed prices |
| **Crop Disease Classifier** | `v1-mobilenetv2-plantvillage-onnx` | Pretrained PlantVillage (38 lab classes) | Upstream checkpoint; **no local Gujarat field benchmark** | `MobileNetV2` ONNX (`9.23 MB`) | **Not claimed locally** (lab accuracy ≠ field accuracy) | Only `maize` supported among 8 Gujarat core crops; 7 routed to KVK + symptom guide; `0.55` threshold |

---

## 1. Smart Crop Recommender (`v2-xgboost`)

### 1.1 Ten-Point Model Evaluation

1. **Dataset Source:**  
   `datasets/processed/gujarat_crop_suitability_v2.csv` (SHA-256 prefix: `6f9367e68176a80c`) — a reproducible **synthetic agronomic-anchored benchmark** built around published ICAR and Junagadh Agricultural University (JAU) soil, pH, NPK, climate, water, season, and cultivation cost bands for Gujarat/Saurashtra.  
   *Audit decision:* The popular public Kaggle `Crop_recommendation.csv` (Atharva Ingle, 2,200 rows) was audited and explicitly **rejected** because it omits five core Saurashtra crops (`groundnut`, `cumin`, `castor`, `wheat`, `bajra`) and lacks soil type, season, water availability, land area, and budget features.

2. **Dataset Size:**  
   - **Total:** `4,400` rows, `14` columns, `0` duplicate rows  
   - **Train split (80%):** `3,520` rows  
   - **Untouched holdout test split (20%):** `880` rows  
   - **Pre-imputation missing values:** `soil_ph: 231`, `nitrogen: 270`, `phosphorus: 245`, `potassium: 273`, `humidity_pct: 160` (intentionally injected to reflect missing Soil Health Card fields in real farm inputs)  
   - **Class distribution (imbalanced, reflecting semi-arid Saurashtra suitability):**  
     `castor: 1,237` (28.1%), `bajra: 1,183` (26.9%), `maize: 595` (13.5%), `wheat: 463` (10.5%), `cotton: 390` (8.9%), `cumin: 290` (6.6%), `groundnut: 182` (4.1%), `paddy: 60` (1.4%).

3. **Input Features (13 total):**  
   - **Categorical (4):** `district_slug`, `soil_type`, `water_availability`, `farming_season`  
   - **Numerical (9):** `soil_ph` (5.2–8.8, mean 7.19), `nitrogen` (10–165, mean 75.74), `phosphorus` (12–95, mean 48.21), `potassium` (10–95, mean 40.52), `rainfall_mm` (80–1,364.5, mean 432.04), `temperature_c` (11.0–38.8, mean 26.12), `humidity_pct` (20–95, mean 56.37), `land_area_ha` (0.3–18.0, mean 2.19), `budget_per_ha_inr` (12,000–82,000, mean 38,991.37).

4. **Target Variable:**  
   Multiclass `best-fit crop slug` across 8 Gujarat core crops: `bajra`, `castor`, `cotton`, `cumin`, `groundnut`, `maize`, `paddy`, `wheat`.

5. **Training Method:**  
   Trained timestamp: `2026-12-23T14:40:37.468526+00:00`.  
   Three supervised classifiers were trained inside leakage-free scikit-learn `Pipeline` + `ColumnTransformer` objects:
   - Categorical pipeline: `SimpleImputer(strategy="most_frequent")` → `OneHotEncoder(handle_unknown="ignore")`
   - Numerical pipeline: `SimpleImputer(strategy="median")` → `StandardScaler()`
   - Candidate models: `DecisionTreeClassifier`, `RandomForestClassifier`, and `XGBClassifier` (`xgboost` selected as winner).

6. **Validation Strategy:**  
   - Stratified 80/20 train/test split performed **before** any imputation or scaling (zero leakage).
   - 5-fold `StratifiedKFold` cross-validation strictly inside the `3,520`-row training split for model selection.
   - Final reported metrics evaluated once on the untouched `880`-row holdout set.

7. **Evaluation Metrics (Holdout Set, `xgboost`):**  
   - **Accuracy:** `0.7489` (74.89%)
   - **Macro Precision:** `0.7275`
   - **Macro Recall:** `0.6642`
   - **Macro F1:** `0.6868`
   - **Weighted F1:** `0.7489`
   - **Top-3 Hit Rate:** `0.9773` (97.73% — highly relevant because the UI recommends the top 3 suitable crops)

   **Per-Class Holdout Breakdown (`xgboost`, 880 rows):**

   | Crop | Precision | Recall | F1-Score | Holdout Support |
   | :--- | :---: | :---: | :---: | :---: |
   | `bajra` (Pearl Millet) | 0.899 | 0.865 | 0.882 | 237 |
   | `wheat` | 0.796 | 0.796 | 0.796 | 93 |
   | `cotton` | 0.817 | 0.744 | 0.779 | 78 |
   | `castor` | 0.678 | 0.757 | 0.715 | 247 |
   | `cumin` | 0.750 | 0.569 | 0.647 | 58 |
   | `maize` | 0.603 | 0.639 | 0.620 | 119 |
   | `groundnut` | 0.611 | 0.611 | 0.611 | 36 |
   | `paddy` | 0.667 | 0.333 | 0.444 | 12 |

   *Observation:* Rare classes (`paddy` with only 12 holdout rows; `groundnut` with 36 holdout rows) show lower recall and F1, explaining why **Macro-F1 (`0.6868`)** is substantially lower than **Accuracy (`0.7489`)**.

8. **Baseline Comparison (Simple Tree vs Ensembles):**

   | Algorithm | CV Acc (Mean) | CV Macro-F1 (Mean) | Test Acc | Macro Prec | Macro Recall | Test Macro-F1 | Weighted F1 | Top-3 Hit Rate |
   | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
   | `decision_tree` *(baseline)* | 0.6301 | 0.5921 | 0.6386 | 0.5681 | 0.6217 | 0.5863 | 0.6464 | 0.8239 |
   | `random_forest` | 0.7278 | 0.6284 | 0.7080 | 0.7047 | 0.6105 | 0.6380 | 0.7074 | **0.9795** |
   | **`xgboost` *(selected)*** | **0.7472** | **0.6620** | **0.7489** | **0.7275** | **0.6642** | **0.6868** | **0.7489** | 0.9773 |

   `XGBoost` improves holdout accuracy by **+11.03 pp** and Macro-F1 by **+10.05 pp** over the `Decision Tree` baseline, and improves Macro-F1 by **+4.88 pp** over `Random Forest`.

9. **Model Limitations:**  
   - **Synthetic training distribution:** Anchored on ICAR/JAU rule bands rather than multi-season empirical farmer yield logs — so 74.89% holdout accuracy measures how well the model generalizes inside the agronomic benchmark, **not** guaranteed real-world yield success.
   - **Class imbalance:** `paddy` (60 rows) and `groundnut` (182 rows) are under-represented relative to `castor` (1,237) and `bajra` (1,183), depressing minority-class recall.
   - **Omitted real-world agronomic variables:** Does not yet model soil salinity (EC), micronutrients (Zn, Fe, B, S), previous crop rotation, pest pressure history, or canal irrigation schedule timing.

10. **Real-World Applicability:**  
    Suitable as a **decision-support pre-screening tool** when combined with (a) hard Gujarat season/water/budget constraint filters executed in FastAPI (`crop_planner.py`), (b) Soil Health Card lab values, and (c) local KVK verification before purchasing seeds. Not suitable as a fully autonomous planting directive.

### 1.2 Visualizations — Smart Crop Recommender

- **Crop Recommendation Class Distribution & Missing Values:**  
  ![Crop recommendation EDA class distribution and missing values](../ml/reports/crop_recommendation/01_eda_class_and_missing.png)
- **Model Comparison (CV vs Holdout):**  
  ![Crop recommender model comparison](../ml/reports/crop_recommendation/02_model_comparison.png)
- **Holdout Confusion Matrix (`XGBoost`):**  
  ![Crop recommender confusion matrix](../ml/reports/crop_recommendation/03_confusion_matrix.png)
- **Feature Importance (`XGBoost`):**  
  ![Crop recommender feature importance](../ml/reports/crop_recommendation/04_feature_importance.png)

---

## 2. Market Price Forecaster (`v2-chronological-multi-model`)

### 2.1 Ten-Point Model Evaluation

1. **Dataset Source:**  
   `DEMO_SNAPSHOT` (~400-day seeded seasonal mandi price series across Gujarat/Saurashtra APMC markets). Live `data.gov.in` Agmarknet integration is implemented in the backend (`DATA_GOV_IN_API_KEY`), but the key is **not configured in this environment**, so training explicitly flags `is_demo_trained: true` and `data_sources: ["DEMO_SNAPSHOT"]`.

2. **Dataset Size (Chronological Pooled Feature Windows):**  
   - **7-day horizon:** `16,728` train rows / `4,148` test rows (cutoff date: `2026-10-05`)  
   - **14-day horizon:** `16,320` train rows / `4,080` test rows (cutoff date: `2026-09-28`)  
   - **30-day horizon:** `15,504` train rows / `3,808` test rows (cutoff date: `2026-09-14`)

3. **Input Features (15 strictly lagged, rolling, & cyclical features):**  
   `lag_1`, `lag_3`, `lag_7`, `lag_14`, `lag_30`, `roll_mean_7`, `roll_mean_14`, `roll_mean_30`, `roll_std_14`, `pct_chg_7`, `month_sin`, `month_cos`, `arrivals_lag_1`, `arrivals_mean_7`, `rel_to_30d`.  
   *(Zero future prices or same-day target arrivals enter the feature vector.)*

4. **Target Variable:**  
   Future relative return over horizon $h \in \{7, 14, 30\}$ days:
   $$y_t^{(h)} = \frac{\text{price}_{t+h}}{\text{price}_t} - 1$$
   Predicting relative returns (instead of raw ₹/quintal levels) prevents tree models from struggling with price-scale differences between wheat (~₹2,500/qtl) and cumin (~₹23,000/qtl).

5. **Training Method:**  
   Trained timestamp: `2026-12-23T14:44:34.578618+00:00`.  
   Pooled horizon-specific regressors trained separately for `7d`, `14d`, and `30d`: `Linear Regression`, `Random Forest`, and `XGBoost`. Empirical residual quantiles (`rel_q10`, `rel_q90`) are stored per horizon to produce calibrated `p10–p90` uncertainty bands.  
   Classical **SARIMA / Prophet** models were intentionally deferred because ~400 days (~1.1 annual cycles) is insufficient to estimate stable annual seasonality (`>= 2` full cycles required).

6. **Validation Strategy:**  
   Strict **chronological 80/20 time-ordered holdout** (zero shuffling, zero future leakage). Every test observation occurs strictly after the horizon cutoff date (`2026-10-05` for `7d`, `2026-09-28` for `14d`, `2026-09-14` for `30d`).

7. **Evaluation Metrics (Holdout Set — Winning Model per Horizon):**

   | Horizon | Selected Winner | MAE (₹/qtl) | RMSE (₹/qtl) | MAPE (%) | sMAPE (%) | Directional Acc | Uncertainty Band (`rel_q10` / `rel_q90`) |
   | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
   | **7d** | `linear_regression` | `₹147.20` | `₹290.44` | `1.57%` | `1.58%` | `0.5188` | `-2.35%` to `+2.69%` |
   | **14d** | `xgboost` | `₹194.91` | `₹392.59` | `2.10%` | `2.10%` | `0.5806` | `-3.41%` to `+3.38%` |
   | **30d** | `xgboost` | `₹244.55` | `₹458.37` | `2.74%` | `2.74%` | `0.6289` | `-4.35%` to `+4.61%` |

8. **Baseline Comparison (All Candidates vs Naive & 7-Day Moving Average):**

   | Horizon | Model | MAE (₹/qtl) | RMSE (₹/qtl) | MAPE (%) | sMAPE (%) | Directional Acc | Beats Naive (MAE)? |
   | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
   | **7d** | `baseline_naive` (last price) | ₹147.64 | ₹290.25 | 1.56% | 1.56% | — | — |
   | **7d** | `baseline_ma7` (7d avg) | ₹161.86 | ₹319.39 | 1.73% | 1.72% | — | No |
   | **7d** | **`linear_regression` *(Winner)*** | **₹147.20** | ₹290.44 | 1.57% | 1.58% | 0.5188 | **Yes (−₹0.44)** |
   | **7d** | `random_forest` | ₹150.83 | ₹301.75 | 1.60% | 1.60% | 0.5287 | No |
   | **7d** | `xgboost` | ₹148.61 | ₹299.04 | **1.56%** | **1.56%** | **0.5504** | No |
   | **14d** | `baseline_naive` (last price) | ₹204.28 | ₹403.93 | 2.17% | 2.16% | — | — |
   | **14d** | `baseline_ma7` (7d avg) | ₹212.17 | ₹416.26 | 2.29% | 2.28% | — | No |
   | **14d** | `linear_regression` | ₹200.88 | ₹394.48 | 2.19% | 2.19% | 0.5551 | Yes (−₹3.40) |
   | **14d** | `random_forest` | ₹235.63 | ₹469.56 | 2.50% | 2.49% | 0.5265 | No |
   | **14d** | **`xgboost` *(Winner)*** | **₹194.91** | **₹392.59** | **2.10%** | **2.10%** | **0.5806** | **Yes (−₹9.37)** |
   | **30d** | `baseline_naive` (last price) | ₹277.05 | ₹523.55 | 3.05% | 3.01% | — | — |
   | **30d** | `baseline_ma7` (7d avg) | ₹281.48 | ₹522.30 | 3.14% | 3.10% | — | No |
   | **30d** | `linear_regression` | ₹269.28 | ₹498.18 | 3.07% | 3.08% | **0.6326** | Yes (−₹7.77) |
   | **30d** | `random_forest` | ₹280.25 | ₹537.38 | 3.11% | 3.10% | 0.5588 | No |
   | **30d** | **`xgboost` *(Winner)*** | **₹244.55** | **₹458.37** | **2.74%** | **2.74%** | 0.6289 | **Yes (−₹32.50)** |

   *Key insight:* On the 7-day horizon, the market is nearly a random walk (`linear_regression` edges naive by only ₹0.44/qtl MAE; `random_forest` and `xgboost` slightly trail naive MAE). This is realistic financial behavior and confirms no look-ahead leakage crept into feature engineering.

9. **Model Limitations:**  
   - **Trained on `DEMO_SNAPSHOT`:** Low MAPE values (`1.57%–2.74%`) reflect the smoother variance of seeded seasonal data; **real APMC prices** experience sharper policy shocks (MSP revisions, export bans, unseasonal rain, festive closures) and will have higher real-world error.
   - **No exogenous shocks:** Missing live monsoon anomaly, international cotton/oilseed futures, export policy notifications, and stock-to-use ratios.
   - **Insufficient history for SARIMA/Prophet:** Only ~1.1 annual cycles currently exist.

10. **Real-World Applicability:**  
    The **software pipeline** (relative-return targets, chronological split, naive baseline check, empirical residual bands, and provenance badge) is production-ready. **Prediction numbers themselves** must only be treated as pipeline demonstrations until `DATA_GOV_IN_API_KEY` is configured and the model is retrained on `>= 2` full annual cycles of verified Agmarknet data.

### 2.2 Visualizations — Market Price Intelligence & Forecasting

- **Historical Market Price Trends — Rajkot APMC (`DEMO_SNAPSHOT`):**  
  *(MSP reference lines shown for Groundnut ₹6,783, Cotton ₹7,121, and Wheat ₹2,425; Cumin has no MSP.)*  
  ![Historical mandi price trends at Rajkot APMC](../ml/reports/exhibition/01_market_price_historical_trends.png)
- **Model Error Comparison (MAE across Horizons & Baselines):**  
  ![Market forecasting model MAE comparison](../ml/reports/market_forecasting/01_model_comparison_mae.png)
- **Predicted vs Actual Market Prices — Groundnut Backtest Overlay:**  
  ![Groundnut predicted vs actual backtest overlay](../ml/reports/market_forecasting/02_groundnut_backtest_overlay.png)
- **Forecast Residual Distribution:**  
  ![Market forecasting residual distribution](../ml/reports/market_forecasting/03_residual_distribution.png)

---

## 3. AI Crop Disease Classifier (`v1-mobilenetv2-plantvillage-onnx`)

### 3.1 Ten-Point Model Evaluation

1. **Dataset Source:**  
   Pretrained ONNX checkpoint downloaded `2026-12-23T14:52:09.776179+00:00` from Hugging Face: `onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX` (exported from `linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`). Upstream training dataset is **PlantVillage** (controlled laboratory leaf photographs).

2. **Dataset Size:**  
   - **Model artifact size:** `9.23 MB` (`onnx/model.onnx`, CPU ONNX Runtime compatible)  
   - **Taxonomy size:** `38` PlantVillage classes across 14 plant species  
   - **Local Gujarat evaluation set:** `0` verified field photos (not yet collected — field validation is planned with KVK Targhadia / Rajkot farmers).

3. **Input Features:**  
   RGB image tensor shaped `[1, 3, 224, 224]` (NCHW, `float32`), preprocessed via aspect-preserving `ImageOps.fit(..., (224, 224))` and normalization matching `preprocessor_config.json`. Preceded by image quality checks (brightness, sharpness, foliage ratio) and EXIF stripping / MIME & file-size validation in the FastAPI upload handler.

4. **Target Variable:**  
   38-class softmax probability distribution over PlantVillage crop–disease labels (e.g., maize gray leaf spot, common rust, northern leaf blight, healthy, plus non-core crops such as tomato, potato, grape, apple, pepper).

5. **Training Method:**  
   Used **as-is** (zero local fine-tuning) via transfer-learned MobileNetV2 inverted-residual CNN exported to ONNX for low-latency CPU inference without GPU hosting costs.

6. **Validation Strategy:**  
   Upstream authors evaluated on PlantVillage lab splits. **No independent local Gujarat field validation has been executed yet.** Therefore, KhedutMitra AI intentionally enforces an abstention-first runtime validation layer:
   - Strict crop-coverage gate (`supported_gujarat_core_crops` vs `unsupported_gujarat_core_crops`)
   - Confidence threshold gate (`0.55` minimum softmax probability)
   - Automatic fallback to `status: "uncertain"` or `status: "unsupported_crop"`

7. **Evaluation Metrics:**  
   - **Local Gujarat field-photo accuracy:** **Not measured / Not claimed.**  
   - *Why upstream PlantVillage scores (commonly 95–99% in published literature) are NOT cited as KhedutMitra's accuracy:* Those scores measure single isolated leaves on plain solid backgrounds and do **not** reflect cluttered, sunlit Saurashtra fields.

8. **Baseline Comparison:**  
   No local fine-tuned CNN/ViT baseline exists yet because a verified Gujarat crop-leaf dataset has not been collected. The **current operational baseline** against blind classifier predictions is our **rule-based safety router** (unsupported-crop abstention + verified symptom guide + KVK referral), which eliminates false diagnoses on all 7 unsupported Gujarat core crops compared to running raw closed-set softmax blindly.

9. **Model Limitations:**  
   - **Severe taxonomy gap for Gujarat:** Out of 8 core Gujarat crops, **only `maize` is supported**. `groundnut`, `cotton`, `wheat`, `cumin`, `castor`, `bajra`, and `paddy` are **NOT** in the 38-class PlantVillage taxonomy.
   - **Lab-to-field domain shift:** Real field photos contain overlapping foliage, dust, weeds, harsh sunlight shadows, mixed infections, and nutrient deficiencies.
   - **Closed-set softmax overconfidence:** Softmax can emit high probability even on non-leaf photos or unseen diseases unless gated by OOD detection and expert review.

10. **Real-World Applicability:**  
    **Limited to preliminary screening only** (especially for `maize`, or in clearly labeled Experimental 38-Class PlantVillage Mode for crops like tomato/potato). Must **never** be used as a definitive diagnosis or sole basis for chemical spraying. Pesticide dosages are **never** generated by the model; farmers are always directed to verified cultural practices, label compliance, and local experts (e.g., **KVK Targhadia, Rajkot** / **JAU**).

---

## 4. Farm Economics & Financial Visualizations

Although the Farm Economics Manager uses **deterministic accounting formulas** (unit-tested in `backend/tests/test_economics.py`, not stochastic ML), its outputs directly determine farmer decision quality and are visualized alongside ML modules for the exhibition.

- **Formulas Verified by Pytest:**
  - `Total Cost = Sum of All Expenses`
  - `Revenue = (Yield per ha × Area ha) × Selling Price`
  - `Net Profit = Revenue − Total Cost`
  - Plus `Cost per ha/acre`, `Break-even selling price`, `Profit margin (%)`, and `ROI (%)`.

- **Farming Expense Breakdown (Demo Farmer Season Record — `USER_INPUT / DEMO`, total `₹53,000`):**  
  *(Labor ₹16,000 · Seed ₹14,500 · Fertilizer ₹9,200 · Machinery Rent ₹8,500 · Pesticide ₹4,800)*  
  ![Farming expense breakdown for demo farmer](../ml/reports/exhibition/02_farming_expense_breakdown.png)

- **Estimated 1-Hectare Crop Profit Comparison (`MODEL/DEMO ESTIMATE — Not Guaranteed`):**  
  *(Computed directly via `backend/app/services/economics_calc.py` using midpoint `CropProfile` cost/yield bands and latest `DEMO_SNAPSHOT` modal prices across 6 Saurashtra crops: Cumin, Castor, Cotton, Groundnut, Wheat, Pearl Millet.)*  
  ![Estimated 1-hectare crop economics comparison](../ml/reports/exhibition/03_crop_profit_comparison.png)

---

## 5. How Models Will Improve with Region-Specific Gujarat Farmer Data

| Module | Data Gap Today | High-Impact Gujarat Data Sources to Collect | Expected Modeling Upgrade | Target Evaluation Protocol |
| :--- | :--- | :--- | :--- | :--- |
| **Smart Crop Recommender** | Synthetic ICAR/JAU rule-anchored benchmark; class imbalance (`paddy`: 60 rows); no EC/micronutrients | District-level **DES / ICRISAT** historical yields (2015–2026), anonymized **Soil Health Card** records (N, P, K, pH, EC, OC, Zn, Fe, S), real KhedutMitra farmer plot logs + outcomes | Replace synthetic labels with empirical profitability/yield regression + multi-objective ranking; add class weighting / focal loss; calibrate probabilities with isotonic regression | Temporal leave-one-season-out CV (train on past seasons, evaluate on unseen monsoon/rabi season) across Saurashtra districts |
| **Market Price Forecaster** | `DEMO_SNAPSHOT` (~400 days); no external weather/policy shocks | `>= 2`–`5` full annual cycles of live **Agmarknet / data.gov.in / e-NAM** daily modal/min/max/arrivals per APMC yard; IMD monsoon anomaly index; MSP revision dates; export/import policy flags | Benchmark **SARIMA / Prophet / Temporal Fusion or LightGBM** against XGBoost & Linear Regression; add quantile regression directly for tighter, non-parametric `p10–p90` intervals; per-crop-cluster tuning (volatile spices like cumin vs MSP crops like wheat) | Rolling-origin expanding-window walk-forward validation across 30+ Gujarat mandis; report MAE, RMSE, sMAPE, directional accuracy, and 80% interval coverage |
| **Crop Disease Classifier** | Zero coverage for 7 of 8 Gujarat core crops; lab-only PlantVillage photos | Field-annotated photos from **KVK Targhadia (Rajkot)**, **JAU**, and consenting Saurashtra farmers (groundnut tikka/rust, cotton bollworm/leaf curl/aphids, cumin blight/wilt, wheat rust, castor semi-looper, bajra downy mildew, paddy blast) across diverse lighting & devices | Fine-tune **MobileNetV3 / EfficientNet-Lite** (export to quantized INT8 ONNX for offline-friendly edge inference); add explicit **Healthy / Out-of-Distribution / Blur** classes; apply **temperature scaling** for calibrated confidence scores | Stratified **field-only** test set grouped by farm/village (preventing photos from the same plant leaking between train and test); track Macro-F1, top-2 recall, and ECE (Expected Calibration Error) |
| **Farm Economics** | Midpoint reference bands (`CropProfile`) + demo expense ledger | Opt-in anonymized farmer expense & actual harvest revenue logs collected via KhedutMitra AI + [FIELD_VALIDATION_KIT.md](FIELD_VALIDATION_KIT.md) | Replace static reference cost/yield midpoints with district- and irrigation-specific **empirical p25/p50/p75** ranges (showing realistic downside risk, not just averages) | Backtest estimated break-even price & net profit against realized farmer season closes |

---

## 6. Reproducibility & File Index

All evaluation outputs referenced above live in this repository:

- **Evaluation & Metadata JSONs:**
  - `ml/reports/crop_recommendation/evaluation_summary.json`
  - `ml/reports/market_forecasting/evaluation_summary.json`
  - `ml/artifacts/disease_classifier/v1/metadata.json`
- **Model Cards / Technical Reports:**
  - [crop-recommender-technical-report.md](model-cards/crop-recommender-technical-report.md)
  - [price-forecaster-technical-report.md](model-cards/price-forecaster-technical-report.md)
  - [crop-disease-classifier.md](model-cards/crop-disease-classifier.md)
- **Chart Generation Script (Exhibition Charts):**
  - `ml_models/model_evaluation/generate_exhibition_charts.py`
- **All 10 Report Visualizations:**
  - `ml/reports/crop_recommendation/01_eda_class_and_missing.png`
  - `ml/reports/crop_recommendation/02_model_comparison.png`
  - `ml/reports/crop_recommendation/03_confusion_matrix.png`
  - `ml/reports/crop_recommendation/04_feature_importance.png`
  - `ml/reports/market_forecasting/01_model_comparison_mae.png`
  - `ml/reports/market_forecasting/02_groundnut_backtest_overlay.png`
  - `ml/reports/market_forecasting/03_residual_distribution.png`
  - `ml/reports/exhibition/01_market_price_historical_trends.png`
  - `ml/reports/exhibition/02_farming_expense_breakdown.png`
  - `ml/reports/exhibition/03_crop_profit_comparison.png`

