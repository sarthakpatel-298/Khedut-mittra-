from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n
from app.core.security import get_current_user
from app.db.models import Crop, ExpenseEntry, FarmPlan, RevenueEntry, User
from app.db.session import get_db
from app.services.economics_calc import calculate_financial_metrics
from app.services.units import convert_price_to_quintal, to_hectares

router = APIRouter(prefix="/economics", tags=["Farm Economics Manager"])


class ScenarioItem(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    area_value: float = Field(gt=0, le=5000)
    area_unit: str = Field(default="bigha_saurashtra", pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$")
    total_cost_inr: float = Field(ge=0, le=100_000_000)
    expected_yield_qtl_per_ha: float = Field(gt=0, le=200)
    expected_price_value: float = Field(gt=0, le=500_000)
    price_unit: str = Field(default="quintal", pattern="^(quintal|man_20kg)$")


class CompareReq(BaseModel):
    scenarios: list[ScenarioItem] = Field(min_length=1, max_length=4)


class PlanCreateReq(BaseModel):
    crop_id: int
    title: str = Field(min_length=2, max_length=120)
    season: str = Field(pattern="^(kharif|rabi|zaid)$")
    year: int = Field(ge=2020, le=2035)
    area_value: float = Field(gt=0, le=5000)
    area_unit: str = Field(default="bigha_saurashtra", pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$")
    expected_yield_qtl_per_ha: float = Field(gt=0, le=200)
    expected_price_inr_per_qtl: float = Field(gt=0, le=500_000)
    notes: Optional[str] = None
    initial_expenses: Optional[dict[str, float]] = None


class PlanPatchReq(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    season: Optional[str] = Field(default=None, pattern="^(kharif|rabi|zaid)$")
    area_value: Optional[float] = Field(default=None, gt=0, le=5000)
    area_unit: Optional[str] = Field(
        default=None, pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$"
    )
    expected_yield_qtl_per_ha: Optional[float] = Field(default=None, gt=0, le=200)
    expected_price_inr_per_qtl: Optional[float] = Field(default=None, gt=0, le=500_000)
    status: Optional[str] = Field(default=None, pattern="^(draft|active|harvested|archived)$")
    notes: Optional[str] = None


class ExpenseCreateReq(BaseModel):
    category: str = Field(
        pattern="^(seed|fertilizer|pesticide|labor|irrigation|machinery_rent|transport|storage|insurance|other)$"
    )
    amount_inr: float = Field(gt=0, le=50_000_000)
    entry_date: Optional[date] = None
    quantity_note: Optional[str] = Field(default=None, max_length=80)
    description: Optional[str] = Field(default=None, max_length=255)


class ExpensePatchReq(BaseModel):
    category: Optional[str] = Field(
        default=None,
        pattern="^(seed|fertilizer|pesticide|labor|irrigation|machinery_rent|transport|storage|insurance|other)$",
    )
    amount_inr: Optional[float] = Field(default=None, gt=0, le=50_000_000)
    entry_date: Optional[date] = None
    description: Optional[str] = Field(default=None, max_length=255)


class RevenueCreateReq(BaseModel):
    sale_date: Optional[date] = None
    quantity_qtl: float = Field(gt=0, le=50_000)
    price_per_qtl_inr: float = Field(gt=0, le=500_000)
    deductions_inr: float = Field(default=0.0, ge=0, le=5_000_000)
    notes: Optional[str] = Field(default=None, max_length=255)


def _compute_plan_summary(plan: FarmPlan, lc: str) -> dict:
    metrics = calculate_financial_metrics(
        area_hectares=plan.area_hectares,
        expenses=[(e.category, e.amount_inr) for e in plan.expenses],
        estimated_yield_qtl_per_ha=plan.expected_yield_qtl_per_ha,
        expected_price_inr_per_qtl=plan.expected_price_inr_per_qtl,
        actual_revenues_inr=[r.net_amount_inr for r in plan.revenues],
    )
    return {
        "id": plan.id,
        "title": plan.title,
        "crop_id": plan.crop_id,
        "crop_slug": plan.crop.slug,
        "crop_name": pick_i18n(plan.crop.name_en, plan.crop.name_hi, plan.crop.name_gu, lc),
        "season": plan.season,
        "year": plan.year,
        "status": plan.status,
        "is_scenario": plan.is_scenario,
        "expected_yield_qtl_per_ha": plan.expected_yield_qtl_per_ha,
        "expected_price_inr_per_qtl": plan.expected_price_inr_per_qtl,
        "notes": plan.notes,
        **metrics,
        "expenses": [
            {
                "id": e.id,
                "category": e.category,
                "amount_inr": e.amount_inr,
                "entry_date": e.entry_date.isoformat(),
                "description": e.description,
                "quantity_note": e.quantity_note,
            }
            for e in sorted(plan.expenses, key=lambda x: x.entry_date, reverse=True)
        ],
        "revenues": [
            {
                "id": r.id,
                "sale_date": r.sale_date.isoformat(),
                "quantity_qtl": r.quantity_qtl,
                "price_per_qtl_inr": r.price_per_qtl_inr,
                "gross_amount_inr": r.gross_amount_inr,
                "deductions_inr": r.deductions_inr,
                "net_amount_inr": r.net_amount_inr,
                "notes": r.notes,
            }
            for r in sorted(plan.revenues, key=lambda x: x.sale_date, reverse=True)
        ],
    }


@router.post("/compare")
def compare_scenarios(payload: CompareReq):
    """Stateless crop profit/loss, cost/acre, margin, ROI & break-even scenario comparator."""
    results = []
    for s in payload.scenarios:
        area_ha = to_hectares(s.area_value, s.area_unit)
        price_qtl = convert_price_to_quintal(s.expected_price_value, s.price_unit)
        m = calculate_financial_metrics(
            area_hectares=area_ha,
            expenses=[("total", s.total_cost_inr)],
            estimated_yield_qtl_per_ha=s.expected_yield_qtl_per_ha,
            expected_price_inr_per_qtl=price_qtl,
        )
        results.append(
            {
                "label": s.label,
                "area_hectares": m["area_hectares"],
                "area_acres": m["area_acres"],
                "total_yield_qtl": m["estimated_total_qtl"],
                "price_per_qtl_inr": round(price_qtl, 2),
                "total_cost_inr": m["total_expense_inr"],
                "cost_per_acre_inr": m["cost_per_acre_inr"],
                "gross_revenue_inr": m["estimated_revenue_inr"],
                "net_profit_inr": m["net_profit_inr"],
                "profit_per_ha_inr": round(m["net_profit_inr"] / area_ha, 2) if area_ha > 0 else 0.0,
                "profit_margin_pct": m["profit_margin_pct"],
                "roi_pct": m["roi_pct"],
                "breakeven_price_qtl_inr": m["breakeven_price_qtl_inr"],
                "breakeven_price_man_inr": m["breakeven_price_man_inr"],
            }
        )
    results.sort(key=lambda x: x["net_profit_inr"], reverse=True)
    return envelope(
        {"scenarios": results, "best_scenario": results[0]["label"] if results else None},
        data_source=DataSource.USER_INPUT,
        is_simulated=True,
    )


@router.get("/plans")
def list_plans(
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    plans = (
        db.query(FarmPlan)
        .filter(FarmPlan.owner_id == user.id)
        .order_by(FarmPlan.created_at.desc())
        .all()
    )
    return envelope([_compute_plan_summary(p, lc) for p in plans], data_source=DataSource.USER_INPUT, lang=lc)


@router.post("/plans", status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreateReq,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    crop = db.query(Crop).filter(Crop.id == payload.crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")
    plan = FarmPlan(
        owner_id=user.id,
        crop_id=crop.id,
        title=payload.title.strip(),
        season=payload.season,
        year=payload.year,
        area_hectares=to_hectares(payload.area_value, payload.area_unit),
        expected_yield_qtl_per_ha=payload.expected_yield_qtl_per_ha,
        expected_price_inr_per_qtl=payload.expected_price_inr_per_qtl,
        notes=payload.notes,
        is_scenario=False,
    )
    db.add(plan)
    db.flush()
    if payload.initial_expenses:
        allowed = {"seed", "fertilizer", "pesticide", "labor", "irrigation", "machinery_rent", "transport", "storage", "insurance", "other"}
        for cat, amt in payload.initial_expenses.items():
            if cat in allowed and amt and amt > 0:
                db.add(
                    ExpenseEntry(
                        owner_id=user.id,
                        farm_plan_id=plan.id,
                        category=cat,
                        amount_inr=float(amt),
                        entry_date=date.today(),
                        description=f"Initial {cat.replace('_', ' ')} expense",
                    )
                )
    db.commit()
    db.refresh(plan)
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.get("/plans/{plan_id}/summary")
def get_plan_summary(
    plan_id: str,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id, FarmPlan.owner_id == user.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.patch("/plans/{plan_id}")
def update_plan(
    plan_id: str,
    payload: PlanPatchReq,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id, FarmPlan.owner_id == user.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    data = payload.model_dump(exclude_unset=True)
    if "area_value" in data and data["area_value"] is not None:
        unit = data.get("area_unit") or "hectare"
        plan.area_hectares = to_hectares(data["area_value"], unit)
    for k in ("title", "season", "expected_yield_qtl_per_ha", "expected_price_inr_per_qtl", "status", "notes"):
        if k in data and data[k] is not None:
            setattr(plan, k, data[k])
    db.commit()
    db.refresh(plan)
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.delete("/plans/{plan_id}")
def delete_plan(plan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id, FarmPlan.owner_id == user.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    db.delete(plan)
    db.commit()
    return envelope({"deleted": True, "id": plan_id}, data_source=DataSource.USER_INPUT)


@router.post("/plans/{plan_id}/expenses", status_code=status.HTTP_201_CREATED)
def add_expense(
    plan_id: str,
    payload: ExpenseCreateReq,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id, FarmPlan.owner_id == user.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    entry = ExpenseEntry(
        owner_id=user.id,
        farm_plan_id=plan.id,
        category=payload.category,
        amount_inr=payload.amount_inr,
        entry_date=payload.entry_date or date.today(),
        quantity_note=payload.quantity_note,
        description=payload.description,
    )
    db.add(entry)
    db.commit()
    db.refresh(plan)
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.patch("/plans/{plan_id}/expenses/{expense_id}")
def update_expense(
    plan_id: str,
    expense_id: str,
    payload: ExpensePatchReq,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    entry = (
        db.query(ExpenseEntry)
        .filter(
            ExpenseEntry.id == expense_id,
            ExpenseEntry.farm_plan_id == plan_id,
            ExpenseEntry.owner_id == user.id,
        )
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Expense entry not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(entry, k, v)
    db.commit()
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id).first()
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.delete("/plans/{plan_id}/expenses/{expense_id}")
def delete_expense(
    plan_id: str,
    expense_id: str,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    entry = (
        db.query(ExpenseEntry)
        .filter(
            ExpenseEntry.id == expense_id,
            ExpenseEntry.farm_plan_id == plan_id,
            ExpenseEntry.owner_id == user.id,
        )
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Expense entry not found.")
    db.delete(entry)
    db.commit()
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id).first()
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.post("/plans/{plan_id}/revenues", status_code=status.HTTP_201_CREATED)
def add_revenue(
    plan_id: str,
    payload: RevenueCreateReq,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id, FarmPlan.owner_id == user.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    gross = payload.quantity_qtl * payload.price_per_qtl_inr
    net = max(0.0, gross - payload.deductions_inr)
    rev = RevenueEntry(
        owner_id=user.id,
        farm_plan_id=plan.id,
        sale_date=payload.sale_date or date.today(),
        quantity_qtl=payload.quantity_qtl,
        price_per_qtl_inr=payload.price_per_qtl_inr,
        gross_amount_inr=gross,
        deductions_inr=payload.deductions_inr,
        net_amount_inr=net,
        notes=payload.notes,
    )
    db.add(rev)
    db.commit()
    db.refresh(plan)
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)


@router.delete("/plans/{plan_id}/revenues/{revenue_id}")
def delete_revenue(
    plan_id: str,
    revenue_id: str,
    lang: str = Query("en"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    rev = (
        db.query(RevenueEntry)
        .filter(
            RevenueEntry.id == revenue_id,
            RevenueEntry.farm_plan_id == plan_id,
            RevenueEntry.owner_id == user.id,
        )
        .first()
    )
    if not rev:
        raise HTTPException(status_code=404, detail="Revenue entry not found.")
    db.delete(rev)
    db.commit()
    plan = db.query(FarmPlan).filter(FarmPlan.id == plan_id).first()
    return envelope(_compute_plan_summary(plan, lc), data_source=DataSource.USER_INPUT, lang=lc)
