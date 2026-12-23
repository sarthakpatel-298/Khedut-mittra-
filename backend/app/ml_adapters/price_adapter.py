from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

MIN_HISTORY_DAYS = 35


class PriceForecasterAdapter:
    def __init__(self) -> None:
        self.bundle: dict[str, Any] = {}
        self.metadata: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        base = Path(settings.ml_artifacts_dir) / "price_forecaster"
        for ver in ("v2", "v1"):
            art_dir = base / ver
            model_path = art_dir / "model.joblib"
            meta_path = art_dir / "metadata.json"
            if model_path.exists() and meta_path.exists():
                try:
                    self.bundle = joblib.load(model_path)
                    self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
                    logger.info("Loaded price forecaster %s (%s)", self.metadata.get("model_version"), ver)
                    return
                except Exception as exc:
                    logger.warning("Failed to load price forecaster %s: %s", ver, exc)

    @property
    def version(self) -> str:
        return self.metadata.get("model_version", "unavailable")

    @property
    def is_loaded(self) -> bool:
        return bool(self.bundle)

    def forecast(self, history_rows: list[dict[str, Any]]) -> dict[str, Any]:
        """Generate 7d/14d/30d validated forecasts with p10-p90 bounds."""
        if not self.is_loaded:
            return {"status": "model_not_trained", "forecasts": [], "model_version": self.version}

        if len(history_rows) < MIN_HISTORY_DAYS:
            return {
                "status": "insufficient_history",
                "required_days": MIN_HISTORY_DAYS,
                "available_days": len(history_rows),
                "forecasts": [],
                "model_version": self.version,
            }

        df = pd.DataFrame(history_rows).sort_values("price_date").reset_index(drop=True)
        p = df["modal_price"].astype(float)
        arr = df["arrivals"].fillna(df["arrivals"].median() if not df["arrivals"].isna().all() else 0.0).astype(float)
        last_date = df["price_date"].iloc[-1]
        if isinstance(last_date, str):
            last_date = date.fromisoformat(last_date)
        last_price = float(p.iloc[-1])
        roll30 = float(p.tail(30).mean())
        month = last_date.month

        feat_row = pd.DataFrame(
            [
                {
                    "lag_1": last_price,
                    "lag_3": float(p.iloc[-4]),
                    "lag_7": float(p.iloc[-8]),
                    "lag_14": float(p.iloc[-15]),
                    "lag_30": float(p.iloc[-31]),
                    "roll_mean_7": float(p.tail(7).mean()),
                    "roll_mean_14": float(p.tail(14).mean()),
                    "roll_mean_30": roll30,
                    "roll_std_14": float(p.tail(14).std(ddof=1) or 0.0),
                    "pct_chg_7": float((last_price / p.iloc[-8]) - 1.0) if p.iloc[-8] else 0.0,
                    "month_sin": float(np.sin(2 * np.pi * month / 12.0)),
                    "month_cos": float(np.cos(2 * np.pi * month / 12.0)),
                    "arrivals_lag_1": float(arr.iloc[-1]),
                    "arrivals_mean_7": float(arr.tail(7).mean()),
                    "rel_to_30d": float((last_price / roll30) - 1.0) if roll30 else 0.0,
                }
            ]
        )

        forecasts: list[dict[str, Any]] = []
        for h in [7, 14, 30]:
            slot = self.bundle.get(f"h{h}")
            if not slot:
                continue
            pred_ret = float(np.clip(slot["model"].predict(feat_row)[0], -0.35, 0.35))
            pred_modal = round(last_price * (1.0 + pred_ret), 2)
            low_b = round(max(100.0, pred_modal * (1.0 + float(slot["rel_q10"]))), 2)
            high_b = round(pred_modal * (1.0 + float(slot["rel_q90"])), 2)
            low_b = min(low_b, pred_modal)
            high_b = max(high_b, pred_modal)
            h_meta = self.metadata.get("metrics_by_horizon", {}).get(f"{h}d", {})
            forecasts.append(
                {
                    "horizon_days": h,
                    "target_date": (last_date + timedelta(days=h)).isoformat(),
                    "predicted_modal_inr": pred_modal,
                    "lower_bound_inr": low_b,
                    "upper_bound_inr": high_b,
                    "change_pct_from_latest": round((pred_modal / last_price - 1.0) * 100.0, 2),
                    "algorithm": slot["algorithm"],
                    "validation_mae_inr": slot["metrics"].get("mae_inr"),
                    "validation_rmse_inr": slot["metrics"].get("rmse_inr"),
                    "validation_mape_pct": slot["metrics"].get("mape_pct"),
                    "validation_smape_pct": slot["metrics"].get("smape_pct"),
                    "beats_naive_baseline": bool(h_meta.get("beats_naive", False)),
                }
            )

        return {
            "status": "ok",
            "model_version": self.version,
            "is_demo_trained": bool(self.metadata.get("is_demo_trained", True)),
            "trained_at": self.metadata.get("trained_at"),
            "last_observed_date": last_date.isoformat(),
            "last_observed_price_inr": round(last_price, 2),
            "forecasts": forecasts,
            "limitations": self.metadata.get("limitations"),
        }


price_adapter = PriceForecasterAdapter()
