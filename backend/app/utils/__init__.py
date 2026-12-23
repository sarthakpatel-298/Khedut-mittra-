from __future__ import annotations

from datetime import date
from typing import Optional

from app.services.units import (
    AREA_TO_HECTARES,
    convert_price_from_quintal,
    convert_price_to_quintal,
    estimated_road_distance_km,
    from_hectares,
    haversine_km,
    to_hectares,
)


def safe_strip(value: Optional[str], max_len: int = 255) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned[:max_len] if cleaned else None


def current_indian_season(today: Optional[date] = None) -> str:
    """Return Gujarat cropping season based on calendar month."""
    month = (today or date.today()).month
    if month in (6, 7, 8, 9, 10):
        return "kharif"
    if month in (11, 12, 1, 2):
        return "rabi"
    return "zaid"


__all__ = [
    "AREA_TO_HECTARES",
    "to_hectares",
    "from_hectares",
    "convert_price_from_quintal",
    "convert_price_to_quintal",
    "haversine_km",
    "estimated_road_distance_km",
    "safe_strip",
    "current_indian_season",
]

