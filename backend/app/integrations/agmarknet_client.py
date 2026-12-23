from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.provenance import DataSource
from app.db.models import Crop, IngestionRun, Mandi, MandiPrice

logger = logging.getLogger(__name__)
settings = get_settings()

# Normalize common Agmarknet commodity spellings to KhedutMitra crop slugs
COMMODITY_TO_SLUG = {
    "groundnut": "groundnut",
    "ground nut seed": "groundnut",
    "cotton": "cotton",
    "wheat": "wheat",
    "cummin seed(jeera)": "cumin",
    "cumin": "cumin",
    "jeera": "cumin",
    "castor seed": "castor",
    "castor": "castor",
    "bajra(pearl millet/cumbu)": "bajra",
    "pearl millet": "bajra",
    "paddy(dhan)(common)": "paddy",
    "paddy": "paddy",
    "maize": "maize",
}


def sync_agmarknet_gujarat_prices(db: Session, limit: int = 200) -> dict[str, Any]:
    """
    Fetch live Gujarat mandi prices from data.gov.in Agmarknet API when configured.
    Never fabricates live data when the API key is missing or unreachable.
    """
    api_key = settings.data_gov_in_api_key.strip()
    if not api_key:
        return {
            "status": "skipped",
            "reason": "DATA_GOV_IN_API_KEY is not configured. Serving cached/demo snapshot.",
            "data_source": DataSource.DEMO_SNAPSHOT.value,
            "records_upserted": 0,
        }

    now = datetime.now(timezone.utc)
    run = IngestionRun(
        job_name="agmarknet_sync",
        source_name="data.gov.in",
        status="running",
        started_at=now,
    )
    url = f"https://api.data.gov.in/resource/{settings.agmarknet_resource_id}"
    params = {
        "api-key": api_key,
        "format": "json",
        "limit": limit,
        "filters[state]": "Gujarat",
    }

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            payload = resp.json()

        records = payload.get("records") or []
        crops_by_slug = {c.slug: c for c in db.query(Crop).all()}
        mandis = db.query(Mandi).all()
        mandis_by_name = {m.name_en.lower().replace(" apmc", "").strip(): m for m in mandis}

        upserted = 0
        for rec in records:
            comm = str(rec.get("commodity") or "").strip().lower()
            slug = COMMODITY_TO_SLUG.get(comm)
            if not slug or slug not in crops_by_slug:
                continue

            market_name = str(rec.get("market") or "").strip().lower()
            matched_mandi = None
            for key, m in mandis_by_name.items():
                if key in market_name or market_name in key:
                    matched_mandi = m
                    break
            if not matched_mandi:
                continue

            arrival_raw = str(rec.get("arrival_date") or "").strip()
            try:
                p_date = datetime.strptime(arrival_raw, "%d/%m/%Y").date()
            except ValueError:
                continue

            try:
                min_p = float(rec.get("min_price") or 0)
                max_p = float(rec.get("max_price") or 0)
                mod_p = float(rec.get("modal_price") or 0)
            except ValueError:
                continue
            if mod_p <= 0:
                continue

            variety = str(rec.get("variety") or "Standard").strip()[:60]
            existing = (
                db.query(MandiPrice)
                .filter(
                    MandiPrice.mandi_id == matched_mandi.id,
                    MandiPrice.crop_id == crops_by_slug[slug].id,
                    MandiPrice.variety == variety,
                    MandiPrice.price_date == p_date,
                )
                .first()
            )
            if existing:
                existing.min_price_inr = min_p
                existing.max_price_inr = max_p
                existing.modal_price_inr = mod_p
                existing.data_source = DataSource.LIVE_API.value
                existing.ingested_at = now
            else:
                db.add(
                    MandiPrice(
                        mandi_id=matched_mandi.id,
                        crop_id=crops_by_slug[slug].id,
                        variety=variety,
                        price_date=p_date,
                        min_price_inr=min_p,
                        max_price_inr=max_p,
                        modal_price_inr=mod_p,
                        arrivals_tonnes=None,
                        data_source=DataSource.LIVE_API.value,
                        ingested_at=now,
                    )
                )
            upserted += 1

        run.status = "success"
        run.records_fetched = len(records)
        run.records_upserted = upserted
        run.finished_at = datetime.now(timezone.utc)
        db.add(run)
        db.commit()
        return {
            "status": "success",
            "data_source": DataSource.LIVE_API.value,
            "records_fetched": len(records),
            "records_upserted": upserted,
        }
    except Exception as exc:
        logger.warning("Agmarknet sync failed: %s", exc)
        db.rollback()
        db.add(
            IngestionRun(
                job_name="agmarknet_sync",
                source_name="data.gov.in",
                status="failed",
                error_summary=str(exc)[:300],
                started_at=now,
                finished_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
        return {
            "status": "failed",
            "error": "Unable to reach data.gov.in API. Check key or network.",
            "records_upserted": 0,
        }

