from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n
from app.db.models import Crop, District, Mandi, MandiPrice, PricePrediction
from app.db.session import get_db
from app.integrations.agmarknet_client import sync_agmarknet_gujarat_prices
from app.ml_adapters.price_adapter import price_adapter
from app.services.units import convert_price_from_quintal

router = APIRouter(prefix="/market", tags=["Market Price Intelligence"])


@router.get("/mandis")
def list_mandis(
    district_id: Optional[int] = None,
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    q = db.query(Mandi).join(District)
    if district_id:
        q = q.filter(Mandi.district_id == district_id)
    rows = q.order_by(Mandi.name_en.asc()).all()
    data = [
        {
            "id": m.id,
            "external_code": m.external_code,
            "district_id": m.district_id,
            "district_name": pick_i18n(m.district.name_en, m.district.name_hi, m.district.name_gu, lc),
            "name": pick_i18n(m.name_en, m.name_hi, m.name_gu, lc),
            "taluka": m.taluka,
            "latitude": m.latitude,
            "longitude": m.longitude,
            "market_fee_pct": m.market_fee_pct,
            "commission_pct": m.commission_pct,
            "handling_inr_per_qtl": m.handling_inr_per_qtl,
            "is_enam_enabled": m.is_enam_enabled,
            "contact_phone": m.contact_phone,
        }
        for m in rows
    ]
    return envelope(data, data_source=DataSource.VERIFIED_STATIC, lang=lc)


@router.get("/prices")
def get_prices(
    crop_slug: str = Query("groundnut"),
    mandi_id: Optional[int] = None,
    days: int = Query(90, ge=7, le=400),
    price_unit: str = Query("quintal", pattern="^(quintal|man_20kg)$"),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    crop = db.query(Crop).filter(Crop.slug == crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")

    if mandi_id is None:
        # Pick Rajkot APMC or first mandi having prices for this crop
        first_p = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == crop.id)
            .order_by(desc(MandiPrice.price_date))
            .first()
        )
        if not first_p:
            return envelope({"series": [], "crop": crop_slug}, data_source=DataSource.DEMO_SNAPSHOT, is_simulated=True, lang=lc)
        mandi_id = first_p.mandi_id

    mandi = db.query(Mandi).filter(Mandi.id == mandi_id).first()
    if not mandi:
        raise HTTPException(status_code=404, detail="Mandi not found.")

    since = date.today() - timedelta(days=days)
    rows = (
        db.query(MandiPrice)
        .filter(
            MandiPrice.crop_id == crop.id,
            MandiPrice.mandi_id == mandi.id,
            MandiPrice.price_date >= since,
        )
        .order_by(MandiPrice.price_date.asc())
        .all()
    )

    series = [
        {
            "date": r.price_date.isoformat(),
            "min_price": convert_price_from_quintal(r.min_price_inr, price_unit),
            "max_price": convert_price_from_quintal(r.max_price_inr, price_unit),
            "modal_price": convert_price_from_quintal(r.modal_price_inr, price_unit),
            "arrivals_tonnes": r.arrivals_tonnes,
            "data_source": r.data_source,
        }
        for r in rows
    ]

    src_enum = (
        DataSource.LIVE_API
        if rows and any(r.data_source == DataSource.LIVE_API.value for r in rows)
        else DataSource.DEMO_SNAPSHOT
    )
    msp_disp = (
        convert_price_from_quintal(crop.msp_inr_quintal, price_unit)
        if crop.msp_inr_quintal
        else None
    )

    # Compute KPIs honestly
    kpis = {}
    if series:
        latest = series[-1]["modal_price"]
        p7 = series[-min(6, len(series))]["modal_price"]
        p30 = series[-min(25, len(series))]["modal_price"]
        vals = [s["modal_price"] for s in series]
        kpis = {
            "latest_modal": latest,
            "latest_date": series[-1]["date"],
            "change_7d_pct": round((latest / p7 - 1.0) * 100.0, 2) if p7 else 0.0,
            "change_30d_pct": round((latest / p30 - 1.0) * 100.0, 2) if p30 else 0.0,
            "period_min": round(min(vals), 2),
            "period_max": round(max(vals), 2),
            "period_avg": round(sum(vals) / len(vals), 2),
            "msp_value": msp_disp,
            "above_msp_pct": round((latest / msp_disp - 1.0) * 100.0, 2) if msp_disp else None,
        }

    return envelope(
        {
            "crop": {
                "slug": crop.slug,
                "name": pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lc),
                "msp_year": crop.msp_year,
            },
            "mandi": {
                "id": mandi.id,
                "name": pick_i18n(mandi.name_en, mandi.name_hi, mandi.name_gu, lc),
            },
            "price_unit": price_unit,
            "kpis": kpis,
            "series": series,
        },
        data_source=src_enum,
        is_simulated=(src_enum == DataSource.DEMO_SNAPSHOT),
        as_of=series[-1]["date"] if series else None,
        lang=lc,
        note=(
            "Showing DEMO_SNAPSHOT historical prices (configure DATA_GOV_IN_API_KEY for live Agmarknet data)."
            if src_enum == DataSource.DEMO_SNAPSHOT
            else "Live Agmarknet prices from data.gov.in."
        ),
    )


@router.get("/forecasts")
def get_price_forecasts(
    crop_slug: str = Query("groundnut"),
    mandi_id: Optional[int] = None,
    price_unit: str = Query("quintal", pattern="^(quintal|man_20kg)$"),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    crop = db.query(Crop).filter(Crop.slug == crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")

    if mandi_id is None:
        first_p = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == crop.id)
            .order_by(desc(MandiPrice.price_date))
            .first()
        )
        if not first_p:
            return envelope({"status": "no_history", "forecasts": []}, data_source=DataSource.MODEL_ESTIMATE, is_simulated=True, lang=lc)
        mandi_id = first_p.mandi_id

    rows = (
        db.query(MandiPrice)
        .filter(MandiPrice.crop_id == crop.id, MandiPrice.mandi_id == mandi_id)
        .order_by(MandiPrice.price_date.asc())
        .all()
    )
    history = [
        {
            "price_date": r.price_date,
            "modal_price": r.modal_price_inr,
            "arrivals": r.arrivals_tonnes,
        }
        for r in rows
    ]
    raw = price_adapter.forecast(history)

    converted = []
    for f in raw.get("forecasts", []):
        # Persist prediction record into price_predictions table
        try:
            db.add(
                PricePrediction(
                    mandi_id=mandi_id,
                    crop_id=crop.id,
                    target_date=date.fromisoformat(f["target_date"]),
                    horizon_days=int(f["horizon_days"]),
                    predicted_modal_inr=float(f["predicted_modal_inr"]),
                    lower_bound_inr=float(f["lower_bound_inr"]),
                    upper_bound_inr=float(f["upper_bound_inr"]),
                    model_version=str(raw.get("model_version", "unknown")),
                    validation_mae=float(f["validation_mae_inr"]) if f.get("validation_mae_inr") is not None else None,
                    validation_smape=float(f["validation_smape_pct"]) if f.get("validation_smape_pct") is not None else None,
                    is_simulated=bool(raw.get("is_demo_trained", True)),
                )
            )
            db.commit()
        except Exception:
            db.rollback()
        converted.append(
            {
                **f,
                "predicted_modal": convert_price_from_quintal(f["predicted_modal_inr"], price_unit),
                "lower_bound": convert_price_from_quintal(f["lower_bound_inr"], price_unit),
                "upper_bound": convert_price_from_quintal(f["upper_bound_inr"], price_unit),
                "validation_mae": convert_price_from_quintal(f["validation_mae_inr"] or 0.0, price_unit),
            }
        )
    raw["forecasts"] = converted
    raw["price_unit"] = price_unit
    return envelope(
        raw,
        data_source=DataSource.MODEL_ESTIMATE,
        is_simulated=True,
        model_version=raw.get("model_version"),
        lang=lc,
        note="Estimates include p10–p90 residual intervals from chronological out-of-time backtesting.",
    )


@router.get("/compare-latest")
def compare_mandis_latest(
    crop_slug: str = Query("groundnut"),
    district_id: Optional[int] = Query(None),
    price_unit: str = Query("quintal", pattern="^(quintal|man_20kg)$"),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    crop = db.query(Crop).filter(Crop.slug == crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")

    mq = db.query(Mandi).join(District)
    if district_id:
        mq = mq.filter(Mandi.district_id == district_id)
    mandis = mq.all()
    items = []
    any_demo = False
    for m in mandis:
        row = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == crop.id, MandiPrice.mandi_id == m.id)
            .order_by(desc(MandiPrice.price_date))
            .first()
        )
        if not row:
            continue
        if row.data_source == DataSource.DEMO_SNAPSHOT.value:
            any_demo = True
        items.append(
            {
                "mandi_id": m.id,
                "mandi_name": pick_i18n(m.name_en, m.name_hi, m.name_gu, lc),
                "district_name": pick_i18n(m.district.name_en, m.district.name_hi, m.district.name_gu, lc),
                "price_date": row.price_date.isoformat(),
                "min_price": convert_price_from_quintal(row.min_price_inr, price_unit),
                "max_price": convert_price_from_quintal(row.max_price_inr, price_unit),
                "modal_price": convert_price_from_quintal(row.modal_price_inr, price_unit),
                "data_source": row.data_source,
            }
        )
    items.sort(key=lambda x: x["modal_price"], reverse=True)
    return envelope(
        {"crop_slug": crop.slug, "price_unit": price_unit, "mandis": items},
        data_source=DataSource.DEMO_SNAPSHOT if any_demo else DataSource.LIVE_API,
        is_simulated=any_demo,
        lang=lc,
    )


class SellVsWaitReq(BaseModel):
    crop_slug: str = "groundnut"
    mandi_id: Optional[int] = None
    quantity_value: float = Field(gt=0, le=50000)
    quantity_unit: str = Field(default="quintal", pattern="^(quintal|man_20kg)$")
    storage_cost_per_qtl_month_inr: float = Field(default=14.0, ge=0, le=500)
    horizon_days: int = Field(default=14, description="7, 14, or 30")
    lang: str = "en"


@router.post("/sell-vs-wait")
def sell_now_vs_wait(payload: SellVsWaitReq, db: Session = Depends(get_db)):
    """Compare selling at latest observed price vs waiting for forecasted horizon (net of storage)."""
    lc = normalize_lang(payload.lang)
    if payload.horizon_days not in (7, 14, 30):
        raise HTTPException(status_code=400, detail="horizon_days must be 7, 14, or 30.")

    crop = db.query(Crop).filter(Crop.slug == payload.crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")

    mandi_id = payload.mandi_id
    if mandi_id is None:
        first_p = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == crop.id)
            .order_by(desc(MandiPrice.price_date))
            .first()
        )
        if not first_p:
            raise HTTPException(status_code=404, detail="No historical price data available for this crop.")
        mandi_id = first_p.mandi_id

    rows = (
        db.query(MandiPrice)
        .filter(MandiPrice.crop_id == crop.id, MandiPrice.mandi_id == mandi_id)
        .order_by(MandiPrice.price_date.asc())
        .all()
    )
    if not rows:
        raise HTTPException(status_code=404, detail="No price history for selected mandi & crop.")

    history = [
        {"price_date": r.price_date, "modal_price": r.modal_price_inr, "arrivals": r.arrivals_tonnes}
        for r in rows
    ]
    fc_res = price_adapter.forecast(history)
    slot = next((f for f in fc_res.get("forecasts", []) if f["horizon_days"] == payload.horizon_days), None)
    if not slot:
        raise HTTPException(status_code=422, detail="Insufficient history to generate sell-vs-wait forecast.")

    qty_qtl = payload.quantity_value / 5.0 if payload.quantity_unit == "man_20kg" else payload.quantity_value
    latest_price_qtl = float(rows[-1].modal_price_inr)
    holding_months = payload.horizon_days / 30.0
    storage_cost_inr = qty_qtl * holding_months * payload.storage_cost_per_qtl_month_inr

    sell_now_inr = qty_qtl * latest_price_qtl
    wait_expected_inr = qty_qtl * float(slot["predicted_modal_inr"]) - storage_cost_inr
    wait_low_inr = qty_qtl * float(slot["lower_bound_inr"]) - storage_cost_inr
    wait_high_inr = qty_qtl * float(slot["upper_bound_inr"]) - storage_cost_inr
    net_gain_inr = wait_expected_inr - sell_now_inr
    downside_risk_inr = wait_low_inr - sell_now_inr

    # Honest, risk-aware guidance (never promises profit!)
    if net_gain_inr > sell_now_inr * 0.02 and downside_risk_inr > -sell_now_inr * 0.04:
        signal = "wait_cautiously"
        summary = "Expected upside after storage cost is positive, though downside risk remains possible."
    elif net_gain_inr < 0 or downside_risk_inr < -sell_now_inr * 0.05:
        signal = "sell_now_safer"
        summary = "Selling now avoids storage costs and downside price exposure based on the historical error band."
    else:
        signal = "neutral_split"
        summary = "Expected difference is small. Consider selling part now and holding part to reduce risk."

    return envelope(
        {
            "crop_slug": crop.slug,
            "horizon_days": payload.horizon_days,
            "target_date": slot["target_date"],
            "last_observed_date": rows[-1].price_date.isoformat(),
            "last_observed_source": rows[-1].data_source,
            "quantity_qtl": round(qty_qtl, 2),
            "latest_price_qtl_inr": round(latest_price_qtl, 2),
            "sell_now_inr": round(sell_now_inr, 0),
            "storage_holding_cost_inr": round(storage_cost_inr, 0),
            "wait_expected_net_inr": round(wait_expected_inr, 0),
            "wait_downside_net_inr": round(wait_low_inr, 0),
            "wait_upside_net_inr": round(wait_high_inr, 0),
            "expected_gain_vs_now_inr": round(net_gain_inr, 0),
            "downside_vs_now_inr": round(downside_risk_inr, 0),
            "signal": signal,
            "summary": summary,
            "disclaimer": "Statistical estimate only — NOT a guaranteed future market price.",
        },
        data_source=DataSource.MODEL_ESTIMATE,
        is_simulated=True,
        model_version=fc_res.get("model_version"),
        lang=lc,
    )


@router.post("/sync-live")
def trigger_live_sync(db: Session = Depends(get_db)):
    result = sync_agmarknet_gujarat_prices(db)
    return envelope(result, data_source=DataSource.LIVE_API if result.get("status") == "success" else DataSource.DEMO_SNAPSHOT)

