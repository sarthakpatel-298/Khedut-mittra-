"""
Generate remaining exhibition-grade visualizations directly from KhedutMitra AI's
real SQLAlchemy database and economics calculation engine.
Every chart explicitly marks DEMO_SNAPSHOT / ESTIMATED provenance.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sqlalchemy import desc

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "ml" / "reports" / "exhibition"

sys.path.insert(0, str(ROOT / "backend"))
from app.db.models import Crop, CropProfile, ExpenseEntry, Mandi, MarketPrice  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.services.economics_calc import calculate_financial_metrics  # noqa: E402


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        # 1. Market Price Historical Trends (Rajkot APMC, DEMO_SNAPSHOT)
        rajkot = db.query(Mandi).filter(Mandi.external_code == "GJ-RJK-01").first()
        fig, axes = plt.subplots(2, 2, figsize=(12, 7.2))
        crop_targets = [("groundnut", "Groundnut (Magfali)"), ("cotton", "Cotton (Kapas)"), ("wheat", "Wheat (Ghau)"), ("cumin", "Cumin (Jeeru)")]
        for ax, (slug, title) in zip(axes.flatten(), crop_targets):
            crop = db.query(Crop).filter(Crop.slug == slug).first()
            if not crop or not rajkot:
                continue
            rows = (
                db.query(MarketPrice.price_date, MarketPrice.modal_price_inr)
                .filter(MarketPrice.crop_id == crop.id, MarketPrice.mandi_id == rajkot.id)
                .order_by(MarketPrice.price_date.asc())
                .all()
            )
            df = pd.DataFrame(rows, columns=["date", "modal"])
            df["date"] = pd.to_datetime(df["date"])
            ax.plot(df["date"], df["modal"], color="#1B5E20", linewidth=1.7, label="Modal Price")
            if crop.msp_inr_quintal:
                ax.axhline(crop.msp_inr_quintal, color="#C97A2B", linestyle="--", linewidth=1.4, label=f"MSP ₹{int(crop.msp_inr_quintal)}")
            ax.set_title(f"{title} — Rajkot APMC")
            ax.set_ylabel("₹ / Quintal")
            ax.legend(fontsize=8)
            ax.grid(alpha=0.25)
            ax.tick_params(axis="x", rotation=25, labelsize=8)
        fig.suptitle("Historical Mandi Price Trends — Rajkot APMC (DEMO_SNAPSHOT, Not Live Agmarknet)", fontsize=13, fontweight="bold")
        plt.tight_layout(rect=[0, 0, 1, 0.96])
        p1 = OUT_DIR / "01_market_price_historical_trends.png"
        plt.savefig(p1, dpi=150)
        plt.close(fig)

        # 2. Farming Expense Breakdown (Demo Farmer Logged Expenses)
        exps = db.query(ExpenseEntry.category, ExpenseEntry.amount_inr).all()
        exp_df = pd.DataFrame(exps, columns=["category", "amount"])
        grouped = exp_df.groupby("category")["amount"].sum().sort_values(ascending=True)
        fig, ax = plt.subplots(figsize=(8.8, 4.8))
        colors = ["#8D6E63", "#C97A2B", "#43A047", "#2E7D32", "#1B5E20", "#0284C7", "#6366F1"]
        bars = ax.barh(
            [c.replace("_", " ").title() for c in grouped.index],
            grouped.values,
            color=colors[: len(grouped)],
        )
        for bar, val in zip(bars, grouped.values):
            ax.text(val + 300, bar.get_y() + bar.get_height() / 2, f"₹{int(val):,}", va="center", fontsize=9, fontweight="bold")
        ax.set_xlabel("Amount (INR ₹)")
        ax.set_title("Farming Expense Breakdown — Demo Farmer Season Record (USER_INPUT / DEMO)")
        ax.grid(axis="x", alpha=0.25)
        ax.set_xlim(0, grouped.max() * 1.18)
        plt.tight_layout()
        p2 = OUT_DIR / "02_farming_expense_breakdown.png"
        plt.savefig(p2, dpi=150)
        plt.close(fig)

        # 3. Crop Profit Comparison (1 Hectare Estimated using economics_calc.py)
        comp_rows = []
        for slug in ("groundnut", "cotton", "wheat", "cumin", "castor", "bajra"):
            crop = db.query(Crop).filter(Crop.slug == slug).first()
            if not crop or not crop.profile:
                continue
            prof: CropProfile = crop.profile
            lp = (
                db.query(MarketPrice.modal_price_inr)
                .filter(MarketPrice.crop_id == crop.id)
                .order_by(desc(MarketPrice.price_date))
                .first()
            )
            price = float(lp[0]) if lp else float(crop.msp_inr_quintal or 3000.0)
            avg_cost = 0.5 * (prof.est_cost_per_ha_low + prof.est_cost_per_ha_high)
            avg_yield = 0.5 * (prof.est_yield_qtl_per_ha_low + prof.est_yield_qtl_per_ha_high)
            m = calculate_financial_metrics(
                area_hectares=1.0,
                expenses=[("estimated", avg_cost)],
                estimated_yield_qtl_per_ha=avg_yield,
                expected_price_inr_per_qtl=price,
            )
            comp_rows.append(
                {
                    "crop": crop.name_en.split(" (")[0],
                    "cost": m["total_expense_inr"],
                    "revenue": m["estimated_revenue_inr"],
                    "profit": m["net_profit_inr"],
                }
            )
        cdf = pd.DataFrame(comp_rows).sort_values("profit", ascending=False)
        x = np.arange(len(cdf))
        w = 0.26
        fig, ax = plt.subplots(figsize=(10, 5.2))
        ax.bar(x - w, cdf["cost"], w, label="Est. Cost / ha", color="#8D6E63")
        ax.bar(x, cdf["revenue"], w, label="Est. Revenue / ha", color="#C97A2B")
        ax.bar(x + w, cdf["profit"], w, label="Est. Net Profit / ha", color="#1B5E20")
        ax.set_xticks(x)
        ax.set_xticklabels(cdf["crop"])
        ax.set_ylabel("INR ₹ per Hectare")
        ax.set_title("Estimated 1-Hectare Crop Economics Comparison (MODEL/DEMO ESTIMATE — Not Guaranteed)")
        ax.legend()
        ax.grid(axis="y", alpha=0.25)
        plt.tight_layout()
        p3 = OUT_DIR / "03_crop_profit_comparison.png"
        plt.savefig(p3, dpi=150)
        plt.close(fig)

        print("GENERATED:", [p1.name, p2.name, p3.name])
    finally:
        db.close()


if __name__ == "__main__":
    main()
