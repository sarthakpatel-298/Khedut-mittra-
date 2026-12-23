from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.economics_calc import calculate_financial_metrics


def test_financial_formulas_profitable_estimated():
    m = calculate_financial_metrics(
        area_hectares=2.0,  # ~4.942 acres
        expenses=[
            ("seed", 10000),
            ("fertilizer", 8000),
            ("pesticide", 4000),
            ("labor", 15000),
            ("irrigation", 5000),
            ("machinery_rent", 6000),
            ("transport", 2000),
        ],
        estimated_yield_qtl_per_ha=20.0,  # 40 qtl total
        expected_price_inr_per_qtl=6000.0,  # 240,000 INR revenue
    )
    assert m["total_expense_inr"] == 50000.0
    assert m["estimated_total_qtl"] == 40.0
    assert m["estimated_revenue_inr"] == 240000.0
    assert m["net_profit_inr"] == 190000.0
    assert m["is_profitable"] is True
    assert m["is_using_actual_revenue"] is False
    assert m["breakeven_price_qtl_inr"] == 1250.0
    assert m["breakeven_price_man_inr"] == 250.0
    assert m["roi_pct"] == 380.0
    assert m["profit_margin_pct"] == pytest.approx(79.17, abs=0.02)
    assert m["cost_per_acre_inr"] == pytest.approx(50000.0 / (2.0 / 0.404686), abs=1.0)


def test_actual_revenue_overrides_estimated_and_separates_both():
    m = calculate_financial_metrics(
        area_hectares=1.0,
        expenses=[("seed", 20000), ("labor", 30000)],
        estimated_yield_qtl_per_ha=10.0,
        expected_price_inr_per_qtl=6000.0,  # est = 60,000 -> +10,000
        actual_revenues_inr=[40000.0],  # actual = 40,000 -> -10,000 LOSS
    )
    assert m["estimated_revenue_inr"] == 60000.0
    assert m["estimated_profit_inr"] == 10000.0
    assert m["actual_revenue_inr"] == 40000.0
    assert m["actual_profit_inr"] == -10000.0
    assert m["net_profit_inr"] == -10000.0
    assert m["is_profitable"] is False
    assert m["is_using_actual_revenue"] is True
    assert m["roi_pct"] == -20.0
    assert m["profit_margin_pct"] == -25.0


def test_zero_division_safety():
    m = calculate_financial_metrics(
        area_hectares=0.0,
        expenses=[],
        estimated_yield_qtl_per_ha=0.0,
        expected_price_inr_per_qtl=0.0,
    )
    assert m["total_expense_inr"] == 0.0
    assert m["cost_per_acre_inr"] == 0.0
    assert m["breakeven_price_qtl_inr"] == 0.0
    assert m["profit_margin_pct"] == 0.0
    assert m["roi_pct"] == 0.0


def test_economics_full_crud_lifecycle():
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "demo@khedutmitra.in", "password": "Demo@2027"},
        )
        token = login.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        crops = client.get("/api/v1/meta/crops").json()["data"]
        crop_id = crops[0]["id"]

        # Create season record with initial expenses
        created = client.post(
            "/api/v1/economics/plans",
            headers=headers,
            json={
                "crop_id": crop_id,
                "title": "Unit Test Groundnut Season",
                "season": "kharif",
                "year": 2026,
                "area_value": 4,
                "area_unit": "acre",
                "expected_yield_qtl_per_ha": 20,
                "expected_price_inr_per_qtl": 6200,
                "initial_expenses": {
                    "seed": 8000,
                    "fertilizer": 5000,
                    "pesticide": 2500,
                    "labor": 9000,
                    "irrigation": 3000,
                    "machinery_rent": 4000,
                    "transport": 1500,
                },
            },
        )
        assert created.status_code == 201
        plan = created.json()["data"]
        plan_id = plan["id"]
        assert plan["total_expense_inr"] == 33000.0
        assert plan["cost_per_acre_inr"] == pytest.approx(8250.0, abs=5.0)
        assert "profit_margin_pct" in plan

        # Update plan
        patched = client.patch(
            f"/api/v1/economics/plans/{plan_id}",
            headers=headers,
            json={"title": "Updated Groundnut Season", "expected_price_inr_per_qtl": 6500},
        )
        assert patched.status_code == 200
        assert patched.json()["data"]["title"] == "Updated Groundnut Season"

        # Update expense entry
        exp_id = plan["expenses"][0]["id"]
        exp_patch = client.patch(
            f"/api/v1/economics/plans/{plan_id}/expenses/{exp_id}",
            headers=headers,
            json={"amount_inr": 9999},
        )
        assert exp_patch.status_code == 200

        # Add & delete revenue entry
        rev_add = client.post(
            f"/api/v1/economics/plans/{plan_id}/revenues",
            headers=headers,
            json={"quantity_qtl": 10, "price_per_qtl_inr": 6300, "deductions_inr": 1000},
        )
        assert rev_add.status_code == 201
        assert rev_add.json()["data"]["is_using_actual_revenue"] is True
        rev_id = rev_add.json()["data"]["revenues"][0]["id"]
        rev_del = client.delete(f"/api/v1/economics/plans/{plan_id}/revenues/{rev_id}", headers=headers)
        assert rev_del.status_code == 200
        assert rev_del.json()["data"]["is_using_actual_revenue"] is False

        # Clean up test plan
        deleted = client.delete(f"/api/v1/economics/plans/{plan_id}", headers=headers)
        assert deleted.status_code == 200

