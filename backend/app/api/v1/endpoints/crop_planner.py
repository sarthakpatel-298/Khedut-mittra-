from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n, pick_json_i18n
from app.core.security import get_current_user, get_optional_user
from app.db.models import (
    Crop,
    CropProfile,
    CropRecommendationLog,
    District,
    MandiPrice,
    User,
)
from app.db.session import get_db
from app.ml_adapters.crop_adapter import WATER_ORD, crop_adapter
from app.services.units import to_hectares

router = APIRouter(prefix="/crop-planner", tags=["Smart Crop Planner"])


class RecommendReq(BaseModel):
    district_id: int
    soil_type: str = Field(
        pattern="^(medium_black|deep_black|sandy_loam|clay_loam|alluvial|saline|red)$"
    )
    season: str = Field(pattern="^(kharif|rabi|zaid)$")
    water_availability: str = Field(pattern="^(low|medium|high)$")
    area_value: float = Field(gt=0, le=5000)
    area_unit: str = Field(default="bigha_saurashtra", pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$")
    budget_inr: float = Field(ge=1000, le=50_000_000)
    # Optional Soil Health Card & environmental lab measurements (imputed inside ML pipeline if omitted)
    soil_ph: Optional[float] = Field(default=None, ge=3.5, le=10.5)
    nitrogen: Optional[float] = Field(default=None, ge=0, le=400)
    phosphorus: Optional[float] = Field(default=None, ge=0, le=250)
    potassium: Optional[float] = Field(default=None, ge=0, le=350)
    rainfall_mm: Optional[float] = Field(default=None, ge=0, le=4000)
    temperature_c: Optional[float] = Field(default=None, ge=0, le=52)
    humidity_pct: Optional[float] = Field(default=None, ge=5, le=100)
    lang: str = Field(default="en")


@router.post("/recommend")
def recommend_crops(
    payload: RecommendReq,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(payload.lang)
    district = db.query(District).filter(District.id == payload.district_id).first()
    if not district:
        raise HTTPException(status_code=404, detail="Selected district not found.")

    area_ha = to_hectares(payload.area_value, payload.area_unit)
    budget_per_ha = payload.budget_inr / max(area_ha, 0.05)
    used_rainfall = payload.rainfall_mm if payload.rainfall_mm is not None else district.avg_rainfall_mm

    # Get ML probabilities from trained 13-feature Gujarat suitability ranker
    ml_probs = crop_adapter.predict_proba_map(
        district_slug=district.slug,
        soil_type=payload.soil_type,
        season=payload.season,
        water_tier=payload.water_availability,
        avg_rainfall_mm=used_rainfall,
        budget_per_ha=budget_per_ha,
        land_area_ha=area_ha,
        soil_ph=payload.soil_ph,
        nitrogen=payload.nitrogen,
        phosphorus=payload.phosphorus,
        potassium=payload.potassium,
        temp_avg_c=payload.temperature_c,
        humidity_pct=payload.humidity_pct,
    )

    crops = db.query(Crop).join(CropProfile).all()
    ranked = []
    avail_w = WATER_ORD[payload.water_availability]

    for c in crops:
        p = c.profile
        if not p:
            continue

        # Latest price anchor (DB modal average or MSP fallback)
        latest_price_row = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == c.id)
            .order_by(desc(MandiPrice.price_date))
            .first()
        )
        ref_price_qtl = (
            float(latest_price_row.modal_price_inr)
            if latest_price_row
            else float(c.msp_inr_quintal or 3000.0)
        )

        reasons_en, reasons_gu, reasons_hi = [], [], []
        warnings_en, warnings_gu, warnings_hi = [], [], []
        rule_score = 50.0

        # Season fit (strong constraint)
        if payload.season in c.primary_seasons:
            rule_score += 22.0
            reasons_en.append(f"Ideal for {payload.season.title()} sowing window")
            reasons_gu.append(f"{payload.season.title()} ઋતુ માટે યોગ્ય પાક")
            reasons_hi.append(f"{payload.season.title()} मौसम के लिए उपयुक्त")
        else:
            rule_score -= 40.0
            warnings_en.append(f"Not normally sown in {payload.season.title()} season")
            warnings_gu.append(f"સામાન્ય રીતે {payload.season.title()} ઋતુમાં વાવણી થતી નથી")
            warnings_hi.append(f"सामान्यतः {payload.season.title()} मौसम में नहीं बोई जाती")

        # Soil fit
        if payload.soil_type in p.suitable_soils:
            rule_score += 14.0
            reasons_en.append("Well-suited to selected soil type")
            reasons_gu.append("પસંદ કરેલ જમીન પ્રકારને અનુકૂળ")
            reasons_hi.append("चयनित मिट्टी के प्रकार के अनुकूल")
        else:
            rule_score -= 10.0
            warnings_en.append("Sub-optimal soil match — consider soil testing")
            warnings_gu.append("જમીન સંપૂર્ણ અનુકૂળ નથી — જમીન ચકાસણી કરાવો")
            warnings_hi.append("मिट्टी पूरी तरह अनुकूल नहीं — मृदा परीक्षण कराएं")

        # Water fit
        need_w = WATER_ORD[p.water_tier]
        if avail_w >= need_w:
            rule_score += 10.0 if avail_w == need_w else 7.0
            reasons_en.append(f"{p.water_tier.title()} water requirement matches availability")
            reasons_gu.append(f"{p.water_tier.title()} પાણીની જરૂરિયાત ઉપલબ્ધતા મુજબ")
            reasons_hi.append(f"{p.water_tier.title()} पानी की जरूरत उपलब्धता से मेल खाती है")
        else:
            rule_score -= 22.0 * (need_w - avail_w)
            warnings_en.append("Water availability may be insufficient for full yield")
            warnings_gu.append("પૂરતા ઉત્પાદન માટે પાણી ઓછું પડી શકે")
            warnings_hi.append("पूर्ण उपज हेतु पानी कम पड़ सकता है")

        # Budget fit
        est_cost_low = p.est_cost_per_ha_low * area_ha
        est_cost_high = p.est_cost_per_ha_high * area_ha
        est_cost_mid = 0.5 * (est_cost_low + est_cost_high)
        if payload.budget_inr >= est_cost_mid:
            rule_score += 8.0
            reasons_en.append("Fits comfortably within your stated budget")
            reasons_gu.append("તમારા બજેટમાં સરળતાથી બેસે છે")
            reasons_hi.append("आपके निर्धारित बजट के अनुकूल")
        elif payload.budget_inr >= est_cost_low:
            rule_score += 2.0
            warnings_en.append("Budget is near minimum estimate — plan input costs carefully")
            warnings_gu.append("બજેટ ન્યૂનતમ ખર્ચની નજીક છે — ખર્ચનું ધ્યાન રાખો")
            warnings_hi.append("बजट न्यूनतम अनुमान के पास है — खर्च सावधानी से योजना बनाएं")
        else:
            rule_score -= 16.0
            warnings_en.append("Estimated cultivation cost exceeds your current budget")
            warnings_gu.append("અંદાજિત ખેતી ખર્ચ તમારા બજેટ કરતા વધુ છે")
            warnings_hi.append("अनुमानित खेती लागत आपके बजट से अधिक है")

        ml_prob = ml_probs.get(c.slug, 0.0)
        # Hybrid score: 65% deterministic agronomic rules + 35% ML ranker confidence bonus
        final_score = max(5.0, min(99.0, rule_score * 0.72 + (ml_prob * 100.0) * 0.55 + 12.0))
        if payload.season not in c.primary_seasons:
            final_score = min(final_score, 32.0)

        yield_low_total = p.est_yield_qtl_per_ha_low * area_ha
        yield_high_total = p.est_yield_qtl_per_ha_high * area_ha
        est_rev_low = yield_low_total * ref_price_qtl * 0.92
        est_rev_high = yield_high_total * ref_price_qtl * 1.04
        est_profit_low = est_rev_low - est_cost_high
        est_profit_high = est_rev_high - est_cost_low

        risk_level = (
            "low"
            if (len(warnings_en) == 0 and final_score >= 70)
            else ("medium" if final_score >= 48 else "high")
        )

        ranked.append(
            {
                "crop_id": c.id,
                "slug": c.slug,
                "name": pick_i18n(c.name_en, c.name_hi, c.name_gu, lc),
                "category": c.category,
                "suitability_score": round(final_score, 1),
                "ml_probability_pct": round(ml_prob * 100.0, 1),
                "risk_level": risk_level,
                "duration_days": f"{c.duration_days_min}–{c.duration_days_max}",
                "water_tier": p.water_tier,
                "sowing_window": pick_i18n(p.sowing_window_en, p.sowing_window_hi, p.sowing_window_gu, lc),
                "advisory": pick_json_i18n(p.advisory_i18n, lc, ""),
                "est_yield_qtl_low": round(yield_low_total, 1),
                "est_yield_qtl_high": round(yield_high_total, 1),
                "est_yield_per_ha_qtl": f"{p.est_yield_qtl_per_ha_low}–{p.est_yield_qtl_per_ha_high}",
                "est_cost_low_inr": round(est_cost_low, 0),
                "est_cost_high_inr": round(est_cost_high, 0),
                "est_revenue_low_inr": round(est_rev_low, 0),
                "est_revenue_high_inr": round(est_rev_high, 0),
                "est_profit_low_inr": round(est_profit_low, 0),
                "est_profit_high_inr": round(est_profit_high, 0),
                "reference_price_qtl_inr": round(ref_price_qtl, 2),
                "msp_inr_quintal": c.msp_inr_quintal,
                "reasons": reasons_gu if lc == "gu" else (reasons_hi if lc == "hi" else reasons_en),
                "warnings": warnings_gu if lc == "gu" else (warnings_hi if lc == "hi" else warnings_en),
                "season_match": payload.season in c.primary_seasons,
            }
        )

    ranked.sort(key=lambda x: x["suitability_score"], reverse=True)

    # Log recommendation
    db.add(
        CropRecommendationLog(
            user_id=user.id if user else None,
            input_snapshot={
                "district": district.slug,
                "soil_type": payload.soil_type,
                "season": payload.season,
                "water_availability": payload.water_availability,
                "area_ha": round(area_ha, 3),
                "budget_inr": payload.budget_inr,
            },
            recommendations=[{"slug": r["slug"], "score": r["suitability_score"]} for r in ranked[:4]],
            model_version=crop_adapter.version,
        )
    )
    db.commit()

    return envelope(
        {
            "area_hectares": round(area_ha, 3),
            "budget_per_ha_inr": round(budget_per_ha, 0),
            "district_name": pick_i18n(district.name_en, district.name_hi, district.name_gu, lc),
            "top_3": ranked[:3],
            "recommendations": ranked,
            "lab_inputs_provided": any(
                v is not None
                for v in (payload.soil_ph, payload.nitrogen, payload.phosphorus, payload.potassium, payload.humidity_pct)
            ),
            "model_metrics": crop_adapter.metadata.get("metrics"),
            "disclaimer": (
                "Hybrid ranking combines Saurashtra agronomic rules with an ML model trained on a "
                "synthetic rule-anchored benchmark. Validate with soil testing and KVK before large investments."
            ),
        },
        data_source=DataSource.MODEL_ESTIMATE,
        is_simulated=True,
        model_version=crop_adapter.version,
        lang=lc,
    )


@router.get("/history")
def recommendation_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CropRecommendationLog).filter(CropRecommendationLog.user_id == user.id)
    total = q.count()
    rows = (
        q.order_by(CropRecommendationLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    data = [
        {
            "id": r.id,
            "input_snapshot": r.input_snapshot,
            "recommendations": r.recommendations,
            "model_version": r.model_version,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
    total_pages = max(1, (total + page_size - 1) // page_size)
    return envelope(
        data,
        data_source=DataSource.USER_INPUT,
        pagination={"page": page, "page_size": page_size, "total": total, "total_pages": total_pages},
    )


@router.get("/crops/{slug}")
def get_crop_guide(slug: str, lang: str = Query("en"), db: Session = Depends(get_db)):
    lc = normalize_lang(lang)
    crop = db.query(Crop).filter(Crop.slug == slug).first()
    if not crop or not crop.profile:
        raise HTTPException(status_code=404, detail="Crop not found.")
    p = crop.profile
    return envelope(
        {
            "slug": crop.slug,
            "name": pick_i18n(crop.name_en, crop.name_hi, crop.name_gu, lc),
            "category": crop.category,
            "duration_days": f"{crop.duration_days_min}–{crop.duration_days_max}",
            "primary_seasons": crop.primary_seasons,
            "msp_inr_quintal": crop.msp_inr_quintal,
            "msp_year": crop.msp_year,
            "suitable_soils": p.suitable_soils,
            "water_need_mm": f"{p.water_need_mm_min}–{p.water_need_mm_max}",
            "water_tier": p.water_tier,
            "temp_range_c": f"{p.temp_min_c}–{p.temp_max_c}",
            "sowing_window": pick_i18n(p.sowing_window_en, p.sowing_window_hi, p.sowing_window_gu, lc),
            "advisory": pick_json_i18n(p.advisory_i18n, lc, ""),
        },
        data_source=DataSource.VERIFIED_STATIC,
        lang=lc,
    )

