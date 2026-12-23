from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n, pick_json_i18n
from app.db.models import Buyer, Crop, District, Mandi, MandiPrice, StorageFacility
from app.db.session import get_db
from app.services.units import convert_price_from_quintal, estimated_road_distance_km

router = APIRouter(prefix="/selling", tags=["Smart Selling Assistant"])

# Reference vehicle presets (editable by the farmer; never claimed as live carrier quotes)
VEHICLE_PRESETS = {
    "pickup_mini": {"label": "Mini Pickup (e.g. Chhota Hathi)", "default_rate_km": 18.0, "typical_cap_qtl": 15},
    "tractor_trolley": {"label": "Tractor Trolley", "default_rate_km": 28.0, "typical_cap_qtl": 40},
    "tempo_lcv": {"label": "Tempo / LCV", "default_rate_km": 35.0, "typical_cap_qtl": 60},
    "truck_hcv": {"label": "Heavy Truck", "default_rate_km": 55.0, "typical_cap_qtl": 150},
}


class SellCompareReq(BaseModel):
    crop_slug: str = "groundnut"
    quantity_value: float = Field(gt=0, le=50000)
    quantity_unit: str = Field(default="quintal", pattern="^(quintal|man_20kg)$")
    origin_district_id: int
    transport_rate_per_km_inr: float = Field(default=28.0, ge=0, le=500)
    vehicle_type: str = Field(default="tractor_trolley")
    round_trip: bool = True
    storage_months: float = Field(default=0.0, ge=0, le=12)
    storage_cost_per_qtl_month_inr: float = Field(default=14.0, ge=0, le=500)
    price_unit: str = Field(default="quintal", pattern="^(quintal|man_20kg)$")
    search: Optional[str] = None
    lang: str = "en"


@router.get("/vehicles")
def list_vehicle_presets():
    return envelope(
        [{"code": k, **v} for k, v in VEHICLE_PRESETS.items()],
        data_source=DataSource.VERIFIED_STATIC,
        note="Reference estimates only — confirm local freight quotes before booking.",
    )


@router.post("/compare")
def compare_selling_options(payload: SellCompareReq, db: Session = Depends(get_db)):
    lc = normalize_lang(payload.lang)
    crop = db.query(Crop).filter(Crop.slug == payload.crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")
    origin = db.query(District).filter(District.id == payload.origin_district_id).first()
    if not origin:
        raise HTTPException(status_code=404, detail="Origin district not found.")

    qty_qtl = payload.quantity_value / 5.0 if payload.quantity_unit == "man_20kg" else payload.quantity_value
    mandis = db.query(Mandi).join(District).all()
    term = (payload.search or "").strip().lower()

    options = []
    any_demo = False
    latest_date_overall = None
    for m in mandis:
        m_name = pick_i18n(m.name_en, m.name_hi, m.name_gu, lc)
        d_name = pick_i18n(m.district.name_en, m.district.name_hi, m.district.name_gu, lc)
        if term and term not in f"{m.name_en} {m.name_gu} {m.name_hi} {m.district.name_en} {m.taluka}".lower():
            continue

        latest = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == crop.id, MandiPrice.mandi_id == m.id)
            .order_by(desc(MandiPrice.price_date))
            .first()
        )
        if not latest:
            continue
        if latest.data_source == DataSource.DEMO_SNAPSHOT.value:
            any_demo = True
        if latest_date_overall is None or latest.price_date > latest_date_overall:
            latest_date_overall = latest.price_date

        dist_km = max(3.0, estimated_road_distance_km(origin.center_lat, origin.center_lng, m.latitude, m.longitude))
        trip_km = dist_km * (2.0 if payload.round_trip else 1.0)
        transport_cost = trip_km * payload.transport_rate_per_km_inr

        gross_revenue = qty_qtl * latest.modal_price_inr
        market_fee = gross_revenue * ((m.market_fee_pct + m.commission_pct) / 100.0)
        handling_cost = qty_qtl * m.handling_inr_per_qtl
        storage_cost = qty_qtl * payload.storage_months * payload.storage_cost_per_qtl_month_inr
        total_deductions = transport_cost + market_fee + handling_cost + storage_cost
        net_profit = gross_revenue - total_deductions
        net_per_qtl = net_profit / qty_qtl if qty_qtl > 0 else 0.0

        options.append(
            {
                "mandi_id": m.id,
                "mandi_name": m_name,
                "district_name": d_name,
                "latitude": m.latitude,
                "longitude": m.longitude,
                "distance_km_one_way": dist_km,
                "price_date": latest.price_date.isoformat(),
                "modal_price_qtl_inr": round(latest.modal_price_inr, 2),
                "modal_price_display": convert_price_from_quintal(latest.modal_price_inr, payload.price_unit),
                "gross_revenue_inr": round(gross_revenue, 0),
                "transport_cost_inr": round(transport_cost, 0),
                "market_fee_and_commission_inr": round(market_fee, 0),
                "handling_cost_inr": round(handling_cost, 0),
                "storage_cost_inr": round(storage_cost, 0),
                "total_deductions_inr": round(total_deductions, 0),
                "net_realization_inr": round(net_profit, 0),
                "net_per_qtl_inr": round(net_per_qtl, 2),
                "net_per_display_unit": convert_price_from_quintal(net_per_qtl, payload.price_unit),
                "is_enam_enabled": m.is_enam_enabled,
                "data_source": latest.data_source,
            }
        )

    options.sort(key=lambda x: x["net_realization_inr"], reverse=True)
    if len(options) >= 2:
        best_net = options[0]["net_realization_inr"]
        for opt in options:
            opt["diff_vs_best_inr"] = round(opt["net_realization_inr"] - best_net, 0)

    return envelope(
        {
            "crop_slug": crop.slug,
            "crop_name": pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lc),
            "origin": {
                "district_id": origin.id,
                "name": pick_i18n(origin.name_en, origin.name_hi, origin.name_gu, lc),
                "lat": origin.center_lat,
                "lng": origin.center_lng,
            },
            "quantity_qtl": round(qty_qtl, 2),
            "vehicle_type": payload.vehicle_type,
            "price_unit": payload.price_unit,
            "recommended_mandi": options[0] if options else None,
            "options": options,
            "distance_note": "Road distances approximated via Haversine × 1.28 factor. Verify fuel/freight quotes locally.",
        },
        data_source=DataSource.DEMO_SNAPSHOT if any_demo else DataSource.LIVE_API,
        as_of=latest_date_overall.isoformat() if latest_date_overall else None,
        is_simulated=any_demo,
        lang=lc,
    )


@router.post("/transport-cost")
def calculate_transport_cost(
    origin_district_id: int,
    destination_mandi_id: int,
    quantity_value: float = Query(gt=0, le=50000),
    quantity_unit: str = Query("quintal", pattern="^(quintal|man_20kg)$"),
    vehicle_type: str = Query("tractor_trolley"),
    rate_per_km_inr: Optional[float] = Query(None, ge=0, le=500),
    crop_slug: Optional[str] = Query(None),
    round_trip: bool = Query(True),
    db: Session = Depends(get_db),
):
    origin = db.query(District).filter(District.id == origin_district_id).first()
    if not origin:
        raise HTTPException(status_code=404, detail="Origin district not found.")
    mandi = db.query(Mandi).filter(Mandi.id == destination_mandi_id).first()
    if not mandi:
        raise HTTPException(status_code=404, detail="Destination mandi not found.")

    preset = VEHICLE_PRESETS.get(vehicle_type, VEHICLE_PRESETS["tractor_trolley"])
    used_rate = rate_per_km_inr if rate_per_km_inr is not None else preset["default_rate_km"]

    qty_qtl = quantity_value / 5.0 if quantity_unit == "man_20kg" else quantity_value
    one_way_km = max(3.0, estimated_road_distance_km(origin.center_lat, origin.center_lng, mandi.latitude, mandi.longitude))
    total_km = round(one_way_km * (2.0 if round_trip else 1.0), 1)
    transport_cost = round(total_km * used_rate, 2)
    handling_cost = round(qty_qtl * mandi.handling_inr_per_qtl, 2)
    total_logistics = round(transport_cost + handling_cost, 2)

    est_gross = None
    est_market_fee = None
    est_net_selling = None
    price_date = None
    price_source = DataSource.MODEL_ESTIMATE
    if crop_slug:
        crop = db.query(Crop).filter(Crop.slug == crop_slug).first()
        if crop:
            latest = (
                db.query(MandiPrice)
                .filter(MandiPrice.crop_id == crop.id, MandiPrice.mandi_id == mandi.id)
                .order_by(desc(MandiPrice.price_date))
                .first()
            )
            if latest:
                est_gross = round(qty_qtl * latest.modal_price_inr, 2)
                est_market_fee = round(est_gross * ((mandi.market_fee_pct + mandi.commission_pct) / 100.0), 2)
                est_net_selling = round(est_gross - total_logistics - est_market_fee, 2)
                price_date = latest.price_date.isoformat()
                price_source = DataSource.DEMO_SNAPSHOT if latest.data_source == DataSource.DEMO_SNAPSHOT.value else DataSource.LIVE_API

    return envelope(
        {
            "origin_district": origin.name_en,
            "destination_mandi": mandi.name_en,
            "vehicle_type": vehicle_type,
            "vehicle_label": preset["label"],
            "typical_capacity_qtl": preset["typical_cap_qtl"],
            "distance_one_way_km": one_way_km,
            "billed_distance_km": total_km,
            "round_trip": round_trip,
            "rate_per_km_inr": used_rate,
            "quantity_qtl": round(qty_qtl, 2),
            "transport_cost_inr": transport_cost,
            "handling_cost_inr": handling_cost,
            "total_logistics_cost_inr": total_logistics,
            "cost_per_qtl_inr": round(total_logistics / qty_qtl, 2),
            "cost_per_man_20kg_inr": round((total_logistics / qty_qtl) / 5.0, 2),
            "est_gross_revenue_inr": est_gross,
            "est_market_fee_inr": est_market_fee,
            "est_net_selling_amount_inr": est_net_selling,
            "price_date": price_date,
            "note": "Road distance approximated via Haversine × 1.28 factor. Verify actual vehicle availability & freight quotes locally.",
        },
        data_source=price_source,
        as_of=price_date,
        is_simulated=(price_source != DataSource.LIVE_API),
    )


@router.get("/storage")
def list_storage(
    district_id: Optional[int] = None,
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    q = db.query(StorageFacility)
    if district_id:
        q = q.filter(StorageFacility.district_id == district_id)
    rows = q.all()
    data = [
        {
            "id": s.id,
            "name": pick_i18n(s.name_en, s.name_hi, s.name_gu, lc),
            "facility_type": s.facility_type,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "capacity_mt": s.capacity_mt,
            "cost_inr_per_qtl_month": s.cost_inr_per_qtl_month,
            "suitable_crops": s.suitable_crops,
            "contact_phone": s.contact_phone,
            "source": s.verified_source,
        }
        for s in rows
    ]
    return envelope(data, data_source=DataSource.DEMO_SNAPSHOT, is_simulated=True, lang=lc)


@router.get("/buyers")
def list_buyers(
    crop_slug: Optional[str] = None,
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    rows = db.query(Buyer).all()
    data = []
    for b in rows:
        if crop_slug and crop_slug not in (b.crops_bought or []):
            continue
        data.append(
            {
                "id": b.id,
                "name": pick_i18n(b.name_en, b.name_hi, b.name_gu, lc),
                "buyer_type": b.buyer_type,
                "crops_bought": b.crops_bought,
                "latitude": b.latitude,
                "longitude": b.longitude,
                "contact_phone": b.contact_phone,
                "verified_status": b.verified_status,
                "notes": pick_json_i18n(b.notes_i18n, lc, ""),
            }
        )
    return envelope(data, data_source=DataSource.DEMO_SNAPSHOT, is_simulated=True, lang=lc)
