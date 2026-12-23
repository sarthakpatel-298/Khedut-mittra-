# Technical Report — Smart Crop Recommendation (`v2-xgboost`)

**Project:** KhedutMitra AI (LJ Innovation Village 2027)  
**Target Region:** Gujarat, India (Rajkot & Saurashtra)  
**Trained At:** 2026-12-23T14:40:37.468526+00:00  
**Winning Algorithm:** `xgboost`

---

## 1. Public Dataset Audit — Why Generic Kaggle Data Is Insufficient for Gujarat

The widely used public **Crop Recommendation Dataset** (Kaggle, Atharva Ingle — 2,200 rows, N/P/K/temperature/humidity/pH/rainfall) was audited before modeling:

| Aspect | Generic Kaggle Dataset | Gujarat / Saurashtra Reality |
| :--- | :--- | :--- |
| **Core Crops Covered** | Rice, maize, cotton, pulses, fruits | **Missing** groundnut (`મગફળી`), cumin (`જીરું`), castor (`એરંડા`), wheat (`ઘઉં`), bajra (`બાજરી`) |
| **Missing Features** | No soil type, season, water tier, land area, or budget | Critical for semi-arid Saurashtra decisions |
| **Data Provenance** | Augmented/interpolated general Indian averages | Needs localized arid/semi-arid context |

**Decision:** Rather than misapplying a generic dataset, v2 builds a reproducible **4,400-row, 13-feature agronomic benchmark** (`datasets/processed/gujarat_crop_suitability_v2.csv`, SHA-256 prefix `6f9367e68176a80c`) anchored on published **ICAR / Junagadh Agricultural University (JAU)** soil, pH, N-P-K, temperature, humidity, rainfall, season, and cost ranges for the 8 core Gujarat crops — **explicitly documented as synthetic rule-anchored data, NOT empirical field survey data**.

---

## 2. Exploratory Data Analysis & Data Quality

- **Rows:** 4400 | **Columns:** 14 | **Duplicates:** 0
- **Missing Values (before pipeline imputation):** `{"soil_ph": 231, "nitrogen": 270, "phosphorus": 245, "potassium": 273, "humidity_pct": 160}`
- **Class Distribution:** `{"bajra": 1183, "castor": 1237, "cotton": 390, "cumin": 290, "groundnut": 182, "maize": 595, "paddy": 60, "wheat": 463}`

Chart: `ml/reports/crop_recommendation/01_eda_class_and_missing.png`

---

## 3. Leakage-Free Preprocessing & Validation Strategy

1. **Train/Test Split First:** `80%` train (3520 rows) / `20%` untouched holdout test (880 rows) with `stratify=y`.
2. **In-Pipeline Transformers (`ColumnTransformer`):**
   - Categorical (`district_slug`, `soil_type`, `water_availability`, `farming_season`): `SimpleImputer(most_frequent)` → `OneHotEncoder(handle_unknown="ignore")`.
   - Numerical (9 features incl. `soil_ph`, `N`, `P`, `K`, `rainfall_mm`, `temperature_c`, `humidity_pct`, `land_area_ha`, `budget_per_ha_inr`): `SimpleImputer(median)` → `StandardScaler()`.
3. **Model Selection:** 5-fold `StratifiedKFold` CV strictly inside the training split; final comparison reported on the untouched 20% holdout.

---

## 4. Model Comparison (Decision Tree vs Random Forest vs XGBoost)

| Algorithm | CV Acc | CV Macro-F1 | Test Acc | Macro Prec | Macro Recall | Test Macro-F1 | Top-3 Hit Rate |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `decision_tree` | 0.6301 | 0.5921 | 0.6386 | 0.5681 | 0.6217 | 0.5863 | 0.8239 |
| `random_forest` | 0.7278 | 0.6284 | 0.7080 | 0.7047 | 0.6105 | 0.6380 | 0.9795 |
| `xgboost` | 0.7472 | 0.6620 | 0.7489 | 0.7275 | 0.6642 | 0.6868 | 0.9773 |

Charts: `02_model_comparison.png`, `03_confusion_matrix.png`, `04_feature_importance.png`

---

## 5. Per-Class Holdout Report (`xgboost`)

| Crop | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| `bajra` | 0.899 | 0.865 | 0.882 | 237 |
| `castor` | 0.678 | 0.757 | 0.715 | 247 |
| `cotton` | 0.817 | 0.744 | 0.779 | 78 |
| `cumin` | 0.750 | 0.569 | 0.647 | 58 |
| `groundnut` | 0.611 | 0.611 | 0.611 | 36 |
| `maize` | 0.603 | 0.639 | 0.620 | 119 |
| `paddy` | 0.667 | 0.333 | 0.444 | 12 |
| `wheat` | 0.796 | 0.796 | 0.796 | 93 |

---

## 6. Limitations & Next Steps

- This model is trained on a **synthetic agronomic-anchored benchmark**, not multi-year farmer yield surveys. Real-world field accuracy must be validated against district-level **DES / ICRISAT** historical yield data and **Soil Health Card** records.
- In production (`backend/app/api/v1/endpoints/crop_planner.py`), ML probabilities are **always paired with hard Gujarat agronomic constraint filters** and clear advisory warnings when optional soil lab fields are omitted.
