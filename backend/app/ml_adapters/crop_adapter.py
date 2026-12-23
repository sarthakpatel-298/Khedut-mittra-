from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

WATER_ORD = {"low": 0, "medium": 1, "high": 2}


class CropRecommenderAdapter:
    def __init__(self) -> None:
        self.model = None
        self.metadata: dict[str, Any] = {}
        self.is_v2 = False
        self._load()

    def _load(self) -> None:
        base = Path(settings.ml_artifacts_dir) / "crop_recommender"
        # Prefer validated v2 (13-feature pipeline with in-pipeline imputation)
        for ver, v2_flag in [("v2", True), ("v1", False)]:
            art_dir = base / ver
            model_path = art_dir / "model.joblib"
            meta_path = art_dir / "metadata.json"
            if model_path.exists() and meta_path.exists():
                try:
                    self.model = joblib.load(model_path)
                    self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
                    self.is_v2 = v2_flag
                    logger.info("Loaded crop recommender %s (%s)", self.metadata.get("model_version"), ver)
                    return
                except Exception as exc:
                    logger.warning("Failed to load crop recommender %s: %s", ver, exc)

    @property
    def version(self) -> str:
        return self.metadata.get("model_version", "rule-based-fallback-v1")

    @property
    def is_ml_loaded(self) -> bool:
        return self.model is not None

    def predict_proba_map(
        self,
        *,
        district_slug: str,
        soil_type: str,
        season: str,
        water_tier: str,
        avg_rainfall_mm: float,
        budget_per_ha: float,
        land_area_ha: float = 1.6,
        soil_ph: Optional[float] = None,
        nitrogen: Optional[float] = None,
        phosphorus: Optional[float] = None,
        potassium: Optional[float] = None,
        temp_avg_c: Optional[float] = None,
        humidity_pct: Optional[float] = None,
    ) -> dict[str, float]:
        if temp_avg_c is None:
            temp_avg_c = 29.0 if season == "kharif" else (20.0 if season == "rabi" else 31.5)

        if not self.model:
            return {}

        classes: list[str] = self.metadata.get("class_labels", [])

        if self.is_v2:
            X = pd.DataFrame(
                [
                    {
                        "district_slug": district_slug,
                        "soil_type": soil_type,
                        "water_availability": water_tier,
                        "farming_season": season,
                        "soil_ph": np.nan if soil_ph is None else float(soil_ph),
                        "nitrogen": np.nan if nitrogen is None else float(nitrogen),
                        "phosphorus": np.nan if phosphorus is None else float(phosphorus),
                        "potassium": np.nan if potassium is None else float(potassium),
                        "rainfall_mm": float(avg_rainfall_mm),
                        "temperature_c": float(temp_avg_c),
                        "humidity_pct": np.nan if humidity_pct is None else float(humidity_pct),
                        "land_area_ha": float(land_area_ha),
                        "budget_per_ha_inr": float(budget_per_ha),
                    }
                ]
            )
        else:
            X = pd.DataFrame(
                [
                    {
                        "district_slug": district_slug,
                        "soil_type": soil_type,
                        "season": season,
                        "water_tier": water_tier,
                        "avg_rainfall_mm": float(avg_rainfall_mm),
                        "budget_per_ha": float(budget_per_ha),
                        "temp_avg_c": float(temp_avg_c),
                    }
                ]
            )

        probs = self.model.predict_proba(X)[0]
        return {slug: float(probs[i]) for i, slug in enumerate(classes)}


crop_adapter = CropRecommenderAdapter()
