# Model Evaluation Module

Centralizes validation protocols, baseline comparisons, error metrics, calibration checks, and model cards.

- Crop Recommendation: 5-fold `StratifiedKFold` (Accuracy, Macro-F1, Top-3 Hit Rate)
- Market Forecasting: Chronological 80/20 time-ordered holdout (MAE, RMSE, sMAPE, Directional Accuracy vs Naive & MA-7 baselines)
- Crop Disease Detection: Stratified holdout + separate field-photo stress test (Top-1/Top-3 Accuracy, Macro-F1, Confusion Matrix, ECE)
- Generated JSON reports: `ml/reports/`
- Published Model Cards: `docs/model-cards/`

