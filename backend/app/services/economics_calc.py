from __future__ import annotations

from typing import Iterable

from app.services.units import from_hectares

EXPENSE_CATEGORIES = (
    "seed",
    "fertilizer",
    "pesticide",
    "labor",
    "irrigation",
    "machinery_rent",
    "transport",
    "storage",
    "insurance",
    "other",
)


def calculate_financial_metrics(
    *,
    area_hectares: float,
    expenses: Iterable[tuple[str, float]],
    estimated_yield_qtl_per_ha: float,
    expected_price_inr_per_qtl: float,
    actual_revenues_inr: Iterable[float] = (),
) -> dict:
    """
    Pure, deterministic farm economics calculation engine.
    Explicitly separates ACTUAL logged records from ESTIMATED projections.

    Formulas:
      Total Cost = Sum of all expenses
      Revenue = Production × Selling Price
      Net Profit = Revenue - Total Cost
      Cost per acre = Total Cost / Area (acres)
      Break-even selling price = Total Cost / Production
      Profit margin (%) = (Net Profit / Revenue) × 100
      ROI (%) = (Net Profit / Total Cost) × 100
    """
    breakdown: dict[str, float] = {}
    total_cost = 0.0
    for cat, amt in expenses:
        val = float(amt)
        total_cost += val
        breakdown[cat] = round(breakdown.get(cat, 0.0) + val, 2)

    area_acres = from_hectares(max(0.0, float(area_hectares)), "acre")
    estimated_production_qtl = max(0.0, float(area_hectares)) * max(0.0, float(estimated_yield_qtl_per_ha))
    estimated_revenue = estimated_production_qtl * max(0.0, float(expected_price_inr_per_qtl))
    estimated_profit = estimated_revenue - total_cost

    actual_rev_list = [float(r) for r in actual_revenues_inr]
    actual_revenue = sum(actual_rev_list)
    has_actual_revenue = len(actual_rev_list) > 0 and actual_revenue > 0
    actual_profit = actual_revenue - total_cost if has_actual_revenue else None

    effective_revenue = actual_revenue if has_actual_revenue else estimated_revenue
    net_profit = effective_revenue - total_cost

    cost_per_acre = (total_cost / area_acres) if area_acres > 0 else 0.0
    cost_per_bigha = (total_cost / from_hectares(area_hectares, "bigha_saurashtra")) if area_hectares > 0 else 0.0
    breakeven_price_qtl = (total_cost / estimated_production_qtl) if estimated_production_qtl > 0 else 0.0
    breakeven_yield_qtl = (
        total_cost / expected_price_inr_per_qtl if expected_price_inr_per_qtl > 0 else 0.0
    )
    profit_margin_pct = (net_profit / effective_revenue * 100.0) if effective_revenue > 0 else 0.0
    roi_pct = (net_profit / total_cost * 100.0) if total_cost > 0 else 0.0

    return {
        "area_hectares": round(area_hectares, 3),
        "area_acres": round(area_acres, 2),
        "area_bigha_saurashtra": round(from_hectares(area_hectares, "bigha_saurashtra"), 2),
        "total_expense_inr": round(total_cost, 2),
        "expense_breakdown": breakdown,
        "cost_per_acre_inr": round(cost_per_acre, 2),
        "cost_per_bigha_inr": round(cost_per_bigha, 2),
        # Estimated values
        "estimated_total_qtl": round(estimated_production_qtl, 2),
        "estimated_revenue_inr": round(estimated_revenue, 2),
        "estimated_profit_inr": round(estimated_profit, 2),
        # Actual logged values
        "actual_revenue_inr": round(actual_revenue, 2),
        "actual_profit_inr": round(actual_profit, 2) if actual_profit is not None else None,
        "is_using_actual_revenue": has_actual_revenue,
        # Active summary metrics
        "effective_revenue_inr": round(effective_revenue, 2),
        "net_profit_inr": round(net_profit, 2),
        "is_profitable": net_profit >= 0,
        "profit_margin_pct": round(profit_margin_pct, 2),
        "roi_pct": round(roi_pct, 2),
        "breakeven_price_qtl_inr": round(breakeven_price_qtl, 2),
        "breakeven_price_man_inr": round(breakeven_price_qtl / 5.0, 2),
        "breakeven_yield_qtl": round(breakeven_yield_qtl, 2),
    }

