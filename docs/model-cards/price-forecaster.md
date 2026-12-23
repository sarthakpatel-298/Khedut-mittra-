# Technical Report — Market Price Forecasting (`v2-chronological-multi-model`)

**Project:** KhedutMitra AI (LJ Innovation Village 2027)  
**Trained At:** 2026-12-23T14:44:34.578618+00:00  
**Training Data Sources:** `DEMO_SNAPSHOT`  
**Validation Strategy:** Chronological 80/20 time-ordered holdout (zero future leakage)

> **Honesty & Risk Notice:** Predictions are statistical estimates with `p10–p90` residual intervals — **never guaranteed prices**. When `data_sources` includes `DEMO_SNAPSHOT`, metrics only validate the leakage-free forecasting pipeline.

## Algorithm Comparison (Holdout Set)

| Horizon | Model | MAE (₹/qtl) | RMSE (₹/qtl) | MAPE (%) | sMAPE (%) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 7d | `baseline_naive` | ₹147.64 | ₹290.25 | 1.56% | 1.56% |
| 7d | `baseline_ma7` | ₹161.86 | ₹319.39 | 1.73% | 1.72% |
| 7d | `linear_regression` **(Winner)** | ₹147.2 | ₹290.44 | 1.57% | 1.58% |
| 7d | `random_forest` | ₹150.83 | ₹301.75 | 1.6% | 1.6% |
| 7d | `xgboost` | ₹148.61 | ₹299.04 | 1.56% | 1.56% |
| 14d | `baseline_naive` | ₹204.28 | ₹403.93 | 2.17% | 2.16% |
| 14d | `baseline_ma7` | ₹212.17 | ₹416.26 | 2.29% | 2.28% |
| 14d | `linear_regression` | ₹200.88 | ₹394.48 | 2.19% | 2.19% |
| 14d | `random_forest` | ₹235.63 | ₹469.56 | 2.5% | 2.49% |
| 14d | `xgboost` **(Winner)** | ₹194.91 | ₹392.59 | 2.1% | 2.1% |
| 30d | `baseline_naive` | ₹277.05 | ₹523.55 | 3.05% | 3.01% |
| 30d | `baseline_ma7` | ₹281.48 | ₹522.3 | 3.14% | 3.1% |
| 30d | `linear_regression` | ₹269.28 | ₹498.18 | 3.07% | 3.08% |
| 30d | `random_forest` | ₹280.25 | ₹537.38 | 3.11% | 3.1% |
| 30d | `xgboost` **(Winner)** | ₹244.55 | ₹458.37 | 2.74% | 2.74% |

## Why Pooled Lag-Feature Models Now (and When to Add SARIMA)
- With ~400 days (~1.1 annual cycles), seasonal ARIMA/SARIMA lacks sufficient repeated seasonal cycles (`>= 2 years`).
- Pooled lag/rolling/cyclical regression across mandis lets **Linear Regression**, **Random Forest**, and **XGBoost** share seasonal dynamics cleanly while preventing future leakage.

## Generated Charts (`ml/reports/market_forecasting/`)
- `01_model_comparison_mae.png`
- `02_groundnut_backtest_overlay.png`
- `03_residual_distribution.png`
