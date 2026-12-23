# Datasets (`datasets/`)

Central data directory strictly separated by lifecycle stage:

- `raw/` — Untouched downloaded files (Agmarknet CSVs, ICRISAT/DES district yield data, plant disease images). Large files are gitignored.
- `processed/` — Cleaned, normalized, deduplicated datasets ready for feature engineering.
- `seeds/` — Curated, license-verified Gujarat/Saurashtra reference tables (districts, crops, APMCs, schemes, KVKs).

## Provenance Rule
Every dataset stored here must document its source URL, download date, license, and whether it is real/official or synthetic/demo.

