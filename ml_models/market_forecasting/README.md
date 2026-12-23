# Market Forecasting Module

Owns lag/rolling/seasonal feature engineering and direct multi-horizon (`7d`, `14d`, `30d`) price forecasting with strict chronological holdout splits and `p10–p90` residual uncertainty bounds.

- Active training script: `ml/src/price_forecaster/train.py`
- Exported artifact: `ml/artifacts/price_forecaster/v1/`
- Model card: `docs/model-cards/price-forecaster.md`
- Backend inference adapter: `backend/app/ml_adapters/price_adapter.py`

