# Market & Agricultural Data Sources — Audit (`docs/data-sources.md`)

**Project:** KhedutMitra AI (Gujarat / Rajkot & Saurashtra)

## 1. Mandi Price Sources Investigated

| Source | Owner / Portal | Access Pattern | Unit & Key Notes | Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **data.gov.in (OGD Platform)** | Ministry of Agriculture & FW | Free REST API (`resource/9ef84268-d588-465a-a308-a864a43d0070`), requires free API key | **₹/Quintal (100 kg)**; JSON records by state/district/market | Rate limits; caps single calls (~1,000 records); weekend/holiday gaps; inconsistent variety names |
| **AGMARKNET / Agmarknet 2.0** | DMI, Govt. of India (`agmarknet.gov.in`) | Web portal + feeds data.gov.in daily datasets | Min, Max, Modal prices + arrivals where reported | Dependent on manual local APMC uploads; rolling freeze windows on certain pages |
| **e-NAM** | SFAC (`enam.gov.in`) | Electronic trading portal | Pan-India mandi bids & assaying metadata | No unrestricted public raw bulk API for third-party student apps |
| **Official Gujarat APMC Portals** | e.g., **APMC Rajkot** (`apmcrajkot.com`) | Local daily auction bulletins | Often quoted natively in **₹/20 kg (Man / મણ)** | Format varies across APMCs; sync timing differs from central Agmarknet feeds |

## 2. How KhedutMitra AI Handles Data Honestly

1. **Live Agmarknet Adapter (`backend/app/integrations/agmarknet_client.py`):** Enabled immediately by setting `DATA_GOV_IN_API_KEY` in `backend/.env`. Normalizes commodity aliases (`Cummin Seed(Jeera)` → `cumin`, `Ground Nut Seed` → `groundnut`, etc.).
2. **Unit Normalization:** All prices are stored canonically in **₹/Quintal**, with instant UI conversion to Saurashtra's familiar **₹/20 kg (Man / મણ)**.
3. **Zero Fabricated Live Data:** When no API key is configured, the platform serves a clearly badged **`DEMO_SNAPSHOT`** seasonal series and displays exact `as_of` dates and source badges on every screen.
4. **Weather Integration:** Live 7-day district forecasts come from **Open-Meteo** (`api.open-meteo.com`, free, no key required, cached 6h in DB).

