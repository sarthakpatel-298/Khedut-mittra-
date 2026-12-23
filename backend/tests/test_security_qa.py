"""
Senior QA & Security Test Suite for KhedutMitra AI
--------------------------------------------------
Tests:
  - Unauthenticated access to all private routes (401)
  - Tampered/invalid/expired JWT tokens (401)
  - IDOR / Horizontal privilege escalation between Farmer A and Farmer B
  - SQL injection resilience in search endpoints
  - Input validation bounds & unknown ID handling (400/404/422, never 500)
  - File upload security (empty, >5MB, spoofed MIME/script, tiny image, path traversal, EXIF stripping)
  - Error response hygiene (no stack traces or local disk paths)
  - Security headers present (X-Content-Type-Options, X-Frame-Options, Referrer-Policy)
"""

from __future__ import annotations

import io
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import get_settings
from app.db.models import User
from app.db.session import SessionLocal
from app.main import app

settings = get_settings()


def _create_user(client: TestClient, label: str, district_id: int):
    email = f"qa-{label}-{uuid.uuid4().hex[:6]}@khedutmitra.in"
    r = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"QA Farmer {label}",
            "email": email,
            "password": "StrongPassword@2027",
            "preferred_lang": "en",
            "district_id": district_id,
        },
    )
    assert r.status_code == 201
    return r.json()["data"]["user"]["id"], r.json()["data"]["access_token"], email


def _delete_users(ids: list[str]) -> None:
    db = SessionLocal()
    try:
        for uid in ids:
            u = db.query(User).filter(User.id == uid).first()
            if u:
                db.delete(u)
        db.commit()
    finally:
        db.close()


def test_security_headers_and_error_hygiene():
    with TestClient(app) as client:
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.headers.get("x-content-type-options") == "nosniff"
        assert r.headers.get("x-frame-options") == "DENY"
        assert r.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

        # 404 must not expose stack traces or Windows filesystem paths
        nf = client.get("/api/v1/crop-planner/crops/does-not-exist")
        assert nf.status_code == 404
        body_text = nf.text.lower()
        assert "traceback" not in body_text
        assert "c:\\" not in body_text


def test_unauthenticated_and_tampered_jwt_blocked():
    private_gets = [
        "/api/v1/profile",
        "/api/v1/farm-plots",
        "/api/v1/economics/plans",
        "/api/v1/crop-planner/history",
        "/api/v1/crop-health/history",
        "/api/v1/risk/reminders",
    ]
    with TestClient(app) as client:
        for url in private_gets:
            assert client.get(url).status_code == 401, f"{url} allowed unauthenticated access!"

        # Garbage token
        bad_hdr = {"Authorization": "Bearer not.a.real.jwt"}
        assert client.get("/api/v1/profile", headers=bad_hdr).status_code == 401

        # Expired token
        exp_tok = jwt.encode(
            {"sub": "fake-id", "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
            settings.secret_key,
            algorithm=settings.jwt_algorithm,
        )
        assert client.get("/api/v1/profile", headers={"Authorization": f"Bearer {exp_tok}"}).status_code == 401

        # Wrong secret signature
        forged = jwt.encode(
            {"sub": "fake-id", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            "attacker-wrong-secret-key-1234567890",
            algorithm="HS256",
        )
        assert client.get("/api/v1/profile", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_idor_cross_user_isolation():
    created_ids: list[str] = []
    with TestClient(app) as client:
        try:
            rajkot_id = next(
                d["id"] for d in client.get("/api/v1/meta/districts").json()["data"] if d["slug"] == "rajkot"
            )
            crop_id = client.get("/api/v1/meta/crops").json()["data"][0]["id"]

            ua_id, tok_a, email_a = _create_user(client, "alice", rajkot_id)
            ub_id, tok_b, _ = _create_user(client, "bob", rajkot_id)
            created_ids.extend([ua_id, ub_id])
            hdr_a = {"Authorization": f"Bearer {tok_a}"}
            hdr_b = {"Authorization": f"Bearer {tok_b}"}

            # Duplicate email rejected (case-insensitive)
            dup = client.post(
                "/api/v1/auth/register",
                json={"full_name": "Dup", "email": email_a.upper(), "password": "Password@2027"},
            )
            assert dup.status_code == 409

            # Alice creates farm plot, season plan, expense, and reminder
            plot_id = client.post(
                "/api/v1/farm-plots",
                headers=hdr_a,
                json={"name": "Alice Plot", "district_id": rajkot_id, "area_value": 5, "soil_type": "medium_black", "water_availability": "medium"},
            ).json()["data"]["id"]

            plan = client.post(
                "/api/v1/economics/plans",
                headers=hdr_a,
                json={"crop_id": crop_id, "title": "Alice Plan", "season": "kharif", "year": 2026, "area_value": 5, "expected_yield_qtl_per_ha": 20, "expected_price_inr_per_qtl": 6000, "initial_expenses": {"seed": 5000}},
            ).json()["data"]
            plan_id = plan["id"]
            exp_id = plan["expenses"][0]["id"]

            rem_id = client.post(
                "/api/v1/risk/reminders",
                headers=hdr_a,
                json={"title": "Alice Private Reminder", "due_date": "2026-12-30"},
            ).json()["data"]["id"]

            # Bob attempts IDOR on every single Alice resource -> MUST fail cleanly (404)
            assert client.delete(f"/api/v1/farm-plots/{plot_id}", headers=hdr_b).status_code == 404
            assert client.get(f"/api/v1/economics/plans/{plan_id}/summary", headers=hdr_b).status_code == 404
            assert client.patch(f"/api/v1/economics/plans/{plan_id}", headers=hdr_b, json={"title": "Hacked"}).status_code == 404
            assert client.delete(f"/api/v1/economics/plans/{plan_id}", headers=hdr_b).status_code == 404
            assert client.patch(f"/api/v1/economics/plans/{plan_id}/expenses/{exp_id}", headers=hdr_b, json={"amount_inr": 1}).status_code == 404
            assert client.delete(f"/api/v1/economics/plans/{plan_id}/expenses/{exp_id}", headers=hdr_b).status_code == 404
            assert client.patch(f"/api/v1/risk/reminders/{rem_id}", headers=hdr_b, json={"status": "done"}).status_code == 404
            assert client.delete(f"/api/v1/risk/reminders/{rem_id}", headers=hdr_b).status_code == 404
        finally:
            _delete_users(created_ids)


def test_input_validation_and_sqli_resilience():
    with TestClient(app) as client:
        # SQL injection payloads in search params
        sqli = "' OR 1=1; DROP TABLE users; --"
        assert client.get("/api/v1/resources", params={"search": sqli}).status_code == 200
        assert client.get("/api/v1/schemes", params={"search": sqli}).status_code == 200
        # Confirm tables intact
        assert len(client.get("/api/v1/schemes").json()["data"]) >= 5

        # Invalid crop/mandi/district
        assert client.get("/api/v1/market/prices?crop_slug=unicorn").status_code == 404
        assert client.get("/api/v1/market/prices?crop_slug=groundnut&mandi_id=999999").status_code == 404
        assert client.get("/api/v1/risk/weather?district_id=999999").status_code == 404

        # Invalid numeric/enum bounds -> 400 or 422 (never 500)
        assert client.post("/api/v1/market/sell-vs-wait", json={"crop_slug": "groundnut", "quantity_value": 10, "horizon_days": 99}).status_code == 400
        assert client.post("/api/v1/market/sell-vs-wait", json={"crop_slug": "groundnut", "quantity_value": -5, "horizon_days": 14}).status_code == 422
        assert client.post(
            "/api/v1/crop-planner/recommend",
            json={"district_id": 1, "soil_type": "invalid_soil", "season": "kharif", "water_availability": "low", "area_value": 2, "budget_inr": 10000},
        ).status_code == 422
        assert client.post(
            "/api/v1/crop-planner/recommend",
            json={"district_id": 1, "soil_type": "medium_black", "season": "kharif", "water_availability": "low", "area_value": 2, "budget_inr": 10000, "soil_ph": 19.0},
        ).status_code == 422
        assert client.post(
            "/api/v1/auth/register",
            json={"full_name": "A", "email": "not-an-email", "password": "123"},
        ).status_code == 422


def test_file_upload_security_and_exif_strip():
    with TestClient(app) as client:
        # 1. Empty upload
        assert client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "maize"},
            files={"file": ("empty.jpg", b"", "image/jpeg")},
        ).status_code == 400

        # 2. Oversized upload (> 5 MB)
        big = b"\x00" * (5 * 1024 * 1024 + 1024)
        assert client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "maize"},
            files={"file": ("big.jpg", big, "image/jpeg")},
        ).status_code == 400

        # 3. Spoofed HTML/script disguised as JPEG
        assert client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "maize"},
            files={"file": ("../../evil.jpg", b"<script>alert(1)</script>", "image/jpeg")},
        ).status_code == 400

        # 4. Tiny invalid resolution (<32x32)
        tiny_buf = io.BytesIO()
        Image.new("RGB", (10, 10), color=(40, 140, 50)).save(tiny_buf, format="JPEG")
        assert client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "maize"},
            files={"file": ("tiny.jpg", tiny_buf.getvalue(), "image/jpeg")},
        ).status_code == 400

        # 5. Path traversal filename with valid JPEG -> stored safely under UUID with NO EXIF
        before = set(Path(settings.upload_dir).glob("*.jpg")) if Path(settings.upload_dir).exists() else set()
        valid_buf = io.BytesIO()
        img = Image.new("RGB", (160, 160), color=(45, 145, 55))
        exif = img.getexif()
        exif[0x010E] = "SECRET_FARMER_GPS_NOTE"
        img.save(valid_buf, format="JPEG", exif=exif)
        ok = client.post(
            "/api/v1/crop-health/analyze",
            data={"crop_slug": "maize"},
            files={"file": ("../../escape.jpg", valid_buf.getvalue(), "image/jpeg")},
        )
        assert ok.status_code == 200
        after = set(Path(settings.upload_dir).glob("*.jpg"))
        new_files = list(after - before)
        assert len(new_files) == 1
        assert "escape" not in new_files[0].name
        with Image.open(new_files[0]) as saved_img:
            assert len(saved_img.getexif()) == 0, "EXIF metadata was NOT stripped!"
        # Remove temporary test image
        new_files[0].unlink(missing_ok=True)

