from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.provenance import DataSource
from app.db.models import District, IngestionRun, WeatherObservation

logger = logging.getLogger(__name__)
settings = get_settings()

# Fallback threshold rules generate realistic farmer-facing weather alerts
RISK_CACHE_MAX_AGE_HOURS = 6


def _to_date(d_str: str) -> date:
    return date.fromisoformat(d_str)


def fetch_open_meteo_for_district(district: District) -> list[dict[str, Any]]:
    params = {
        "latitude": district.center_lat,
        "longitude": district.center_lng,
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_sum,precipitation_probability_max,"
            "wind_speed_10m_max,relative_humidity_2m_mean"
        ),
        "timezone": "Asia/Kolkata",
        "forecast_days": 7,
    }
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(settings.open_meteo_base_url, params=params)
        resp.raise_for_status()
        payload = resp.json()

    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    records: list[dict[str, Any]] = []
    for i, d_str in enumerate(dates):
        records.append(
            {
                "obs_date": _to_date(d_str),
                "is_forecast": True,
                "temp_max_c": float(daily["temperature_2m_max"][i] or 0.0),
                "temp_min_c": float(daily["temperature_2m_min"][i] or 0.0),
                "rainfall_mm": float(daily["precipitation_sum"][i] or 0.0),
                "rain_probability_pct": float(daily["precipitation_probability_max"][i] or 0.0),
                "wind_kmph": float(daily["wind_speed_10m_max"][i] or 0.0),
                "humidity_pct": float(daily["relative_humidity_2m_mean"][i] or 50.0),
                "weather_code": int(daily["weather_code"][i] or 0),
            }
        )
    return records


def get_district_weather(
    db: Session, district: District, *, force_refresh: bool = False
) -> tuple[list[WeatherObservation], DataSource, str]:
    now = datetime.now(timezone.utc)
    # Gujarat uses IST (UTC+5:30), matching Open-Meteo's timezone=Asia/Kolkata response
    today = (now + timedelta(hours=5, minutes=30)).date()
    existing = (
        db.query(WeatherObservation)
        .filter(
            WeatherObservation.district_id == district.id,
            WeatherObservation.obs_date >= today,
            WeatherObservation.is_forecast.is_(True),
        )
        .order_by(WeatherObservation.obs_date.asc())
        .all()
    )

    is_fresh = False
    if existing and len(existing) >= 7 and not force_refresh:
        fetched = existing[0].fetched_at
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        age_hours = (now - fetched).total_seconds() / 3600.0
        if age_hours < RISK_CACHE_MAX_AGE_HOURS and existing[0].data_source in (
            DataSource.LIVE_API.value,
            DataSource.CACHED_LIVE.value,
        ):
            is_fresh = True

    if is_fresh:
        return existing, DataSource.CACHED_LIVE, existing[0].fetched_at.isoformat()

    run = IngestionRun(
        job_name="weather_sync",
        source_name="open-meteo",
        status="running",
        started_at=now,
    )
    try:
        rows = fetch_open_meteo_for_district(district)
        upserted = 0
        for row in rows:
            obs = (
                db.query(WeatherObservation)
                .filter(
                    WeatherObservation.district_id == district.id,
                    WeatherObservation.obs_date == row["obs_date"],
                    WeatherObservation.is_forecast.is_(True),
                )
                .first()
            )
            if obs:
                for k, v in row.items():
                    setattr(obs, k, v)
                obs.data_source = DataSource.LIVE_API.value
                obs.fetched_at = now
            else:
                obs = WeatherObservation(
                    district_id=district.id,
                    data_source=DataSource.LIVE_API.value,
                    fetched_at=now,
                    **row,
                )
                db.add(obs)
            upserted += 1

        run.status = "success"
        run.records_fetched = len(rows)
        run.records_upserted = upserted
        run.finished_at = datetime.now(timezone.utc)
        db.add(run)
        db.commit()

        refreshed = (
            db.query(WeatherObservation)
            .filter(
                WeatherObservation.district_id == district.id,
                WeatherObservation.obs_date >= today,
                WeatherObservation.is_forecast.is_(True),
            )
            .order_by(WeatherObservation.obs_date.asc())
            .all()
        )
        return refreshed, DataSource.LIVE_API, now.isoformat()
    except Exception as exc:
        logger.warning("Open-Meteo fetch failed for %s: %s", district.slug, exc)
        db.rollback()
        run_err = IngestionRun(
            job_name="weather_sync",
            source_name="open-meteo",
            status="failed",
            error_summary=str(exc)[:300],
            started_at=now,
            finished_at=datetime.now(timezone.utc),
        )
        db.add(run_err)
        db.commit()

        if existing:
            return existing, DataSource.CACHED_LIVE, existing[0].fetched_at.isoformat()

        # Clearly labeled deterministic seasonal fallback if completely offline
        demo_obs: list[WeatherObservation] = []
        month = today.month
        base_max = 39.0 if month in (4, 5, 6) else (31.0 if month in (7, 8, 9) else 29.0)
        base_min = 24.0 if month in (4, 5, 6, 7, 8) else 14.0
        base_hum = 72.0 if month in (7, 8, 9) else 42.0
        for i in range(7):
            demo_obs.append(
                WeatherObservation(
                    district_id=district.id,
                    obs_date=today + timedelta(days=i),
                    is_forecast=True,
                    temp_max_c=round(base_max + (i % 3) * 0.8, 1),
                    temp_min_c=round(base_min + (i % 2) * 0.6, 1),
                    humidity_pct=round(base_hum + (i % 3) * 2.5, 1),
                    rainfall_mm=6.0 if (month in (7, 8) and i in (2, 3)) else 0.0,
                    rain_probability_pct=55.0 if (month in (7, 8) and i in (2, 3)) else 10.0,
                    wind_kmph=round(14.0 + (i % 4) * 2.0, 1),
                    weather_code=61 if (month in (7, 8) and i in (2, 3)) else 2,
                    data_source=DataSource.DEMO_SNAPSHOT.value,
                    fetched_at=now,
                )
            )
        return demo_obs, DataSource.DEMO_SNAPSHOT, now.isoformat()

