from __future__ import annotations

import math

# Canonical DB units: hectares (land) and quintals = 100 kg (commodity weight)
AREA_TO_HECTARES = {
    "hectare": 1.0,
    "acre": 0.404686,
    # Saurashtra/Gujarat standard 16-guntha bigha (~1618.7 m² ≈ 0.1619 ha)
    "bigha_saurashtra": 0.161874,
    # Standard Gujarat 23.78-guntha bigha (~2400 m² ≈ 0.24 ha)
    "bigha_standard": 0.24,
}


def to_hectares(value: float, unit: str) -> float:
    factor = AREA_TO_HECTARES.get(unit, 1.0)
    return value * factor


def from_hectares(hectares: float, unit: str) -> float:
    factor = AREA_TO_HECTARES.get(unit, 1.0)
    return hectares / factor if factor else hectares


def convert_price_from_quintal(price_per_qtl: float, price_unit: str) -> float:
    """Convert INR per quintal (100 kg) to INR per 20 kg 'man' (મણ) if requested."""
    if price_unit == "man_20kg":
        return round(price_per_qtl / 5.0, 2)
    return round(price_per_qtl, 2)


def convert_price_to_quintal(price_value: float, price_unit: str) -> float:
    if price_unit == "man_20kg":
        return price_value * 5.0
    return price_value


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def estimated_road_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Approximate Gujarat highway/rural road distance from straight-line distance."""
    return round(haversine_km(lat1, lon1, lat2, lon2) * 1.28, 1)

