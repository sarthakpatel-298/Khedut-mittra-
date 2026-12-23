from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


def test_health_and_meta():
    with TestClient(app) as client:
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        body = r.json()
        assert body["data"]["status"] == "ok"
        assert "models" in body["data"]

        dists = client.get("/api/v1/meta/districts?lang=gu")
        assert dists.status_code == 200
        assert len(dists.json()["data"]) >= 7
        assert any(d["slug"] == "rajkot" for d in dists.json()["data"])

        crops = client.get("/api/v1/meta/crops?lang=hi")
        assert crops.status_code == 200
        assert len(crops.json()["data"]) >= 8


def test_crop_planner_recommendation():
    with TestClient(app) as client:
        dists = client.get("/api/v1/meta/districts").json()["data"]
        rajkot_id = next(d["id"] for d in dists if d["slug"] == "rajkot")
        r = client.post(
            "/api/v1/crop-planner/recommend",
            json={
                "district_id": rajkot_id,
                "soil_type": "medium_black",
                "season": "kharif",
                "water_availability": "medium",
                "area_value": 10,
                "area_unit": "bigha_saurashtra",
                "budget_inr": 75000,
                "lang": "en",
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["meta"]["data_source"] == "MODEL_ESTIMATE"
        recs = body["data"]["recommendations"]
        assert len(recs) >= 8
        assert recs[0]["suitability_score"] >= recs[-1]["suitability_score"]


def test_market_prices_and_forecasts():
    with TestClient(app) as client:
        r = client.get("/api/v1/market/prices?crop_slug=groundnut&days=60&price_unit=man_20kg")
        assert r.status_code == 200
        body = r.json()
        assert body["meta"]["data_source"] == "DEMO_SNAPSHOT"
        assert len(body["data"]["series"]) > 20

        fc = client.get("/api/v1/market/forecasts?crop_slug=groundnut&price_unit=quintal")
        assert fc.status_code == 200
        assert fc.json()["meta"]["data_source"] == "MODEL_ESTIMATE"

        sw = client.post(
            "/api/v1/market/sell-vs-wait",
            json={
                "crop_slug": "groundnut",
                "quantity_value": 25,
                "quantity_unit": "quintal",
                "storage_cost_per_qtl_month_inr": 14,
                "horizon_days": 14,
            },
        )
        assert sw.status_code == 200
        assert "signal" in sw.json()["data"]
        assert "wait_expected_net_inr" in sw.json()["data"]


def test_crop_health_upload_validation_and_preview():
    with TestClient(app) as client:
        # Reject invalid non-image bytes
        bad = client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "groundnut", "lang": "en"},
            files={"file": ("evil.jpg", b"not-an-image", "image/jpeg")},
        )
        assert bad.status_code == 400

        # Accept valid groundnut image -> honestly reports unsupported_crop (not in PlantVillage 38 classes)
        buf = io.BytesIO()
        Image.new("RGB", (224, 224), color=(40, 140, 50)).save(buf, format="JPEG")
        buf.seek(0)
        gn = client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "groundnut", "lang": "gu"},
            files={"file": ("leaf.jpg", buf.getvalue(), "image/jpeg")},
        )
        assert gn.status_code == 200
        gn_data = gn.json()["data"]
        assert gn_data["status"] == "unsupported_crop"
        assert gn_data["model_loaded"] is True
        assert gn_data["image_quality"]["width"] == 224
        assert len(gn_data["safety_guidance"]) >= 3

        # Accept valid maize image -> runs real ONNX MobileNetV2 PlantVillage model
        buf.seek(0)
        mz = client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "maize", "lang": "en"},
            files={"file": ("corn.jpg", buf.getvalue(), "image/jpeg")},
        )
        assert mz.status_code == 200
        mz_data = mz.json()["data"]
        assert mz_data["status"] in ("possible_match", "uncertain")
        assert len(mz_data["top_k_predictions"]) == 3


def test_economics_selling_resources_and_auth():
    with TestClient(app) as client:
        # Stateless scenario comparison
        comp = client.post(
            "/api/v1/economics/compare",
            json={
                "scenarios": [
                    {
                        "label": "Groundnut",
                        "area_value": 10,
                        "area_unit": "bigha_saurashtra",
                        "total_cost_inr": 65000,
                        "expected_yield_qtl_per_ha": 20,
                        "expected_price_value": 6300,
                        "price_unit": "quintal",
                    }
                ]
            },
        )
        assert comp.status_code == 200
        assert comp.json()["data"]["best_scenario"] == "Groundnut"

        # Smart selling
        dists = client.get("/api/v1/meta/districts").json()["data"]
        rajkot_id = next(d["id"] for d in dists if d["slug"] == "rajkot")
        sell = client.post(
            "/api/v1/selling/compare",
            json={
                "crop_slug": "groundnut",
                "quantity_value": 30,
                "quantity_unit": "quintal",
                "origin_district_id": rajkot_id,
                "transport_rate_per_km_inr": 30,
            },
        )
        assert sell.status_code == 200
        assert len(sell.json()["data"]["options"]) >= 5

        # Resource directory with pagination
        res = client.get("/api/v1/resources?resource_type=govt_scheme&page=1&page_size=10&lang=en")
        assert res.status_code == 200
        assert res.json()["meta"]["pagination"]["page"] == 1
        assert any("iKhedut" in item["name"] for item in res.json()["data"])

        # Dedicated Government Schemes endpoint
        schemes = client.get("/api/v1/schemes?lang=gu")
        assert schemes.status_code == 200
        assert len(schemes.json()["data"]) >= 5
        assert schemes.json()["meta"]["pagination"]["total"] >= 5

        # Dedicated Transport Cost Calculation endpoint
        mandis = client.get("/api/v1/market/mandis").json()["data"]
        tc = client.post(
            "/api/v1/selling/transport-cost",
            params={
                "origin_district_id": rajkot_id,
                "destination_mandi_id": mandis[0]["id"],
                "quantity_value": 25,
                "quantity_unit": "quintal",
                "rate_per_km_inr": 30,
            },
        )
        assert tc.status_code == 200
        assert tc.json()["data"]["total_logistics_cost_inr"] > 0

        # Auth login + protected plans, summary, and farm_plots routes
        assert client.get("/api/v1/economics/plans").status_code == 401
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "demo@khedutmitra.in", "password": "Demo@2027"},
        )
        assert login.status_code == 200
        token = login.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        plans = client.get("/api/v1/economics/plans", headers=headers)
        assert plans.status_code == 200
        assert len(plans.json()["data"]) >= 1
        plan_id = plans.json()["data"][0]["id"]
        summary = client.get(f"/api/v1/economics/plans/{plan_id}/summary", headers=headers)
        assert summary.status_code == 200
        assert "breakeven_price_qtl_inr" in summary.json()["data"]
        plots = client.get("/api/v1/farm-plots", headers=headers)
        assert plots.status_code == 200
        assert len(plots.json()["data"]) >= 1

        # Multilingual Farmer Assistant tests (EN + GU + HI + follow-up memory)
        a_en = client.post(
            "/api/v1/assistant/chat",
            json={"message": "What is the profit estimate for groundnut?", "lang": "en"},
        )
        assert a_en.status_code == 200
        assert a_en.json()["data"]["detected_crop_slug"] == "groundnut"
        assert "economics" in a_en.json()["data"]["detected_intents"]
        assert any(l["to"] == "/economics" for l in a_en.json()["data"]["module_links"])

        a_gu = client.post(
            "/api/v1/assistant/chat",
            json={"message": "તેમાં પાણી કેટલું જોઈએ?", "lang": "gu", "last_crop_slug": "groundnut"},
        )
        assert a_gu.status_code == 200
        assert a_gu.json()["data"]["detected_crop_slug"] == "groundnut"
        assert "irrigation" in a_gu.json()["data"]["detected_intents"]

        a_hi = client.post(
            "/api/v1/assistant/chat",
            json={"message": "कपास के रोग और सरकारी योजनाएं बताएं", "lang": "hi"},
        )
        assert a_hi.status_code == 200
        assert a_hi.json()["data"]["detected_crop_slug"] == "cotton"
        assert "schemes" in a_hi.json()["data"]["detected_intents"]

