from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n, pick_json_i18n
from app.core.security import get_current_user
from app.db.models import Crop, District, MarketPrice, Reminder, User
from app.db.session import get_db
from app.integrations.weather_client import get_district_weather
from app.services.risk_engine import evaluate_weather_risks

router = APIRouter(prefix="/risk", tags=["Risk Alert System"])


class ReminderCreateReq(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    category: str = Field(
        default="custom",
        pattern="^(irrigation|fertilizer|spray|soil_test|harvest|insurance_deadline|scheme_deadline|custom)$",
    )
    due_date: date
    notes: Optional[str] = Field(default=None, max_length=255)


class ReminderPatchReq(BaseModel):
    status: str = Field(pattern="^(pending|done|snoozed)$")


@router.get("/weather")
def get_weather(
    district_id: Optional[int] = None,
    refresh: bool = Query(False),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    district = (
        db.query(District).filter(District.id == district_id).first()
        if district_id
        else db.query(District).filter(District.slug == "rajkot").first()
    )
    if not district:
        raise HTTPException(status_code=404, detail="District not found.")

    obs, src, as_of = get_district_weather(db, district, force_refresh=refresh)
    raw_alerts = evaluate_weather_risks(obs, src)

    daily = [
        {
            "date": o.obs_date.isoformat(),
            "temp_min_c": round(o.temp_min_c, 1),
            "temp_max_c": round(o.temp_max_c, 1),
            "humidity_pct": round(o.humidity_pct, 0),
            "rainfall_mm": round(o.rainfall_mm, 1),
            "rain_probability_pct": round(o.rain_probability_pct, 0),
            "wind_kmph": round(o.wind_kmph, 1),
            "weather_code": o.weather_code,
        }
        for o in obs
    ]
    alerts = [
        {
            "alert_type": a["alert_type"],
            "category": a.get("category", "disease" if "fungal" in a["alert_type"] else "weather"),
            "severity": a["severity"],
            "metric": a["metric"],
            "title": pick_json_i18n(a["title"], lc, ""),
            "message": pick_json_i18n(a["message"], lc, ""),
            "action": pick_json_i18n(a["action"], lc, ""),
            "source_tag": a["source_tag"],
        }
        for a in raw_alerts
    ]

    # Market price fluctuation alerts from DB prices
    for slug in ("groundnut", "cotton", "cumin", "wheat"):
        crop = db.query(Crop).filter(Crop.slug == slug).first()
        if not crop:
            continue
        p_rows = (
            db.query(MarketPrice)
            .filter(MarketPrice.crop_id == crop.id)
            .order_by(desc(MarketPrice.price_date))
            .limit(30)
            .all()
        )
        if len(p_rows) >= 14:
            latest_p = p_rows[0].modal_price_inr
            week_ago_p = p_rows[min(7, len(p_rows) - 1)].modal_price_inr
            if week_ago_p > 0:
                chg = (latest_p / week_ago_p - 1.0) * 100.0
                if abs(chg) >= 4.0:
                    c_name = pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lc)
                    title_map = {
                        "en": f"{c_name} Price Fluctuation Watch",
                        "gu": f"{c_name} ભાવમાં વધ-ઘટ ચેતવણી",
                        "hi": f"{c_name} भाव उतार-चढ़ाव चेतावनी",
                    }
                    dir_en = "rose" if chg > 0 else "dropped"
                    dir_gu = "વધ્યો" if chg > 0 else "ઘટ્યો"
                    dir_hi = "बढ़ा" if chg > 0 else "गिरा"
                    msg_map = {
                        "en": f"Recent {c_name} modal price {dir_en} by {abs(chg):.1f}% over recent trading days (Source: {p_rows[0].data_source}).",
                        "gu": f"છેલ્લા દિવસોમાં {c_name} ના ભાવ {abs(chg):.1f}% {dir_gu} છે (સ્ત્રોત: {p_rows[0].data_source}).",
                        "hi": f"हाल के दिनों में {c_name} का भाव {abs(chg):.1f}% {dir_hi} है (स्रोत: {p_rows[0].data_source}).",
                    }
                    act_map = {
                        "en": "Compare net profit across nearby APMCs in Smart Selling before finalizing sale.",
                        "gu": "વેચાણ પહેલા સ્માર્ટ વેચાણમાં નજીકના યાર્ડના ચોખ્ખા નફાની સરખામણી કરો.",
                        "hi": "बिक्री से पहले स्मार्ट बिक्री में नजदीकी मंडियों के शुद्ध लाभ की तुलना करें।",
                    }
                    alerts.append(
                        {
                            "alert_type": "price_fluctuation",
                            "category": "market",
                            "severity": "advisory" if chg > 0 else "warning",
                            "metric": f"{chg:+.1f}% (7d)",
                            "title": title_map[lc],
                            "message": msg_map[lc],
                            "action": act_map[lc],
                            "source_tag": p_rows[0].data_source,
                        }
                    )

    return envelope(
        {
            "district": {
                "id": district.id,
                "name": pick_i18n(district.name_en, district.name_hi, district.name_gu, lc),
                "agro_climatic_zone": district.agro_climatic_zone,
            },
            "weather_provider": {
                "primary": "Open-Meteo API (live, no key required)",
                "official_imd_portal": "https://mausam.imd.gov.in/",
                "note": "Check official IMD district bulletins for statutory severe weather warnings.",
            },
            "daily": daily,
            "alerts": alerts,
        },
        data_source=src,
        as_of=as_of,
        is_simulated=(src == DataSource.DEMO_SNAPSHOT),
        lang=lc,
        note=(
            "7-day forecast fetched from Open-Meteo API."
            if src in (DataSource.LIVE_API, DataSource.CACHED_LIVE)
            else "Offline fallback seasonal weather snapshot."
        ),
    )


@router.get("/reminders")
def list_reminders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Reminder)
        .filter(Reminder.owner_id == user.id)
        .order_by(Reminder.status.desc(), Reminder.due_date.asc())
        .all()
    )
    data = [
        {
            "id": r.id,
            "title": r.title,
            "category": r.category,
            "due_date": r.due_date.isoformat(),
            "status": r.status,
            "notes": r.notes,
        }
        for r in rows
    ]
    return envelope(data, data_source=DataSource.USER_INPUT)


@router.post("/reminders", status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: ReminderCreateReq,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = Reminder(
        owner_id=user.id,
        title=payload.title.strip(),
        category=payload.category,
        due_date=payload.due_date,
        notes=payload.notes,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return envelope(
        {
            "id": r.id,
            "title": r.title,
            "category": r.category,
            "due_date": r.due_date.isoformat(),
            "status": r.status,
            "notes": r.notes,
        },
        data_source=DataSource.USER_INPUT,
    )


@router.patch("/reminders/{reminder_id}")
def update_reminder(
    reminder_id: str,
    payload: ReminderPatchReq,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.query(Reminder).filter(Reminder.id == reminder_id, Reminder.owner_id == user.id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    r.status = payload.status
    db.commit()
    return envelope({"id": r.id, "status": r.status}, data_source=DataSource.USER_INPUT)


@router.delete("/reminders/{reminder_id}")
def delete_reminder(
    reminder_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.query(Reminder).filter(Reminder.id == reminder_id, Reminder.owner_id == user.id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    db.delete(r)
    db.commit()
    return envelope({"deleted": True, "id": reminder_id}, data_source=DataSource.USER_INPUT)

