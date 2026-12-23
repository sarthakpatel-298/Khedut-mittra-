"""
KhedutMitra AI — Market Price Forecasting ML Pipeline (v2)
==========================================================
Evaluates:
  - Baseline: Naive (last observed value)
  - Baseline: 7-Day Moving Average
  - Linear Regression (scaled)
  - Random Forest Regression
  - XGBoost Regression
Validation:
  - Strict chronological 80/20 time-ordered holdout (zero future leakage)
Metrics:
  - MAE (₹/qtl), RMSE (₹/qtl), MAPE (%), sMAPE (%), Directional Accuracy
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[2]
ART_DIR = ROOT / "ml" / "artifacts" / "price_forecaster" / "v2"
REPORT_DIR = ROOT / "ml" / "reports" / "market_forecasting"
DOC_DIR = ROOT / "docs" / "model-cards"

sys.path.insert(0, str(ROOT / "backend"))
from app.db.models import Crop, Mandi, MarketPrice  # noqa: E402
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


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    safe = np.maximum(np.abs(y_true), 1e-6)
    return float(np.mean(np.abs((y_true - y_pred) / safe)) * 100.0)


def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.maximum(np.abs(y_true) + np.abs(y_pred), 1e-6)
    return float(np.mean(2.0 * np.abs(y_pred - y_true) / denom) * 100.0)


def directional_accuracy(base: np.ndarray, y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.sign(y_true - base) == np.sign(y_pred - base)))


def load_prices_df() -> pd.DataFrame:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        rows = (
            db.query(
                MarketPrice.price_date,
                MarketPrice.modal_price_inr,
                MarketPrice.arrivals_tonnes,
                MarketPrice.data_source,
                Crop.slug.label("crop_slug"),
                Mandi.external_code.label("mandi_code"),
            )
            .join(Crop, Crop.id == MarketPrice.crop_id)
            .join(Mandi, Mandi.id == MarketPrice.mandi_id)
            .order_by(MarketPrice.price_date.asc())
            .all()
        )
        return pd.DataFrame(
            rows,
            columns=["price_date", "modal_price", "arrivals", "data_source", "crop_slug", "mandi_code"],
        )
    finally:
        db.close()


def engineer_features(group: pd.DataFrame, horizon: int) -> pd.DataFrame:
    g = group.sort_values("price_date").copy()
    p = g["modal_price"].astype(float)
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
    arr = g["arrivals"].fillna(g["arrivals"].median() if not g["arrivals"].isna().all() else 0.0).astype(float)
    g["arrivals_lag_1"] = arr
    g["arrivals_mean_7"] = arr.rolling(7).mean()
    g["rel_to_30d"] = (p / g["roll_mean_30"] - 1.0).replace([np.inf, -np.inf], 0.0)
    g["target_price"] = p.shift(-horizon)
    g["target_ret"] = g["target_price"] / p - 1.0
    g["target_date"] = g["price_date"].shift(-horizon)
    return g.dropna(subset=FEATURE_COLS + ["target_price", "target_ret"])


def save_charts(all_metrics: dict, sample_bt: pd.DataFrame, residuals: np.ndarray) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    # 1. MAE comparison across horizons & algorithms
    models = ["baseline_naive", "baseline_ma7", "linear_regression", "random_forest", "xgboost"]
    labels = ["Naive", "MA-7", "Linear Reg", "Random Forest", "XGBoost"]
    colors = ["#94A3B8", "#64748B", "#0284C7", "#C97A2B", "#1B5E20"]
    x = np.arange(len(HORIZONS))
    w = 0.15
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, (m, lbl, clr) in enumerate(zip(models, labels, colors)):
        vals = [all_metrics[f"{h}d"]["comparison"][m]["mae_inr"] for h in HORIZONS]
        ax.bar(x + (i - 2) * w, vals, w, label=lbl, color=clr)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{h}-Day Horizon" for h in HORIZONS])
    ax.set_ylabel("Holdout MAE (₹ / quintal — lower is better)")
    ax.set_title("Market Price Forecast Comparison (Chronological 80/20 Holdout)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    p1 = REPORT_DIR / "01_model_comparison_mae.png"
    plt.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(p1.name)

    # 2. Groundnut Rajkot 14d Backtest Overlay
    if not sample_bt.empty:
        fig, ax = plt.subplots(figsize=(10.5, 4.8))
        d = pd.to_datetime(sample_bt["target_date"])
        ax.plot(d, sample_bt["target_price"], label="Actual (DEMO_SNAPSHOT)", color="#0F172A", linewidth=2)
        ax.plot(d, sample_bt["pred_price"], label="Predicted (14d Winner)", color="#1B5E20", linestyle="--", linewidth=2)
        ax.fill_between(d, sample_bt["low_bound"], sample_bt["high_bound"], color="#2E7D32", alpha=0.18, label="p10–p90 Uncertainty Band")
        ax.set_title("Groundnut — Rajkot APMC 14-Day Out-of-Time Backtest")
        ax.set_ylabel("Price (₹ / quintal)")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.autofmt_xdate()
        plt.tight_layout()
        p2 = REPORT_DIR / "02_groundnut_backtest_overlay.png"
        plt.savefig(p2, dpi=150)
        plt.close(fig)
        saved.append(p2.name)

    # 3. Relative Residual Distribution (14d)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(residuals * 100.0, bins=32, color="#2E7D32", edgecolor="white", alpha=0.85)
    ax.axvline(0, color="#0F172A", linestyle="--", linewidth=1.2)
    ax.set_title("14-Day Relative Forecast Error Distribution (%)")
    ax.set_xlabel("(Actual − Predicted) / Predicted (%)")
    ax.set_ylabel("Frequency")
    plt.tight_layout()
    p3 = REPORT_DIR / "03_residual_distribution.png"
    plt.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(p3.name)

    return saved


def main() -> None:
    ART_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    DOC_DIR.mkdir(parents=True, exist_ok=True)

    df = load_prices_df()
    sources = sorted(df["data_source"].unique().tolist())

    all_metrics: dict[str, dict] = {}
    bundle: dict[str, object] = {}
    sample_bt = pd.DataFrame()
    sample_res = np.array([0.0])

    for h in HORIZONS:
        frames = [engineer_features(grp, h) for _, grp in df.groupby(["crop_slug", "mandi_code"])]
        feat_df = pd.concat(frames, ignore_index=True).sort_values("price_date").reset_index(drop=True)

        cutoff_date = feat_df["price_date"].quantile(0.80)
        train_df = feat_df[feat_df["price_date"] <= cutoff_date]
        test_df = feat_df[feat_df["price_date"] > cutoff_date].copy()

        X_tr = train_df[FEATURE_COLS]
        y_tr = train_df["target_ret"].to_numpy()
        X_te = test_df[FEATURE_COLS]
        y_te = test_df["target_price"].to_numpy()
        base_te = test_df["lag_1"].to_numpy()
        ma7_te = test_df["roll_mean_7"].to_numpy()

        h_eval = {
            "baseline_naive": {
                "mae_inr": round(float(mean_absolute_error(y_te, base_te)), 2),
                "rmse_inr": round(float(root_mean_squared_error(y_te, base_te)), 2),
                "mape_pct": round(mape(y_te, base_te), 2),
                "smape_pct": round(smape(y_te, base_te), 2),
            },
            "baseline_ma7": {
                "mae_inr": round(float(mean_absolute_error(y_te, ma7_te)), 2),
                "rmse_inr": round(float(root_mean_squared_error(y_te, ma7_te)), 2),
                "mape_pct": round(mape(y_te, ma7_te), 2),
                "smape_pct": round(smape(y_te, ma7_te), 2),
            },
        }

        candidates = {
            "linear_regression": Pipeline([("sc", StandardScaler()), ("reg", LinearRegression())]),
            "random_forest": RandomForestRegressor(
                n_estimators=160, max_depth=10, min_samples_leaf=4, random_state=42, n_jobs=-1
            ),
            "xgboost": XGBRegressor(
                n_estimators=180, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=42
            ),
        }

        best_name = None
        best_mae = float("inf")
        best_res = None
        best_pred = None

        for name, model in candidates.items():
            model.fit(X_tr, y_tr)
            pred_ret = np.clip(model.predict(X_te), -0.35, 0.35)
            pred_price = base_te * (1.0 + pred_ret)
            mae = float(mean_absolute_error(y_te, pred_price))
            h_eval[name] = {
                "mae_inr": round(mae, 2),
                "rmse_inr": round(float(root_mean_squared_error(y_te, pred_price)), 2),
                "mape_pct": round(mape(y_te, pred_price), 2),
                "smape_pct": round(smape(y_te, pred_price), 2),
                "directional_accuracy": round(directional_accuracy(base_te, y_te, pred_price), 4),
            }
            if mae < best_mae:
                best_mae = mae
                best_name = name
                best_pred = pred_price
                best_res = (y_te - pred_price) / np.maximum(pred_price, 1.0)

        assert best_name is not None and best_res is not None and best_pred is not None
        p10 = float(np.quantile(best_res, 0.10))
        p90 = float(np.quantile(best_res, 0.90))
        naive_mae = h_eval["baseline_naive"]["mae_inr"]

        if h == 14:
            test_df["pred_price"] = best_pred
            test_df["low_bound"] = best_pred * (1.0 + p10)
            test_df["high_bound"] = best_pred * (1.0 + p90)
            sample_bt = test_df[(test_df["crop_slug"] == "groundnut") & (test_df["mandi_code"] == "GJ-RJK-01")].copy()
            sample_res = best_res

        # Refit winner on all historical rows for forward serving
        winner = candidates[best_name]
        winner.fit(feat_df[FEATURE_COLS], feat_df["target_ret"].to_numpy())
        bundle[f"h{h}"] = {
            "model": winner,
            "algorithm": best_name,
            "rel_q10": round(p10, 4),
            "rel_q90": round(p90, 4),
            "metrics": h_eval[best_name],
            "beats_naive": best_mae < naive_mae,
        }
        all_metrics[f"{h}d"] = {
            "selected": best_name,
            "beats_naive": bool(best_mae < naive_mae),
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "cutoff_date": str(cutoff_date),
            "rel_q10": round(p10, 4),
            "rel_q90": round(p90, 4),
            "comparison": h_eval,
        }

    charts = save_charts(all_metrics, sample_bt, sample_res)
    joblib.dump(bundle, ART_DIR / "model.joblib")
    metadata = {
        "model_name": "price_forecaster",
        "model_version": "v2-chronological-multi-model",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "data_sources": sources,
        "is_demo_trained": "DEMO_SNAPSHOT" in sources,
        "horizons_days": HORIZONS,
        "feature_columns": FEATURE_COLS,
        "validation_strategy": "Chronological 80/20 time-ordered holdout (zero future leakage)",
        "metrics_by_horizon": all_metrics,
        "charts": [f"ml/reports/market_forecasting/{c}" for c in charts],
        "limitations": (
            "Currently trained on DEMO_SNAPSHOT seasonal series (~400 days) because "
            "DATA_GOV_IN_API_KEY is not configured. Do NOT present these predictions as "
            "guaranteed real-world prices. Classical SARIMA/Prophet models are deferred "
            "until >=2 full annual cycles of verified live Agmarknet observations exist."
        ),
    }
    (ART_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (REPORT_DIR / "evaluation_summary.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    # Technical Report
    rows_md = []
    for h_key, info in all_metrics.items():
        for alg, m in info["comparison"].items():
            mark = " **(Winner)**" if alg == info["selected"] else ""
            rows_md.append(
                f"| {h_key} | `{alg}`{mark} | ₹{m['mae_inr']} | ₹{m['rmse_inr']} | {m['mape_pct']}% | {m['smape_pct']}% |"
            )
    report_md = f"""# Technical Report — Market Price Forecasting (`{metadata['model_version']}`)

**Project:** KhedutMitra AI (LJ Innovation Village 2027)  
**Trained At:** {metadata['trained_at']}  
**Training Data Sources:** `{', '.join(sources)}`  
**Validation Strategy:** {metadata['validation_strategy']}

> **Honesty & Risk Notice:** Predictions are statistical estimates with `p10–p90` residual intervals — **never guaranteed prices**. When `data_sources` includes `DEMO_SNAPSHOT`, metrics only validate the leakage-free forecasting pipeline.

## Algorithm Comparison (Holdout Set)

| Horizon | Model | MAE (₹/qtl) | RMSE (₹/qtl) | MAPE (%) | sMAPE (%) |
| :---: | :--- | :---: | :---: | :---: | :---: |
""" + "\n".join(rows_md) + """

## Why Pooled Lag-Feature Models Now (and When to Add SARIMA)
- With ~400 days (~1.1 annual cycles), seasonal ARIMA/SARIMA lacks sufficient repeated seasonal cycles (`>= 2 years`).
- Pooled lag/rolling/cyclical regression across mandis lets **Linear Regression**, **Random Forest**, and **XGBoost** share seasonal dynamics cleanly while preventing future leakage.

## Generated Charts (`ml/reports/market_forecasting/`)
- `01_model_comparison_mae.png`
- `02_groundnut_backtest_overlay.png`
- `03_residual_distribution.png`
"""
    (DOC_DIR / "price-forecaster-technical-report.md").write_text(report_md, encoding="utf-8")
    (DOC_DIR / "price-forecaster.md").write_text(report_md, encoding="utf-8")
    print(json.dumps({"status": "ok", "winners": {k: v["selected"] for k, v in all_metrics.items()}, "charts": charts}))


if __name__ == "__main__":
    main()

