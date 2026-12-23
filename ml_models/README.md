# ML Models Workspace (`ml_models/`)

Organized workspace for KhedutMitra AI's machine learning & computer vision modules, cleanly isolated from the React frontend and FastAPI route handlers.

| Directory | Purpose | Current Executable Pipeline |
| :--- | :--- | :--- |
| `crop_recommendation/` | Hybrid agronomic filter + Scikit-learn/XGBoost suitability ranker | `ml/src/crop_recommender/train.py` |
| `market_forecasting/` | Chronological time-series price forecasting (`7d`, `14d`, `30d`) | `ml/src/price_forecaster/train.py` |
| `crop_disease_detection/` | Pretrained vision model (ONNX/PyTorch) fine-tuning, calibration & export | Adapter in `backend/app/ml_adapters/disease_adapter.py` |
| `model_training/` | Shared training runners, hyperparameter configs, reproducibility scripts | `ml/src/run_all.py` |
| `model_evaluation/` | Holdout CV, walk-forward backtests, confusion matrices & model cards | `ml/reports/` & `docs/model-cards/` |

## Rule
Only lightweight inference artifacts (`model.joblib`, `model.onnx`, `metadata.json`) are loaded by `backend/app/ml_adapters/`. Heavy training libraries (`torch`, `shap`, `jupyter`) stay outside backend runtime dependencies.

