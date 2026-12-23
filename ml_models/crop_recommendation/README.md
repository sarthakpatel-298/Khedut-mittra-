# Crop Recommendation Module

Owns feature engineering, rule-anchored Saurashtra agronomic constraints, and multi-class suitability ranking (`LogisticRegression` vs `RandomForest` vs `XGBoost`).

- Active training script: `ml/src/crop_recommender/train.py`
- Exported artifact: `ml/artifacts/crop_recommender/v1/`
- Model card: `docs/model-cards/crop-recommender.md`
- Backend inference adapter: `backend/app/ml_adapters/crop_adapter.py`

