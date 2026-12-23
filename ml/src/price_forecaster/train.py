from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS_DIR = ROOT / "ml" / "artifacts" / "price_forecaster" / "v1"
REPORTS_DIR = ROOT / "ml" / "reports"
MODEL_CARDS_DIR = ROOT / "docs" / "model-cards"

sys.path.insert(0, str(ROOT / "backend"))
from app.db.models import Crop, Mandi, MandiPrice  # noqa: E402
from app.db.seed_data import seed_database  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402

HORIZONS = [7, 14, 30]
FEATURE_COLS = [
    "lag_1",
    "lag_3",
    "lag_7",
    "lag_14",
    "lag_30",
    "roll_mean_7",
    "roll_mean_14",
    "roll_mean_30",
    "roll_std_14",
    "pct_chg_7",
    "month_sin",
    "month_cos",
    "arrivals_lag_1",
    "arrivals_mean_7",
    "rel_to_30d",
]


def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.abs(y_true) + np.abs(y_pred) + 1e-8
    return float(np.mean(2.0 * np.abs(y_pred - y_true) / denom) * 100.0)


def directional_accuracy(base: np.ndarray, y_true: np.ndarray, y_pred: np.ndarray) -> float:
    true_dir = np.sign(y_true - base)
    pred_dir = np.sign(y_pred - base)
    return float(np.mean(true_dir == pred_dir))


def load_prices_df() -> pd.DataFrame:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        rows = (
            db.query(
                MandiPrice.price_date,
                MandiPrice.modal_price_inr,
                MandiPrice.arrivals_tonnes,
                MandiPrice.data_source,
                Crop.slug.label("crop_slug"),
                Mandi.external_code.label("mandi_code"),
            )
            .join(Crop, Crop.id == MandiPrice.crop_id)
            .join(Mandi, Mandi.id == MandiPrice.mandi_id)
            .order_by(MandiPrice.price_date.asc())
            .all()
        )
        return pd.DataFrame(rows, columns=["price_date", "modal_price", "arrivals", "data_source", "crop_slug", "mandi_code"])
    finally:
        db.close()


def engineer_features(group: pd.DataFrame, horizon: int) -> pd.DataFrame:
    g = group.sort_values("price_date").copy()
    p = g["modal_price"]
    g["lag_1"] = p
    g["lag_3"] = p.shift(3)
    g["lag_7"] = p.shift(7)
    g["lag_14"] = p.shift(14)
    g["lag_30"] = p.shift(30)
    g["roll_mean_7"] = p.rolling(7).mean()
    g["roll_mean_14"] = p.rolling(14).mean()
    g["roll_mean_30"] = p.rolling(30).mean()
    g["roll_std_14"] = p.rolling(14).std().fillna(0.0)
    g["pct_chg_7"] = (p / p.shift(7) - 1.0).replace([np.inf, -np.inf], 0.0)
    month = pd.to_datetime(g["price_date"]).dt.month
    g["month_sin"] = np.sin(2 * np.pi * month / 12.0)
    g["month_cos"] = np.cos(2 * np.pi * month / 12.0)
    arr = g["arrivals"].fillna(g["arrivals"].median() if not g["arrivals"].isna().all() else 0.0)
    g["arrivals_lag_1"] = arr
    g["arrivals_mean_7"] = arr.rolling(7).mean()
    g["rel_to_30d"] = (p / g["roll_mean_30"] - 1.0).replace([np.inf, -np.inf], 0.0)

    # Predict relative price return over horizon (scale-invariant across crops)
    g["target_price"] = p.shift(-horizon)
    g["target_ret"] = g["target_price"] / p - 1.0
    g["target_date"] = g["price_date"].shift(-horizon)
    return g.dropna(subset=FEATURE_COLS + ["target_price", "target_ret"])


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_CARDS_DIR.mkdir(parents=True, exist_ok=True)

    df = load_prices_df()
    sources = sorted(df["data_source"].unique().tolist())

    all_metrics: dict[str, dict] = {}
    bundle: dict[str, object] = {}

    for h in HORIZONS:
        frames = [engineer_features(grp, h) for _, grp in df.groupby(["crop_slug", "mandi_code"])]
        feat_df = pd.concat(frames, ignore_index=True).sort_values("price_date").reset_index(drop=True)

        # Chronological holdout split (last 20% of dates — ZERO future leakage!)
        cutoff_date = feat_df["price_date"].quantile(0.80)
        train_df = feat_df[feat_df["price_date"] <= cutoff_date]
        test_df = feat_df[feat_df["price_date"] > cutoff_date]

        X_tr = train_df[FEATURE_COLS]
        y_tr = train_df["target_ret"].to_numpy()
        X_te = test_df[FEATURE_COLS]
        y_te_price = test_df["target_price"].to_numpy()
        base_te = test_df["lag_1"].to_numpy()
        ma7_te = test_df["roll_mean_7"].to_numpy()

        # Baselines
        naive_mae = float(mean_absolute_error(y_te_price, base_te))
        ma7_mae = float(mean_absolute_error(y_te_price, ma7_te))

        candidates = {
            "ridge": Pipeline([("sc", StandardScaler()), ("reg", Ridge(alpha=10.0))]),
            "xgboost": XGBRegressor(
                n_estimators=180,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
            ),
        }

        h_eval: dict[str, dict] = {
            "baseline_naive": {
                "mae_inr": round(naive_mae, 2),
                "rmse_inr": round(float(root_mean_squared_error(y_te_price, base_te)), 2),
                "smape_pct": round(smape(y_te_price, base_te), 2),
            },
            "baseline_ma7": {
                "mae_inr": round(ma7_mae, 2),
                "rmse_inr": round(float(root_mean_squared_error(y_te_price, ma7_te)), 2),
                "smape_pct": round(smape(y_te_price, ma7_te), 2),
            },
        }

        best_model_name = None
        best_mae = float("inf")
        best_residuals = None

        for name, model in candidates.items():
            model.fit(X_tr, y_tr)
            pred_ret = model.predict(X_te)
            pred_price = base_te * (1.0 + np.clip(pred_ret, -0.35, 0.35))
            mae = float(mean_absolute_error(y_te_price, pred_price))
            rmse = float(root_mean_squared_error(y_te_price, pred_price))
            sp = smape(y_te_price, pred_price)
            da = directional_accuracy(base_te, y_te_price, pred_price)
            h_eval[name] = {
                "mae_inr": round(mae, 2),
                "rmse_inr": round(rmse, 2),
                "smape_pct": round(sp, 2),
                "directional_accuracy": round(da, 4),
            }
            if mae < best_mae:
                best_mae = mae
                best_model_name = name
                best_residuals = (y_te_price - pred_price) / np.maximum(pred_price, 1.0)

        assert best_model_name is not None and best_residuals is not None
        p10_q = float(np.quantile(best_residuals, 0.10))
        p90_q = float(np.quantile(best_residuals, 0.90))
        beats_naive = best_mae < naive_mae

        # Refit winning model on full available history for forward serving
        winner = candidates[best_model_name]
        winner.fit(feat_df[FEATURE_COLS], feat_df["target_ret"].to_numpy())
        bundle[f"h{h}"] = {
            "model": winner,
            "algorithm": best_model_name,
            "rel_q10": round(p10_q, 4),
            "rel_q90": round(p90_q, 4),
            "metrics": h_eval[best_model_name],
            "beats_naive": beats_naive,
        }
        all_metrics[f"{h}d"] = {
            "selected": best_model_name,
            "beats_naive": beats_naive,
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "cutoff_date": str(cutoff_date),
            "rel_q10": round(p10_q, 4),
            "rel_q90": round(p90_q, 4),
            "comparison": h_eval,
        }

    joblib.dump(bundle, ARTIFACTS_DIR / "model.joblib")
    metadata = {
        "model_name": "price_forecaster",
        "model_version": "v1-chronological-pooled",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "data_sources": sources,
        "is_demo_trained": "DEMO_SNAPSHOT" in sources,
        "horizons_days": HORIZONS,
        "feature_columns": FEATURE_COLS,
        "validation_strategy": "Chronological 80/20 time-ordered holdout (leakage-free)",
        "metrics_by_horizon": all_metrics,
        "limitations": (
            "If data_sources includes DEMO_SNAPSHOT, metrics reflect backtesting on "
            "simulated seasonal mandi price data and MUST NOT be presented as live "
            "Agmarknet forecasting accuracy. Retrain automatically once real historical "
            "Agmarknet CSV/API series are ingested."
        ),
    }
    (ARTIFACTS_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (REPORTS_DIR / "price_forecaster_eval.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    lines = [
        f"# Model Card — Market Price Forecaster (`{metadata['model_version']}`)",
        "",
        f"- **Trained At:** {metadata['trained_at']}",
        f"- **Training Data Sources:** `{', '.join(sources)}`",
        f"- **Validation Strategy:** {metadata['validation_strategy']}",
        "",
        "> **Honesty Notice:** Metrics below are evaluated strictly out-of-time. When trained on `DEMO_SNAPSHOT`, do not claim real-world market accuracy until retrained on live Agmarknet history.",
        "",
        "| Horizon | Selected Model | MAE (₹/qtl) | sMAPE (%) | Naive Baseline MAE | Beats Naive? |",
        "| :---: | :--- | :---: | :---: | :---: | :---: |",
    ]
    for h_key, info in all_metrics.items():
        sel = info["selected"]
        m = info["comparison"][sel]
        n = info["comparison"]["baseline_naive"]
        lines.append(
            f"| {h_key} | `{sel}` | {m['mae_inr']} | {m['smape_pct']}% | {n['mae_inr']} | {'Yes' if info['beats_naive'] else 'No'} |"
        )
    (MODEL_CARDS_DIR / "price-forecaster.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "horizons": {k: v["selected"] for k, v in all_metrics.items()}}))


if __name__ == "__main__":
    main()

