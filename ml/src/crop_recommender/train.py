from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, top_k_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS_DIR = ROOT / "ml" / "artifacts" / "crop_recommender" / "v1"
REPORTS_DIR = ROOT / "ml" / "reports"
MODEL_CARDS_DIR = ROOT / "docs" / "model-cards"

# Add backend to path to reuse canonical Saurashtra agronomic rules (single source of truth)
sys.path.insert(0, str(ROOT / "backend"))
from app.db.seed_data import CROPS, DISTRICTS  # noqa: E402

SOILS = ["medium_black", "deep_black", "sandy_loam", "clay_loam", "alluvial", "saline", "red"]
SEASONS = ["kharif", "rabi", "zaid"]
WATER_TIERS = ["low", "medium", "high"]
WATER_ORD = {"low": 0, "medium": 1, "high": 2}


def build_agronomic_dataset(n_samples: int = 3200, seed: int = 2027) -> pd.DataFrame:
    """
    Generate a transparent, rule-anchored Saurashtra agronomic training dataset.
    IMPORTANT: This is NOT an empirical field survey. It encodes JAU/ICAR-style
    suitability bands (soil, season, water, rainfall, cost-per-ha, temp) with
    controlled variability to train an interpretable probabilistic ranker alongside
    hard agronomic filters.
    """
    rng = np.random.default_rng(seed)
    rows = []

    for _ in range(n_samples):
        dist = DISTRICTS[int(rng.integers(0, len(DISTRICTS)))]
        soil = str(rng.choice(SOILS))
        season = str(rng.choice(SEASONS, p=[0.48, 0.36, 0.16]))
        water = str(rng.choice(WATER_TIERS, p=[0.30, 0.50, 0.20]))
        rainfall_mm = float(np.clip(rng.normal(dist["avg_rainfall_mm"], 120), 220, 1250))
        budget_per_ha = float(np.clip(rng.normal(38000, 14000), 14000, 75000))
        temp_avg = (
            float(np.clip(rng.normal(29.5, 2.2), 23, 36))
            if season == "kharif"
            else (
                float(np.clip(rng.normal(20.5, 2.4), 14, 27))
                if season == "rabi"
                else float(np.clip(rng.normal(31.5, 2.3), 25, 38))
            )
        )

        # Score each crop honestly based on agronomic fit + realistic noise
        scores = []
        for c in CROPS:
            p = c["profile"]
            s = 0.0
            s += 3.0 if season in c["primary_seasons"] else -5.0
            s += 2.2 if soil in p["suitable_soils"] else -1.5
            need_w = WATER_ORD[p["water_tier"]]
            avail_w = WATER_ORD[water]
            if avail_w >= need_w:
                s += 1.8 if avail_w == need_w else 1.1
            else:
                s -= 2.8 * (need_w - avail_w)
            if p["water_need_mm_min"] - 100 <= rainfall_mm <= p["water_need_mm_max"] + 250:
                s += 0.8
            elif avail_w < 2 and rainfall_mm < p["water_need_mm_min"] - 120:
                s -= 1.2
            avg_cost = 0.5 * (p["est_cost_per_ha_low"] + p["est_cost_per_ha_high"])
            if budget_per_ha >= p["est_cost_per_ha_low"]:
                s += 1.2 if budget_per_ha >= avg_cost else 0.6
            else:
                s -= 2.0
            if p["temp_min_c"] <= temp_avg <= p["temp_max_c"]:
                s += 0.8
            else:
                s -= 0.9
            s += float(rng.normal(0, 0.75))
            scores.append(s)

        best_idx = int(np.argmax(scores))
        rows.append(
            {
                "district_slug": dist["slug"],
                "soil_type": soil,
                "season": season,
                "water_tier": water,
                "avg_rainfall_mm": round(rainfall_mm, 1),
                "budget_per_ha": round(budget_per_ha, 0),
                "temp_avg_c": round(temp_avg, 1),
                "label": CROPS[best_idx]["slug"],
            }
        )

    return pd.DataFrame(rows)


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_CARDS_DIR.mkdir(parents=True, exist_ok=True)

    df = build_agronomic_dataset()
    cat_cols = ["district_slug", "soil_type", "season", "water_tier"]
    num_cols = ["avg_rainfall_mm", "budget_per_ha", "temp_avg_c"]
    feature_cols = cat_cols + num_cols

    classes = sorted(df["label"].unique().tolist())
    label_to_idx = {c: i for i, c in enumerate(classes)}
    X = df[feature_cols]
    y = df["label"].map(label_to_idx).to_numpy()

    data_bytes = df.to_csv(index=False).encode("utf-8")
    dataset_sha256 = hashlib.sha256(data_bytes).hexdigest()[:16]

    pre = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("num", StandardScaler(), num_cols),
        ]
    )

    candidates = {
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=14, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
        "xgboost": XGBClassifier(
            n_estimators=180,
            max_depth=5,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="mlogloss",
            random_state=42,
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results = {}
    best_name = None
    best_f1 = -1.0

    for name, est in candidates.items():
        pipe = Pipeline([("pre", pre), ("clf", est)])
        proba = cross_val_predict(pipe, X, y, cv=cv, method="predict_proba")
        preds = np.argmax(proba, axis=1)
        acc = float(accuracy_score(y, preds))
        macro_f1 = float(f1_score(y, preds, average="macro"))
        top3 = float(top_k_accuracy_score(y, proba, k=min(3, len(classes)), labels=list(range(len(classes)))))
        results[name] = {
            "accuracy": round(acc, 4),
            "macro_f1": round(macro_f1, 4),
            "top3_hit_rate": round(top3, 4),
        }
        if macro_f1 > best_f1:
            best_f1 = macro_f1
            best_name = name

    assert best_name is not None
    winning_pipe = Pipeline([("pre", pre), ("clf", candidates[best_name])])
    winning_pipe.fit(X, y)

    joblib.dump(winning_pipe, ARTIFACTS_DIR / "model.joblib")
    metadata = {
        "model_name": "crop_recommender",
        "model_version": f"v1-{best_name}",
        "selected_algorithm": best_name,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": "saurashtra_agronomic_rule_anchored_synthetic_v1",
        "dataset_is_synthetic": True,
        "dataset_rows": int(len(df)),
        "dataset_sha256_prefix": dataset_sha256,
        "class_labels": classes,
        "feature_columns": feature_cols,
        "cv_strategy": "5-fold StratifiedKFold",
        "metrics": results[best_name],
        "candidate_comparison": results,
        "limitations": (
            "Trained on a synthetic rule-anchored agronomic benchmark derived from "
            "Saurashtra crop suitability ranges, NOT empirical farmer field surveys. "
            "Always paired with hard deterministic agronomic constraint filtering and "
            "local KVK/soil-testing advice."
        ),
    }
    (ARTIFACTS_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (REPORTS_DIR / "crop_recommender_eval.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    # Write honest Model Card
    card_md = f"""# Model Card — Smart Crop Recommender (`{metadata['model_version']}`)

- **Trained At:** {metadata['trained_at']}
- **Algorithm Selected:** `{best_name}`
- **Dataset:** `{metadata['dataset_name']}` ({metadata['dataset_rows']} rows, **synthetic rule-anchored**)
- **Validation:** {metadata['cv_strategy']}

## Cross-Validation Comparison

| Algorithm | Accuracy | Macro-F1 | Top-3 Hit Rate |
| :--- | :---: | :---: | :---: |
""" + "\n".join(
        f"| `{k}` | {v['accuracy']:.4f} | {v['macro_f1']:.4f} | {v['top3_hit_rate']:.4f} |"
        for k, v in results.items()
    ) + """

## Limitations & Responsible Use
- Synthetic rule-anchored benchmark encodes published Saurashtra soil/season/water/budget ranges; it is **not** a substitute for soil testing or real multi-year yield trials.
- Future upgrade path: retrain on district-level DES/ICRISAT historical yield + IMD rainfall records once curated.
"""
    (MODEL_CARDS_DIR / "crop-recommender.md").write_text(card_md, encoding="utf-8")
    print(json.dumps({"status": "ok", "winner": best_name, "metrics": results[best_name]}))


if __name__ == "__main__":
    main()

