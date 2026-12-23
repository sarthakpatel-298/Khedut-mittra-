# KhedutMitra AI — REST API Documentation

**Base URL (Local):** `http://localhost:8000/api/v1`  
**Interactive Swagger UI:** `http://localhost:8000/docs`  
**ReDoc:** `http://localhost:8000/redoc`

---

## Standard Response Envelope

All JSON endpoints return data paired with explicit provenance metadata:

```json
{
  "data": { },
  "meta": {
    "data_source": "LIVE_API | CACHED_LIVE | VERIFIED_STATIC | DEMO_SNAPSHOT | MODEL_ESTIMATE | USER_INPUT",
    "as_of": "2026-12-23T15:00:00+00:00",
    "is_simulated": false,
    "model_version": "v2-xgboost",
    "lang": "gu",
    "note": null,
    "pagination": { "page": 1, "page_size": 20, "total": 5, "total_pages": 1 }
  }
}
```

## Standard Error Format

```json
{
  "error": {
    "code": "HTTP_401 | HTTP_404 | VALIDATION_ERROR | INTERNAL_ERROR",
    "message": "Human-readable message",
    "request_id": "a1b2c3d4e5"
  }
}
```

---

## Endpoint Reference

### System, Health & Metadata
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/health` | Public | Full status: DB connectivity, ML artifact versions, integration flags |
| `GET` | `/health/live` | Public | Lightweight liveness probe (ideal for Render/uptime monitors) |
| `GET` | `/health/ready` | Public | Readiness probe verifying database query `SELECT 1` |
| `GET` | `/meta/districts?lang=en\|gu\|hi` | Public | 7 Saurashtra districts with coordinates & rainfall |
| `GET` | `/meta/crops?lang=en\|gu\|hi` | Public | 8 core Gujarat crops, durations, seasons, MSP |
| `GET` | `/meta/data-status` | Public | Audit summary of DB sources, ML metrics & ingestion runs |

### Auth, Profile & Farm Plots
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/auth/register` | Public | Register farmer (`full_name`, `email`, `password`, optional `district_id`, `village`) |
| `POST` | `/auth/login` | Public | Returns `{ access_token, token_type, user }` |
| `GET` / `PATCH` | `/profile` | Bearer | Read/update farmer profile (`farmer_profiles` + `users`) |
| `GET` / `POST` / `DELETE` | `/farm-plots` (alias `/farms`) | Bearer | Manage farmer's saved land plots |

### Smart Crop Recommendation (`v2-xgboost`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/crop-planner/recommend` | Optional | 13-feature crop suitability ranking (7 optional lab inputs imputed inside pipeline) |
| `GET` | `/crop-planner/history?page=&page_size=` | Bearer | Paginated farmer recommendation history |
| `GET` | `/crop-planner/crops/{slug}?lang=` | Public | Crop agronomic calendar & advisory |

### Market Price Intelligence (`v2-chronological-multi-model`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/market/mandis?district_id=&lang=` | Public | List APMC mandis |
| `GET` | `/market/prices?crop_slug=&mandi_id=&days=&price_unit=` | Public | Historical min/max/modal prices, arrivals & KPIs |
| `GET` | `/market/forecasts?crop_slug=&mandi_id=&price_unit=` | Public | 7/14/30d estimates with `p10–p90` intervals (persisted to `price_predictions`) |
| `GET` | `/market/compare-latest?crop_slug=&district_id=` | Public | Compare latest rates across mandis |
| `POST` | `/market/sell-vs-wait` | Public | Compare sell now vs wait (net of storage cost, `p10/p50/p90`) |
| `POST` | `/market/sync-live` | Public | Sync live Gujarat rates when `DATA_GOV_IN_API_KEY` is configured |

### AI Crop Health Assistant (`v1-mobilenetv2-plantvillage-onnx`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/crop-health/diseases?crop_slug=&lang=` | Public | Verified disease library + pesticide safety guidance |
| `POST` | `/crop-health/analyze` | Optional | Multipart image upload (max 5 MB, JPEG/PNG/WEBP, EXIF-stripped) → quality check + ONNX screening (`maize` or experimental 38-class) |
| `GET` | `/crop-health/history?page=&page_size=` | Bearer | Saved scan records |
| `POST` | `/crop-health/scans/{id}/feedback` | Bearer | Mark result `helpful` or `incorrect` |

### Farm Economics Manager
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/economics/compare` | Public | Stateless multi-crop scenario comparison |
| `GET` / `POST` | `/economics/plans` | Bearer | List or create season records (supports initial 7-category expenses) |
| `GET` | `/economics/plans/{id}/summary` | Bearer | Cost/acre, break-even, profit margin, ROI, actual vs estimated |
| `PATCH` / `DELETE` | `/economics/plans/{id}` | Bearer | Update or delete season record |
| `POST` / `PATCH` / `DELETE` | `/economics/plans/{id}/expenses` | Bearer | Manage itemized expenses |
| `POST` / `DELETE` | `/economics/plans/{id}/revenues` | Bearer | Manage actual harvest sales |

### Smart Selling & Transport
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/selling/vehicles` | Public | Editable reference vehicle rate presets |
| `POST` | `/selling/compare` | Public | Search & rank mandis by net profit after transport, fees & storage |
| `POST` | `/selling/transport-cost` | Public | Detailed distance, freight, cost/unit & net selling estimate |
| `GET` | `/selling/storage` | Public | Storage & cold storage listings |
| `GET` | `/selling/buyers` | Public | Buyer / FPO listings |

### Weather, Risk Alerts, Resources, Schemes & AI Assistant
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/risk/weather?district_id=&refresh=&lang=` | Public | Live Open-Meteo 7-day forecast + multi-category risk alerts |
| `GET` / `POST` / `PATCH` / `DELETE` | `/risk/reminders` | Bearer | Manage personal farming reminders |
| `GET` | `/resources?resource_type=&district_id=&search=&page=` | Public | Paginated Farmer Resource Directory |
| `GET` | `/schemes?scope=&category=&search=&page=&lang=` | Public | Paginated Government Schemes with application steps & verified dates |
| `GET` | `/schemes/{slug}?lang=` | Public | Single scheme detail |
| `POST` | `/assistant/chat` | Public | Grounded multilingual (`en`/`gu`/`hi`) AI Farmer Assistant |

