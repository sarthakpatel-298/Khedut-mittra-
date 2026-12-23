# KhedutMitra AI — QA & Security Testing Report

**Date:** 2026-12-23  
**Auditor Role:** Senior QA Engineer & Security Tester  
**Environment:** Windows · Python 3.13.5 · FastAPI · SQLAlchemy 2.0 + Alembic (SQLite) · Node 24 · React 18 + Vite 6.4 + Vitest 5.1.2

---

## 1. Automated Test Execution Summary

| Suite | Command | Passed | Failed | Skipped | Duration |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Backend API, Unit, E2E & Security** | `pytest -v` (`backend/tests/`) | **15** | **0** | 0 | 36.88s |
| **Frontend Unit & i18n Parity** | `npm.cmd test` (`vitest run`) | **5** | **0** | 0 | 3.94s |
| **Frontend Static Route / Link Audit** | Python regex cross-check vs `App.tsx` | **15 routes** | **0 broken** | 0 | <1s |
| **Frontend TypeScript + Production Build** | `npm.cmd run build` | **2,070 modules** | **0 errors** | 0 | 19.85s |
| **Automated Browser Visual QA (Desktop/Tablet/Mobile)** | Chrome DevTools (`browser` agent) | — | — | **Blocked** | N/A |

> **Honesty Rule:** Visual browser screenshots, live console error inspection, and interactive mobile viewport verification are **NOT marked completed** because Chrome remote debugging was unavailable (`DevToolsActivePort` missing). See Section 5 for remaining manual/automated browser steps.

---

## 2. Feature-by-Feature Verification Matrix (All 16 Requested Areas)

| # | Area | Status | Verified By |
| :---: | :--- | :---: | :--- |
| 1 | Registration & login | **PASS** | `test_e2e_workflow.py`, `test_idor_cross_user_isolation` (dup email `409`, case-insensitive, invalid email/weak pwd `422`) |
| 2 | User authentication | **PASS** | `test_unauthenticated_and_tampered_jwt_blocked` (all 6 private GET routes return `401`; garbage, expired, forged-secret JWTs rejected) |
| 3 | Farmer profile & farm plots | **PASS** | `test_e2e_workflow.py`, `test_idor_cross_user_isolation` (district, village, soil, land size, water persisted & isolated) |
| 4 | Crop recommendation (`v2-xgboost`) | **PASS** | `test_crop_planner_recommendation`, `test_e2e_workflow.py`, invalid soil/pH rejected `422` |
| 5 | Market price retrieval | **PASS** | `test_market_prices_and_forecasts`, unknown crop/mandi returns `404` |
| 6 | Price forecasting (`v2-chronological`) | **PASS** | `test_market_prices_and_forecasts`, `test_e2e_workflow.py` (persists to `price_predictions`, `p10–p90` bands) |
| 7 | Crop image upload security | **PASS** | `test_file_upload_security_and_exif_strip` (empty, `>5 MB`, spoofed `<script>`, `<32px`, path traversal `../../escape.jpg`, **EXIF stripped**) |
| 8 | Disease classification (ONNX) | **PASS** | Live `v1-mobilenetv2-plantvillage-onnx` (38 classes) on `maize`; honest `unsupported_crop` on `groundnut` |
| 9 | Expense recording | **PASS** | `test_economics_full_crud_lifecycle`, `test_idor_cross_user_isolation` |
| 10 | Profit calculations | **PASS** | `test_economics.py` (total cost, revenue, profit, loss, actual-vs-estimated override, cost/acre, break-even, margin, ROI, zero-division safety) |
| 11 | Mandi comparison | **PASS** | `test_api.py`, `test_e2e_workflow.py` |
| 12 | Transport calculations | **PASS** | `test_api.py` (`/selling/transport-cost` with vehicle presets, round-trip km, per-unit costs) |
| 13 | Weather information | **PASS** | Live Open-Meteo `200 OK` verified for Rajkot (`6h` cache); unknown district returns `404` |
| 14 | Government scheme search | **PASS** | `test_api.py`, `test_input_validation_and_sqli_resilience` (SQLi payload safe, 5 verified schemes returned) |
| 15 | Language switching (`en`/`gu`/`hi`) | **PASS (unit + API)** | `i18n.test.ts` (151 keys, 0 missing, 0 empty) + API `?lang=en|gu|hi` verified; visual glyph check still pending browser QA |
| 16 | Mobile responsiveness & console errors | **PARTIAL / PENDING** | Responsive Tailwind grids, mobile drawer & bottom tab bar built & compiled cleanly; **live browser viewport inspection still pending** |

---

## 3. Security Vulnerabilities Checked & Fixes Applied

| Check | Result | Finding / Fix Applied |
| :--- | :---: | :--- |
| **Missing HTTP Security Headers** | **FIXED** | Added middleware in `backend/app/main.py` setting `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`. |
| **Horizontal Privilege Escalation (IDOR)** | **PASS** | Farmer B received `404` attempting to read/update/delete Farmer A's farm plot, season plan, expense, and reminder. |
| **JWT Signature / Expiry Bypass** | **PASS** | Garbage, expired, and wrong-secret tokens all rejected with `401`. |
| **SQL Injection** | **PASS** | SQLAlchemy parameterized queries handled `' OR 1=1; DROP TABLE users; --` safely; tables intact. |
| **File Upload Attacks** | **PASS** | Blocked empty files, `> 5 MB`, spoofed HTML/scripts, `<32px` images, and path traversal filenames; verified saved JPEG has **0 EXIF tags**. |
| **Error Traceback Leakage** | **PASS** | `404`/`422`/`401` JSON envelopes verified free of Python tracebacks and disk paths. |

---

## 4. Known Limitations & Vulnerabilities Not Yet Addressed

1. **No API Rate Limiting Yet:** Auth (`/auth/login`, `/auth/register`), image upload (`/crop-health/analyze`), and AI assistant (`/assistant/chat`) endpoints should add `slowapi` or reverse-proxy rate limiting before public internet deployment.
2. **Development `SECRET_KEY` Default:** `backend/app/core/config.py` has a dev fallback secret. Must be overridden with a 32+ byte random value in `backend/.env` before production hosting.
3. **Simulated / Synthetic Data Boundaries:**
   - Mandi prices use `DEMO_SNAPSHOT` until `DATA_GOV_IN_API_KEY` is added.
   - Crop recommender `v2-xgboost` is trained on a synthetic ICAR/JAU-anchored benchmark (not empirical farm yield surveys).
   - Pretrained disease model covers `maize` among the 8 Gujarat core crops; other 7 crops safely show verified symptom guides + KVK referral.
4. **Frontend `npm audit` Findings:** `npm install` reported **2 vulnerabilities (1 moderate, 1 high)** in transitive packages (likely Recharts v2 / dev tooling). Review `npm.cmd audit` before public production release.
5. **No Automated Playwright / Visual E2E Yet:** Only Vitest unit tests (`i18n.test.ts`) ran on the frontend; live Chrome DevTools inspection was blocked by missing `DevToolsActivePort`.
6. **Code Bundle Size Warning:** Vite noted the main JS chunk is `~976 kB` minified (`~272 kB` gzipped) — lazy-loading Leaflet and Recharts routes with `React.lazy()` will speed up initial mobile load on 3G/4G connections.

---

## 5. Remaining Tasks Checklist

- [ ] Enable Chrome remote debugging (`chrome://inspect/#remote-debugging`) and run visual QA + console-error check on `1440×900`, `768×1024`, and `390×844` (including Gujarati rendering).
- [ ] Add `slowapi` rate limiting on auth, upload, and assistant endpoints.
- [ ] Set production `SECRET_KEY`, `DATABASE_URL` (Supabase/PostgreSQL), and `DATA_GOV_IN_API_KEY` in `backend/.env`.
- [ ] Add `React.lazy()` route code-splitting to shrink initial mobile JS payload.
- [ ] Review `npm.cmd audit` advisories before public deployment.

