"""
Full End-to-End Farmer Workflow Integration Test
------------------------------------------------
Exercises the complete KhedutMitra AI journey through FastAPI, SQLAlchemy/Alembic DB,
v2-xgboost crop recommender, v2-chronological market forecaster, v1-mobilenetv2 ONNX
vision model, live/cached Open-Meteo weather, economics engine, smart selling,
government schemes, resource finder, and multilingual AI assistant — then cleans up
its temporary test user completely.
"""

from __future__ import annotations

import io
import uuid

from fastapi.testclient import TestClient
from PIL import Image

from app.db.models import User
from app.db.session import SessionLocal
from app.main import app


def test_complete_farmer_workflow_end_to_end():
    test_email = f"e2e-{uuid.uuid4().hex[:8]}@khedutmitra.in"
    user_id = None

    with TestClient(app) as client:
        try:
            # 1. Discover Rajkot district & crop catalog
            dists = client.get("/api/v1/meta/districts?lang=en").json()["data"]
            rajkot_id = next(d["id"] for d in dists if d["slug"] == "rajkot")

            # 2. Register new farmer with District + Village
            reg = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "E2E Test Farmer",
                    "email": test_email,
                    "password": "TestPassword@2027",
                    "preferred_lang": "gu",
                    "district_id": rajkot_id,
                    "village": "Lodhika",
                },
            )
            assert reg.status_code == 201
            token = reg.json()["data"]["access_token"]
            user_id = reg.json()["data"]["user"]["id"]
            headers = {"Authorization": f"Bearer {token}"}
            assert reg.json()["data"]["user"]["village"] == "Lodhika"

            # 3. Create farmer's primary farm plot (soil, land size, water)
            plot = client.post(
                "/api/v1/farm-plots",
                headers=headers,
                json={
                    "name": "Lodhika Main Field",
                    "district_id": rajkot_id,
                    "village": "Lodhika",
                    "area_value": 4,
                    "area_unit": "acre",
                    "soil_type": "sandy_loam",
                    "water_source": "borewell",
                    "water_availability": "low",
                },
            )
            assert plot.status_code == 201
            plots = client.get("/api/v1/farm-plots", headers=headers).json()["data"]
            assert len(plots) == 1
            farm = plots[0]

            # 4. Smart Crop Recommendation using that exact farm's data + budget
            rec = client.post(
                "/api/v1/crop-planner/recommend",
                headers=headers,
                json={
                    "district_id": farm["district_id"],
                    "soil_type": farm["soil_type"],
                    "season": "kharif",
                    "water_availability": farm["water_availability"],
                    "area_value": farm["area_acres"],
                    "area_unit": "acre",
                    "budget_inr": 60000,
                    "soil_ph": 7.1,
                    "lang": "gu",
                },
            )
            assert rec.status_code == 200
            top_crop = rec.json()["data"]["top_3"][0]
            assert "est_yield_qtl_low" in top_crop
            assert rec.json()["meta"]["model_version"].startswith("v2-")

            # 5. Verify recommendation history saved to farmer's account
            hist = client.get("/api/v1/crop-planner/history", headers=headers)
            assert hist.status_code == 200
            assert len(hist.json()["data"]) == 1

            # 6. Market prices + v2 forecasts + sell-vs-wait for top recommended crop
            chosen_slug = top_crop["slug"]
            prices = client.get(f"/api/v1/market/prices?crop_slug={chosen_slug}&days=90&price_unit=man_20kg")
            assert prices.status_code == 200
            assert len(prices.json()["data"]["series"]) > 30
            fc = client.get(f"/api/v1/market/forecasts?crop_slug={chosen_slug}")
            assert fc.status_code == 200
            assert fc.json()["meta"]["model_version"] == "v2-chronological-multi-model"

            sw = client.post(
                "/api/v1/market/sell-vs-wait",
                json={"crop_slug": chosen_slug, "quantity_value": 25, "horizon_days": 14},
            )
            assert sw.status_code == 200
            assert "sell_now_inr" in sw.json()["data"]

            # 7. Economics Manager — create season plan consistent with farm plot
            plan = client.post(
                "/api/v1/economics/plans",
                headers=headers,
                json={
                    "crop_id": top_crop["crop_id"],
                    "title": "Lodhika Kharif Plan",
                    "season": "kharif",
                    "year": 2026,
                    "area_value": farm["area_acres"],
                    "area_unit": "acre",
                    "expected_yield_qtl_per_ha": 20,
                    "expected_price_inr_per_qtl": top_crop["reference_price_qtl_inr"],
                    "initial_expenses": {"seed": 9000, "fertilizer": 6000, "labor": 12000},
                },
            )
            assert plan.status_code == 201
            p_data = plan.json()["data"]
            assert p_data["total_expense_inr"] == 27000.0
            assert p_data["cost_per_acre_inr"] > 0

            # 8. Crop Health — real ONNX model on maize leaf, saved privately to account
            buf = io.BytesIO()
            Image.new("RGB", (224, 224), color=(50, 145, 55)).save(buf, format="JPEG")
            buf.seek(0)
            scan = client.post(
                "/api/v1/crop-health/analyze",
                headers=headers,
                data={"crop_slug": "maize", "lang": "en"},
                files={"file": ("leaf.jpg", buf.getvalue(), "image/jpeg")},
            )
            assert scan.status_code == 200
            assert scan.json()["data"]["saved_to_history"] is True
            scan_hist = client.get("/api/v1/crop-health/history", headers=headers)
            assert scan_hist.status_code == 200
            assert len(scan_hist.json()["data"]) == 1

            # 9. Weather & multi-category Risk Alerts for Rajkot
            weather = client.get(f"/api/v1/risk/weather?district_id={rajkot_id}&lang=gu")
            assert weather.status_code == 200
            assert len(weather.json()["data"]["daily"]) == 7
            assert len(weather.json()["data"]["alerts"]) >= 1

            # 10. Smart Selling & Vehicle Transport Cost from Rajkot
            sell = client.post(
                "/api/v1/selling/compare",
                json={
                    "crop_slug": chosen_slug,
                    "quantity_value": 30,
                    "origin_district_id": rajkot_id,
                    "vehicle_type": "tractor_trolley",
                    "transport_rate_per_km_inr": 28,
                },
            )
            assert sell.status_code == 200
            assert sell.json()["data"]["recommended_mandi"] is not None

            # 11. Multilingual AI Assistant grounded in real DB
            chat = client.post(
                "/api/v1/assistant/chat",
                json={
                    "message": "Estimate profit and market price for groundnut",
                    "lang": "en",
                    "district_id": rajkot_id,
                },
            )
            assert chat.status_code == 200
            assert "economics" in chat.json()["data"]["detected_intents"]
            assert "market" in chat.json()["data"]["detected_intents"]

            # 12. Schemes & Resources
            assert len(client.get("/api/v1/schemes?lang=gu").json()["data"]) >= 5
            assert len(client.get("/api/v1/resources?lang=hi").json()["data"]) >= 10
        finally:
            if user_id:
                db = SessionLocal()
                try:
                    u = db.query(User).filter(User.id == user_id).first()
                    if u:
                        db.delete(u)
                        db.commit()
                finally:
                    db.close()

