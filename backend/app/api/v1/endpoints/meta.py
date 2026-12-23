from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n
from app.db.models import Crop, District, IngestionRun, MandiPrice
from app.db.session import get_db
from app.ml_adapters.crop_adapter import crop_adapter
from app.ml_adapters.disease_adapter import disease_adapter
from app.ml_adapters.price_adapter import price_adapter

router = APIRouter(tags=["Meta & Health"])
settings = get_settings()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return envelope(
        {
            "status": "ok" if db_ok else "degraded",
            "app_name": settings.app_name,
            "database_ok": db_ok,
            "database_dialect": "sqlite" if settings.is_sqlite else "postgresql",
            "models": {
                "crop_recommender": {
                    "loaded": crop_adapter.is_ml_loaded,
                    "version": crop_adapter.version,
                },
                "price_forecaster": {
                    "loaded": price_adapter.is_loaded,
                    "version": price_adapter.version,
                },
                "disease_classifier": {
                    "loaded": disease_adapter.is_model_loaded,
                    "version": disease_adapter.model_version,
                },
            },
            "external_integrations": {
                "open_meteo_enabled": True,
                "agmarknet_api_key_configured": bool(settings.data_gov_in_api_key.strip()),
            },
        },
        data_source=DataSource.VERIFIED_STATIC,
    )


@router.get("/health/live")
def liveness():
    return {"status": "alive"}


@router.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "ok"}


@router.get("/meta/districts")
def list_districts(lang: str = Query("en"), db: Session = Depends(get_db)):
    lc = normalize_lang(lang)
    rows = db.query(District).order_by(District.name_en.asc()).all()
    data = [
        {
            "id": d.id,
            "slug": d.slug,
            "region": d.region,
            "name": pick_i18n(d.name_en, d.name_hi, d.name_gu, lc),
            "name_en": d.name_en,
            "name_gu": d.name_gu,
            "name_hi": d.name_hi,
            "center_lat": d.center_lat,
            "center_lng": d.center_lng,
            "agro_climatic_zone": d.agro_climatic_zone,
            "avg_rainfall_mm": d.avg_rainfall_mm,
        }
        for d in rows
    ]
    return envelope(data, data_source=DataSource.VERIFIED_STATIC, lang=lc)


@router.get("/meta/crops")
def list_crops(lang: str = Query("en"), db: Session = Depends(get_db)):
    lc = normalize_lang(lang)
    rows = db.query(Crop).order_by(Crop.id.asc()).all()
    data = [
        {
            "id": c.id,
            "slug": c.slug,
            "name": pick_i18n(c.name_en, c.name_hi, c.name_gu, lc),
            "name_en": c.name_en,
            "name_gu": c.name_gu,
            "name_hi": c.name_hi,
            "category": c.category,
            "duration_days_min": c.duration_days_min,
            "duration_days_max": c.duration_days_max,
            "primary_seasons": c.primary_seasons,
            "msp_inr_quintal": c.msp_inr_quintal,
            "msp_year": c.msp_year,
        }
        for c in rows
    ]
    return envelope(data, data_source=DataSource.VERIFIED_STATIC, lang=lc)


@router.get("/meta/data-status")
def data_status(db: Session = Depends(get_db)):
    price_sources = [
        {"source": s, "count": cnt}
        for s, cnt in db.query(MandiPrice.data_source, func.count(MandiPrice.id))
        .group_by(MandiPrice.data_source)
        .all()
    ]
    latest_date = db.query(func.max(MandiPrice.price_date)).scalar()
    runs = (
        db.query(IngestionRun)
        .order_by(IngestionRun.started_at.desc())
        .limit(10)
        .all()
    )
    return envelope(
        {
            "mandi_price_sources": price_sources,
            "latest_price_date": latest_date.isoformat() if latest_date else None,
            "agmarknet_key_configured": bool(settings.data_gov_in_api_key.strip()),
            "ml_models": {
                "crop_recommender": crop_adapter.metadata or {"version": crop_adapter.version},
                "price_forecaster": price_adapter.metadata or {"version": price_adapter.version},
                "disease_classifier": {
                    "version": disease_adapter.model_version,
                    "weights_loaded": disease_adapter.is_model_loaded,
                    "status": "loaded" if disease_adapter.is_model_loaded else "preview_mode_no_weights",
                },
            },
            "recent_ingestion_runs": [
                {
                    "job_name": r.job_name,
                    "source_name": r.source_name,
                    "status": r.status,
                    "records_upserted": r.records_upserted,
                    "started_at": r.started_at.isoformat() if r.started_at else None,
                }
                for r in runs
            ],
        },
        data_source=DataSource.VERIFIED_STATIC,
    )

